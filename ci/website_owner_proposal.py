"""Offline evaluation only. Never imported by the publication entry point.

The policy, enrollment and fresh observations belong to an independent control
plane, never to the PR, its workflow inputs, or an approval comment. No GitHub
writes, publisher credentials, command-line mode or deployment permit here.
"""
import re
import secrets
import time
from dataclasses import dataclass
from hashlib import sha256

from fido2.server import Fido2Server
from fido2.webauthn import (
    AttestedCredentialData, AuthenticationResponse, AuthenticatorData,
    PublicKeyCredentialRpEntity, UserVerificationRequirement,
)

from authorize_website import covered_changes
from website_library import encode, require, sha

REPOSITORY = "dtcnexis/DTC-Nexis-Updates"
REPO_ID = 1423866611
WORKFLOW = ".github/workflows/website-library.yml"
TTL = 600


@dataclass(frozen=True)
class Policy:
    owner_id: int
    login: str
    rp_id: str
    credential: AttestedCredentialData  # hardware enrollment verified out of band
    policy_sha256: str                 # external pin, including the enrollment
    workflow_id: int


@dataclass(frozen=True)
class Observation:
    """Fresh, authenticated facts from GitHub and an isolated, trusted builder."""
    pr: dict
    main: str
    head_tree: str
    merge_tree: str
    channel_tip: str
    changed_paths: frozenset[str]
    permission: dict
    latest_run: dict
    verify_jobs: tuple[dict, ...]
    candidate: dict
    previous: dict
    # True only after validating the protected build, its checks and exact artifact.
    integrity_verified: bool
    outstanding_changes: bool


def owner(user, policy):
    return (user["type"] == "User" and user["id"] == policy.owner_id
            and user["login"] == policy.login and not user["login"].endswith("[bot]"))


def manifest(policy, obs):
    """Bind the entire staged payload, including publication time, to one decision."""
    pr, run = obs.pr, obs.latest_run
    require(type(policy.owner_id) is int and policy.owner_id > 0
            and re.fullmatch(r"[a-zA-Z0-9-]{1,39}", policy.login)
            and re.fullmatch(r"[0-9a-f]{64}", policy.policy_sha256), "invalid owner pin")
    require(pr["merged_at"] and pr["state"] == "closed" and pr["base"]["ref"] == "main"
            and pr["merge_commit_sha"] == obs.main == obs.candidate["revision"],
            "not the current merged release")
    for ref in (pr["base"], pr["head"]):
        require(ref["repo"]["id"] == REPO_ID and ref["repo"]["full_name"] == REPOSITORY,
                "unexpected repository")
    head = pr["head"]["sha"]
    for oid in (head, obs.main, obs.head_tree, obs.channel_tip):
        require(re.fullmatch(r"[0-9a-f]{40}", oid) and int(oid, 16), "invalid Git identity")
    require(obs.head_tree == obs.merge_tree, "merge changes the reviewed tree")
    require(owner(pr["user"], policy) and owner(obs.permission["user"], policy)
            and obs.permission["permission"] == "admin", "owner is not the current admin")
    require(obs.integrity_verified is True and obs.outstanding_changes is False,
            "incomplete checks or unresolved objections")
    require(obs.candidate["format"] == 1 and any(obs.candidate["sections"].values())
            and obs.candidate["changedFiles"] and len(obs.changed_paths) == pr["changed_files"]
            and all(path == "WORK_STATUS.md" or re.fullmatch(
                r"website-library/sections/[a-z][a-z0-9-]*/[A-Za-z0-9_-]+\.json", path)
                    for path in obs.changed_paths), "not a data-only PR")
    require(covered_changes(obs.candidate, obs.previous, obs.changed_paths), "unreviewed inputs")
    require(run["workflow_id"] == policy.workflow_id and run["path"] == WORKFLOW
            and run["repository"]["id"] == REPO_ID and run["event"] == "pull_request"
            and run["head_sha"] == head and run["status"] == "completed"
            and run["conclusion"] == "success" and len(obs.verify_jobs) == 1,
            "missing or failed verification")
    job = obs.verify_jobs[0]
    require(job["name"] == "verify" and job["run_id"] == run["id"]
            and job["run_attempt"] == run["run_attempt"] and job["head_sha"] == head
            and job["status"] == "completed" and job["conclusion"] == "success",
            "stale or unsuccessful verify job")
    return dict(action="dtc-publish-library-v1", repository=REPOSITORY, repo_id=REPO_ID,
                channel="website-data", owner_id=policy.owner_id, policy=policy.policy_sha256,
                pr=pr["number"], head=head, tree=obs.merge_tree, revision=obs.main,
                workflow=policy.workflow_id, run=run["id"], attempt=run["run_attempt"],
                verify_job=job["id"], previous_tip=obs.channel_tip,
                previous_sha256=sha(encode(obs.previous)), payload_sha256=sha(encode(obs.candidate)))


class ReviewSession:
    """One-use simulation. Success is an audit result, never a publish capability."""

    def __init__(self, policy, observation):
        self._policy = policy
        self._digest = sha(encode(manifest(policy, observation)))
        self._nonce = secrets.token_hex(32)
        self._deadline = time.monotonic() + TTL
        self._used = False
        self._server = Fido2Server(
            PublicKeyCredentialRpEntity(id=policy.rp_id, name="DTC NEXIS"),
            verify_origin=lambda origin: origin == "https://" + policy.rp_id,
        )

    @property
    def command(self):
        return f"/dtc-owner approve {self._digest} {self._nonce}"

    def _challenge(self, comment):
        return sha256(encode(dict(command=self.command, comment_id=comment["id"])).encode()).digest()

    def _options(self, comment):
        return self._server.authenticate_begin(
            [self._policy.credential], challenge=self._challenge(comment),
            user_verification=UserVerificationRequirement.REQUIRED)

    def options(self, comment):
        return self._options(comment)[0]

    def evaluate(self, fresh, latest_owner_comment, assertion):
        require(not self._used, "session already consumed")
        self._used = True
        require(time.monotonic() < self._deadline, "expired decision")
        require(sha(encode(manifest(self._policy, fresh))) == self._digest, "release changed")
        c = latest_owner_comment
        require(c and c["issue_url"] == f"https://api.github.com/repos/{REPOSITORY}/issues/{fresh.pr['number']}"
                and owner(c["user"], self._policy) and c["performed_via_github_app"] is None
                and c["created_at"] == c["updated_at"] and c["body"] == self.command,
                "missing, edited, automated or revoked owner decision")
        require(assertion is not None, "owner assertion required")
        response = AuthenticationResponse.from_dict(assertion)
        flags = response.response.authenticator_data.flags
        require(not flags & (AuthenticatorData.FLAG.BE | AuthenticatorData.FLAG.BS)
                and not response.response.client_data.cross_origin, "device-bound origin required")
        self._server.authenticate_complete(self._options(c)[1], [self._policy.credential], response)
        return {"decision": "proposal-only", "digest": self._digest, "comment_id": c["id"],
                "owner_id": self._policy.owner_id, "publication_authorized": False}
