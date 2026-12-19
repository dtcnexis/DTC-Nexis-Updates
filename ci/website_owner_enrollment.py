"""Enrollment on an owner-controlled device. No remote writes or automatic fallback."""
import re
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from fido2.attestation import PackedAttestation
from fido2.server import Fido2Server
from fido2.utils import websafe_decode, websafe_encode
from fido2.webauthn import (
    AttestationConveyancePreference, AttestedCredentialData, AuthenticatorAttachment,
    AuthenticatorData, PublicKeyCredentialRpEntity, PublicKeyCredentialUserEntity,
    RegistrationResponse, UserVerificationRequirement,
)

from website_library import encode, require, sha
from website_owner_proposal import Policy, REPO_ID, TTL, owner


@dataclass(frozen=True)
class Pins:
    owner_id: int
    login: str
    rp_id: str
    workflow_id: int
    aaguid: str
    issuer_sha256: str
    controls_sha256: str

    def validate(self):
        require(type(self.owner_id) is int and self.owner_id > 0
                and type(self.workflow_id) is int and self.workflow_id > 0
                and re.fullmatch(r"[A-Za-z0-9-]{1,39}", self.login)
                and re.fullmatch(r"(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}", self.rp_id)
                and re.fullmatch(r"[a-f0-9]{32}", self.aaguid) and int(self.aaguid, 16)
                and re.fullmatch(r"[a-f0-9]{64}", self.controls_sha256)
                and re.fullmatch(r"[a-f0-9]{64}", self.issuer_sha256), "invalid enrollment pins")


def policy_hash(pins, credential):
    return sha(encode(dict(schema=2, repo=REPO_ID, pins=asdict(pins), credential=credential)))


def load_policy(journal, pins):
    pins.validate()
    rows, _ = journal.audit()
    row = rows[0]
    digest = policy_hash(pins, row["credential"])
    require(row["policy"] == digest, "policy or device changed")
    return Policy(pins.owner_id, pins.login, pins.rp_id,
                  AttestedCredentialData(websafe_decode(row["credential"])), digest, pins.workflow_id)


def check_account(pins, account, permission):
    require(owner(account, pins) and owner(permission["user"], pins)
            and permission["permission"] == "admin", "expected the pinned GitHub administrator")


class Enrollment:
    """Only direct packed attestation from an independently pinned issuing CA."""
    def __init__(self, pins, issuer_pem, account, permission):
        pins.validate()
        check_account(pins, account, permission)
        self.pins = pins
        self.issuer = x509.load_pem_x509_certificate(issuer_pem)
        require(self.issuer.fingerprint(hashes.SHA256()).hex() == pins.issuer_sha256
                and self.issuer.extensions.get_extension_for_class(x509.BasicConstraints).value.ca,
                "untrusted issuer")
        self.server = Fido2Server(
            PublicKeyCredentialRpEntity(id=pins.rp_id, name="DTC NEXIS Owner"),
            attestation=AttestationConveyancePreference.DIRECT,
            verify_origin=lambda origin: origin == "https://" + pins.rp_id,
            verify_attestation=self._attest, allowed_algorithms=[-7],
        )
        self.options, self._state = self.server.register_begin(
            PublicKeyCredentialUserEntity(id=str(pins.owner_id).encode(), name=pins.login,
                                          display_name=pins.login),
            user_verification=UserVerificationRequirement.REQUIRED,
            authenticator_attachment=AuthenticatorAttachment.CROSS_PLATFORM,
            attestation_formats=["packed"])
        self.deadline = time.monotonic() + TTL

    def _attest(self, obj, client_hash):
        require(obj.fmt == "packed" and obj.att_stmt.get("x5c"), "device attestation required")
        result = PackedAttestation().verify(obj.att_stmt, obj.auth_data, client_hash)
        leaf = x509.load_der_x509_certificate(result.trust_path[0])
        leaf.verify_directly_issued_by(self.issuer)
        for cert, purpose in ((self.issuer, "key_cert_sign"), (leaf, "digital_signature")):
            try:
                usage = cert.extensions.get_extension_for_class(x509.KeyUsage).value
            except x509.ExtensionNotFound:
                continue
            require(getattr(usage, purpose), "invalid attestation key usage")
        now = datetime.now(timezone.utc)
        for cert in (leaf, self.issuer):
            require(cert.not_valid_before_utc <= now <= cert.not_valid_after_utc,
                    "expired or not yet valid attestation chain")

    def complete(self, response, account, permission, journal):
        state, self._state = self._state, None
        require(state and time.monotonic() < self.deadline, "consumed or expired enrollment")
        check_account(self.pins, account, permission)
        reg = RegistrationResponse.from_dict(response)
        require(not reg.response.client_data.cross_origin, "cross-origin registration")
        auth = self.server.register_complete(state, reg)
        cred = auth.credential_data
        require(not auth.flags & (AuthenticatorData.FLAG.BE | AuthenticatorData.FLAG.BS)
                and cred.aaguid.hex() == self.pins.aaguid and reg.raw_id == cred.credential_id,
                "unexpected device or synced credential")
        public = websafe_encode(bytes(cred))
        journal.initialize(dict(owner_id=self.pins.owner_id, credential=public,
                                counter=auth.counter, policy=policy_hash(self.pins, public)))
        return load_policy(journal, self.pins)
