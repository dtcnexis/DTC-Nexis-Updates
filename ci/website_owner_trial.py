"""Owner-operated local trial. No workflow entry point, network listener or publication."""
import argparse
import getpass
import os
import sys
import warnings
from pathlib import Path

from fido2.client import DefaultClientDataCollector, Fido2Client, UserInteraction
from fido2.hid import CtapHidDevice
from fido2.server import Fido2Server
from fido2.webauthn import (AuthenticationResponse, AuthenticatorData, PublicKeyCredentialRpEntity,
                            UserVerificationRequirement)

from website_library import encode, parse, require, sha
from website_owner_enrollment import Enrollment, Pins, load_policy
from website_owner_log import Journal
from website_owner_proposal import ReviewSession, TTL, manifest
from website_owner_source import Source


class LocalPresence(UserInteraction):
    def prompt_up(self):
        print("Touch your security key now.")

    def request_pin(self, permissions, rp_id):
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            return getpass.getpass("FIDO2 PIN (local only): ")


def device(pins):
    devices = list(CtapHidDevice.list_devices())
    require(len(devices) == 1, "connect exactly one FIDO2 device")
    client = Fido2Client(devices[0], DefaultClientDataCollector("https://" + pins.rp_id),
                         user_interaction=LocalPresence())
    require(client.info.aaguid.hex() == pins.aaguid, "unexpected device model")
    return client


def check_key(journal, source, sign):
    policy = load_policy(journal, source.pins)
    source.account()
    server = Fido2Server(PublicKeyCredentialRpEntity(id=policy.rp_id, name="DTC NEXIS Owner"),
                         verify_origin=lambda value: value == "https://" + policy.rp_id)
    options, state = server.authenticate_begin([policy.credential],
                                              user_verification=UserVerificationRequirement.REQUIRED)
    proof = AuthenticationResponse.from_dict(sign(options.public_key))
    auth = proof.response.authenticator_data
    require(not auth.flags & (AuthenticatorData.FLAG.BE | AuthenticatorData.FLAG.BS)
            and not proof.response.client_data.cross_origin, "device-bound origin required")
    server.authenticate_complete(state, [policy.credential], proof)
    source.account()
    return journal.key_check(policy.policy_sha256, auth.counter)


class Trial:
    def __init__(self, journal, source, number):
        self.journal, self.source, self.number = journal, source, number
        self.policy = load_policy(journal, source.pins)
        first = source.observe(number)
        self.frozen = first.candidate
        self.details = manifest(self.policy, first)
        self.session = ReviewSession(self.policy, first)
        self.digest = sha(encode(self.details))
        self.ticket = sha(self.session.command)
        journal.issue(self.ticket, self.digest, self.details)

    def finish(self, sign):
        def check():
            comment = self.source.comment(self.number)
            require(comment and comment["body"] == self.session.command, "no matching comment")
            proof = AuthenticationResponse.from_dict(sign(self.session.options(comment).public_key))
            fresh = self.source.observe(self.number, self.frozen)
            latest = self.source.comment(self.number)
            result = self.session.evaluate(fresh, latest, proof)
            require(result["publication_authorized"] is False, "unexpected permit")
            return result["comment_id"], proof.response.authenticator_data.counter, sha(encode(dict(proof)))

        tag = self.journal.finish(self.ticket, self.digest, check, TTL)
        return dict(audit_head=tag, digest=self.digest, decision="owner-trial-only",
                    publication_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["enroll", "audit", "check-key", "review"])
    parser.add_argument("--pins", type=Path, required=True)
    parser.add_argument("--issuer", type=Path)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--trust", type=Path, required=True)
    parser.add_argument("--pr", type=int)
    args = parser.parse_args()
    require(not os.getenv("CI") and not os.getenv("GITHUB_ACTIONS"), "no CI enrollment")
    for folder in (args.data, args.trust):
        path = folder.resolve(strict=True)
        require(not any((d / ".git").exists() for d in (path, *path.parents)),
                "do not store owner state in Git")
    pins = Pins(**parse(args.pins.read_text()))
    source = Source(pins)
    journal = Journal(args.data, args.trust)
    if args.action == "audit":
        policy = load_policy(journal, pins)
        rows, head = journal.audit()
        print(encode(dict(policy=policy.policy_sha256, events=len(rows), head=head,
                          accepted=sum(r["event"] == "accepted" for r in rows))))
        return
    require(sys.stdin.isatty() and sys.stdout.isatty(), "local terminal required")
    if args.action == "enroll":
        require(args.issuer and not journal.key.exists(), "issuer required or already enrolled")
        registration = Enrollment(pins, args.issuer.read_bytes(), *source.account())
        confirm = f"ENROLL {pins.login} {pins.owner_id} {pins.rp_id}"
        require(input(f"Type {confirm} to register for local tests only: ") == confirm, "cancelled")
        response = device(pins).make_credential(registration.options.public_key)
        policy = registration.complete(response, *source.account(), journal)
        print("Local test policy", policy.policy_sha256)
    elif args.action == "check-key":
        client = device(pins)
        print("Key verified, no approval", check_key(
            journal, source, lambda opts: client.get_assertion(opts).get_response(0)))
    else:
        trial = Trial(journal, source, args.pr)
        print(encode(trial.details))
        print("Trial only. Review the release, then personally post on the specified PR:")
        print(trial.session.command)
        require(input("Type the full manifest digest to confirm: ") == trial.digest, "cancelled")
        client = device(pins)
        print(encode(trial.finish(lambda opts: client.get_assertion(opts).get_response(0))))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Never log PINs, raw WebAuthn responses or machine-specific paths.
        sys.exit(f"Owner trial stopped ({type(exc).__name__}). No publication.")
