"""Isolated test issuer, registration and owner proofs. Never use as real enrollment."""
import hashlib
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fido2.cose import ES256
from fido2.webauthn import (
    AttestationObject, AttestedCredentialData, AuthenticationResponse,
    AuthenticatorAssertionResponse, AuthenticatorAttestationResponse,
    AuthenticatorData, CollectedClientData, RegistrationResponse,
)

from test_authorize_website import OWNER, RP, FLAGS, observed
from website_owner_enrollment import Enrollment, Pins, load_policy
from website_owner_log import Journal
from website_owner_proposal import REPOSITORY
from website_owner_source import Source
from website_owner_trial import Trial, check_key

PRESENT = FLAGS.UP | FLAGS.UV


def ephemeral():
    return ec.generate_private_key(ec.SECP256R1())


def certificate(key, ca=None, issuer_key=None, expired=False):
    attrs = [(x509.NameOID.COUNTRY_NAME, "SE"), (x509.NameOID.ORGANIZATION_NAME, "Test"),
             (x509.NameOID.ORGANIZATIONAL_UNIT_NAME, "Authenticator Attestation"),
             (x509.NameOID.COMMON_NAME, "Test issuer" if ca is None else "Test device")]
    name = x509.Name([x509.NameAttribute(oid, text) for oid, text in attrs])
    now = datetime.now(timezone.utc)
    return (x509.CertificateBuilder().subject_name(name).issuer_name(ca.subject if ca else name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(days=2))
            .not_valid_after(now + timedelta(days=-1 if expired else 2))
            .add_extension(x509.BasicConstraints(ca=ca is None, path_length=None), critical=True)
            .sign(issuer_key or key, hashes.SHA256()))


class ControlTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.data, self.trust = self.root / "events", self.root / "trust"
        self.data.mkdir(mode=0o700)
        self.trust.mkdir(mode=0o700)
        self.journal = Journal(self.data, self.trust)
        self.ca_key, self.key, self.device_key = ephemeral(), ephemeral(), ephemeral()
        self.ca = certificate(self.ca_key)
        self.pem = self.ca.public_bytes(serialization.Encoding.PEM)
        self.pins = Pins(OWNER["id"], OWNER["login"], RP, 99, "ab"*16,
                         self.ca.fingerprint(hashes.SHA256()).hex(), "f"*64)
        self.actor = OWNER.copy()
        self.permission = dict(user=self.actor, permission="admin")
        self.credential = AttestedCredentialData.create(bytes.fromhex(self.pins.aaguid), os.urandom(32),
                                                       ES256.from_cryptography_key(self.key.public_key()))
        self.obs = observed()
        self.counter = 6

    def begin(self):
        return Enrollment(self.pins, self.pem, self.actor, self.permission)

    def registration(self, step, flags=PRESENT, wrong=False, fmt="packed", expired=False):
        client = CollectedClientData.create("webauthn.create", step.options.public_key.challenge,
                                           "https://" + RP)
        auth = AuthenticatorData.create(hashlib.sha256(RP.encode()).digest(), flags | FLAGS.AT,
                                        4, self.credential)
        leaf = certificate(self.device_key, self.ca, ephemeral() if wrong else self.ca_key, expired)
        sig = self.device_key.sign(auth + client.hash, ec.ECDSA(hashes.SHA256()))
        stmt = dict(alg=-7, sig=sig, x5c=[leaf.public_bytes(serialization.Encoding.DER)])
        obj = AttestationObject.create(fmt, auth, stmt if fmt == "packed" else {})
        return RegistrationResponse(raw_id=self.credential.credential_id,
                                    response=AuthenticatorAttestationResponse(
                                        client_data=client, attestation_object=obj))

    def enroll(self, **kw):
        step = self.begin()
        return step.complete(self.registration(step, **kw), self.actor, self.permission, self.journal)

    def sign(self, opts):
        client = CollectedClientData.create("webauthn.get", opts.challenge, "https://" + RP)
        auth = AuthenticatorData.create(hashlib.sha256(RP.encode()).digest(), PRESENT, self.counter)
        sig = self.key.sign(auth + client.hash, ec.ECDSA(hashes.SHA256()))
        return AuthenticationResponse(raw_id=self.credential.credential_id,
                                      response=AuthenticatorAssertionResponse(
                                          client_data=client, authenticator_data=auth, signature=sig))

    # Substitute only external observations and hardware. Real verification and files.
    def account(self):
        return self.actor, self.permission

    def observe(self, number, frozen=None):
        return self.obs

    def comment(self, number):
        return self.latest

    def start(self, comment_id=5):
        trial = Trial(self.journal, self, 31)
        self.latest = dict(id=comment_id, user=self.actor, body=trial.session.command,
                           created_at="t", updated_at="t", performed_via_github_app=None,
                           issue_url=f"https://api.github.com/repos/{REPOSITORY}/issues/31")
        return trial

    def test_registration_key_check_and_reopen(self):
        policy = self.enroll()
        head = check_key(self.journal, self, self.sign)
        again = Journal(self.data, self.trust)
        self.assertEqual(policy, load_policy(again, self.pins))
        rows, actual = again.audit()
        self.assertEqual(head, actual)
        self.assertEqual([x["event"] for x in rows], ["enrollment", "key-check"])
        for f in (again.log, again.anchor, again.key):
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)

    def test_owner_only_no_publication(self):
        self.enroll()
        trial = self.start()
        result = trial.finish(self.sign)
        self.assertIs(result["publication_authorized"], False)
        rows, head = Journal(self.data, self.trust).audit()
        self.assertEqual(result["audit_head"], head)
        self.assertEqual(rows[1]["manifest"]["revision"], self.obs.main)
        self.assertEqual(rows[1]["digest"], rows[2]["digest"])
        self.assertEqual(rows[2]["comment_id"], 5)
        self.assertNotIn(trial.session.command, self.journal.log.read_text())
        with self.assertRaises(ValueError):
            self.start(6)

    def test_only_one_parallel_consumer(self):
        self.enroll()
        trial = self.start()
        def attempt(_):
            try:
                trial.finish(self.sign)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(attempt, range(2))), 1)

    def test_challenge_supersession(self):
        self.enroll()
        first = self.start()
        second = self.start(6)
        with self.assertRaises(ValueError):
            first.finish(self.sign)
        second.finish(self.sign)

    def test_owner_revokes_during_touch(self):
        self.enroll()
        trial = self.start()
        def revoke(opts):
            self.latest = dict(self.latest, id=6, body="/dtc-owner reject")
            return self.sign(opts)
        with self.assertRaises(ValueError):
            trial.finish(revoke)
        self.assertEqual(self.journal.audit()[0][-1]["event"], "rejected")
        with self.assertRaises(ValueError):
            trial.finish(self.sign)

    def test_edited_payload_after_touch(self):
        self.enroll()
        trial = self.start()
        def edit(opts):
            self.obs.candidate["files"]["extra"] = "9"*64
            return self.sign(opts)
        with self.assertRaises(ValueError):
            trial.finish(edit)

    def test_counter_rollback(self):
        self.enroll()
        self.counter = 3
        with self.assertRaises(ValueError):
            self.start().finish(self.sign)

    def test_duplicate_enrollment(self):
        self.enroll()
        with self.assertRaises(ValueError):
            self.enroll()

    def test_expired_attestation(self):
        with self.assertRaises(ValueError):
            self.enroll(expired=True)

    def test_untrusted_certificate(self):
        from cryptography.exceptions import InvalidSignature
        with self.assertRaises(InvalidSignature):
            self.enroll(wrong=True)

    def test_unknown_issuer(self):
        self.pins = replace(self.pins, issuer_sha256="1"*64)
        with self.assertRaises(ValueError):
            self.begin()

    def test_no_attestation(self):
        with self.assertRaises(ValueError):
            self.enroll(fmt="none")

    def test_wrong_model(self):
        self.pins = replace(self.pins, aaguid="cc"*16)
        with self.assertRaises(ValueError):
            self.enroll()

    def test_user_verification_and_presence_and_no_sync(self):
        for flags in (FLAGS.UP, FLAGS.UV, PRESENT | FLAGS.BE):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                self.enroll(flags=flags)

    def test_enrollment_admin_rechecked(self):
        step = self.begin()
        proof = self.registration(step)
        with self.assertRaises(ValueError):
            step.complete(proof, self.actor, dict(self.permission, permission="write"), self.journal)
        with self.assertRaises(ValueError):
            step.complete(proof, self.actor, self.permission, self.journal)

    def test_enrollment_reject_other_user_or_bot(self):
        for actor in (dict(OWNER, id=999), dict(OWNER, type="Bot")):
            with self.assertRaises(ValueError):
                Enrollment(self.pins, self.pem, actor, self.permission)

    def test_pins_cannot_be_substituted(self):
        self.enroll()
        with self.assertRaises(ValueError):
            load_policy(self.journal, replace(self.pins, owner_id=202))

    def test_tampering(self):
        self.enroll()
        self.start().finish(self.sign)
        p = self.journal.log
        p.write_bytes(p.read_bytes().replace(b"accepted", b"rejected"))
        with self.assertRaises(ValueError):
            self.journal.audit()

    def test_truncation(self):
        self.enroll()
        old = self.journal.log.read_bytes()
        self.start().finish(self.sign)
        self.journal.log.write_bytes(old)
        with self.assertRaises(ValueError):
            self.journal.audit()

    def test_unsafe_permissions(self):
        self.enroll()
        self.journal.key.chmod(0o644)
        with self.assertRaises(ValueError):
            self.journal.audit()

    def test_open_pr_never_reaches_signing(self):
        with patch("website_owner_source.request", return_value={"number": 31, "merged_at": None}):
            with self.assertRaisesRegex(ValueError, "previously merged"):
                Source(self.pins).observe(31)

    def test_expired_decision_cannot_be_retried(self):
        self.enroll()
        trial = self.start()
        with patch("website_owner_proposal.time.monotonic", return_value=float("inf")):
            with self.assertRaises(ValueError):
                trial.finish(self.sign)
        self.assertEqual(self.journal.audit()[0][-1]["event"], "rejected")

    def test_lost_key_does_not_autocreate_or_replace(self):
        self.enroll()
        self.journal.key.unlink()
        with self.assertRaises(FileNotFoundError):
            self.journal.audit()
        with self.assertRaises(ValueError):
            self.enroll()

    def test_only_latest_owner_comment(self):
        comments = [{"user": OWNER, "id": 9}, {"user": {"id": 123}, "id": 12},
                    {"user": OWNER, "id": 11, "body": "cancel"}]
        with patch("website_owner_source.request", return_value=comments):
            self.assertEqual(Source(self.pins).comment(31)["body"], "cancel")

    def test_approval_is_rechecked_after_permission_change(self):
        self.enroll()
        trial = self.start()
        def demote(opts):
            self.obs.permission["permission"] = "read"
            return self.sign(opts)
        with self.assertRaises(ValueError):
            trial.finish(demote)

    def test_ci_cannot_enroll(self):
        import website_owner_trial
        args = ["trial", "enroll", "--pins", "absent", "--data", "absent", "--trust", "absent"]
        with patch("sys.argv", args), patch.dict(os.environ, CI="true"):
            with self.assertRaisesRegex(ValueError, "no CI"):
                website_owner_trial.main()

    def test_reader_rechecks_refs_and_artifact(self):
        from website_library import encode, sha
        from website_owner_source import BASE
        o = self.obs
        source = Source(self.pins)
        payload = encode(o.previous)
        calls = {
            BASE+"pulls/31": o.pr,
            BASE+"pulls/31/files?per_page=100": [
                {"filename": path, "status": "added"} for path in o.changed_paths],
            BASE+"pulls/31/reviews?per_page=100": [],
            BASE+"contents/current.json?ref="+o.channel_tip: {"payload": payload, "sha256": sha(payload)},
        }
        def read(path, **kw):
            return calls[path]
        with patch("website_owner_source.request", side_effect=read), \
                patch("website_owner_source.controls", return_value=self.pins.controls_sha256), \
                patch("website_owner_source.git", return_value=o.head_tree.encode()), \
                patch("website_owner_source.rebuild", return_value=dict(o.candidate)), \
                patch.object(source, "account", return_value=self.account()), \
                patch.object(source, "verify_job", return_value=(o.latest_run, o.verify_jobs)), \
                patch.object(source, "tip") as tip:
            tip.side_effect = [o.main, o.channel_tip]*2
            self.assertEqual(source.observe(31, o.candidate).candidate, o.candidate)
            tip.side_effect = [o.main, o.channel_tip, o.main, "9"*40]
            with self.assertRaisesRegex(ValueError, "refs moved"):
                source.observe(31, o.candidate)
            tip.side_effect = [o.main, o.channel_tip]
            with self.assertRaisesRegex(ValueError, "payload changed"):
                source.observe(31, dict(o.candidate, files={}))
