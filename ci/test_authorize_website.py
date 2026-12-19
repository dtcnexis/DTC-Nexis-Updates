"""Offline publication policy tests. No network, stored secrets or release actions."""
import copy
import os
import unittest
from dataclasses import replace
from unittest.mock import patch

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from fido2.cose import ES256
from fido2.webauthn import (
    AttestedCredentialData, AuthenticationResponse, AuthenticatorAssertionResponse,
    AuthenticatorData, CollectedClientData,
)

import authorize_website as active
import website_owner_proposal as proposed

OWNER = dict(id=101, login="owner-example", type="User")
HEAD, MAIN, TREE = "a" * 40, "b" * 40, "c" * 40
PATH = "website-library/sections/dtc/first-1969.json"
RP = "approve.example.test"
FLAGS = AuthenticatorData.FLAG
REPO = dict(id=proposed.REPO_ID, full_name=proposed.REPOSITORY)


def observed():
    pr = dict(number=31, state="closed", merged_at="2026-01-01T10:00:00Z",
              merge_commit_sha=MAIN, changed_files=2, user=OWNER.copy(),
              base=dict(ref="main", repo=REPO.copy()), head=dict(sha=HEAD, repo=REPO.copy()))
    run = dict(id=123, workflow_id=99, path=proposed.WORKFLOW, repository=REPO.copy(),
               event="pull_request", head_sha=HEAD, run_attempt=1,
               status="completed", conclusion="success")
    job = dict(id=345, run_id=123, run_attempt=1, name="verify", head_sha=HEAD,
               status="completed", conclusion="success")
    candidate = dict(format=1, revision=MAIN, publishedAt="2026-01-01T10:01:00Z",
                     changedFiles=[PATH], files={PATH: "f"*64}, sections={"dtc": {"P0001": {}}})
    return proposed.Observation(
        pr, MAIN, TREE, TREE, "d"*40, frozenset((PATH, "WORK_STATUS.md")),
        dict(user=OWNER.copy(), permission="admin"), run, (job,), candidate,
        dict(files={}, revision="e"*40, sections={"dtc": {}}), True, False)


class IndependentTests(unittest.TestCase):
    def setUp(self):
        self.obs = observed()
        self.review = dict(user=dict(id=202, login="reviewer", type="User"),
                           state="APPROVED", commit_id=HEAD, author_association="COLLABORATOR")

    def decide(self, reviews, permission="write", tree=TREE):
        data = {f"commits/{MAIN}/pulls": [self.obs.pr],
                "pulls/31/files?per_page=100": [{"filename": PATH}],
                "pulls/31/reviews?per_page=100": reviews}

        def read(args, **kw):
            if args[:2] == ["git", "rev-parse"]:
                return (tree if args[2].startswith(HEAD) else TREE).encode()
            self.assertEqual(args[:2], ["gh", "api"])
            return permission

        with patch.dict(os.environ, GITHUB_REPOSITORY=proposed.REPOSITORY), \
                patch.object(active, "api", side_effect=data.__getitem__), \
                patch.object(active.subprocess, "run"), \
                patch.object(active.subprocess, "check_output", side_effect=read):
            active.authorize(self.obs.candidate, self.obs.previous)

    def test_exact_independent_approval(self):
        self.decide([self.review])

    def test_no_owner_mode_switch_or_self_approval(self):
        with patch.dict(os.environ, OWNER_APPROVED="1", SINGLE_OWNER="true"):
            for reviews in ([], [dict(self.review, user=OWNER)],
                            [dict(self.review, user=dict(OWNER, login="renamed"))]):
                with self.assertRaises(ValueError):
                    self.decide(reviews)

    def test_reject_bot_and_app(self):
        for r in (dict(self.review, user=dict(self.review["user"], type="Bot")),
                  dict(self.review, performed_via_github_app={"id": 10})):
            with self.assertRaises(ValueError):
                self.decide([r])

    def test_reject_stale_or_dismissed_review(self):
        for reviews in ([dict(self.review, commit_id="f"*40)],
                        [self.review, dict(self.review, state="DISMISSED")]):
            with self.assertRaises(ValueError):
                self.decide(reviews)

    def test_dismissal_survives_reviewer_rename(self):
        later = dict(self.review, state="DISMISSED", user=dict(self.review["user"], login="new-name"))
        with self.assertRaises(ValueError):
            self.decide([self.review, later])

    def test_no_pr_and_direct_push(self):
        with patch.object(active, "api", return_value=[]), self.assertRaises(ValueError):
            active.authorize(self.obs.candidate, self.obs.previous)

    def test_reject_wrong_tree(self):
        with self.assertRaises(ValueError):
            self.decide([self.review], tree="f"*40)

    def test_reject_insufficient_permission(self):
        with self.assertRaises(ValueError):
            self.decide([self.review], permission="read")

    def test_reject_open_pull(self):
        self.obs.pr.update(merged_at=None, state="open")
        with self.assertRaises(ValueError):
            self.decide([self.review])

    def test_original_dependency_rule(self):
        source = "data/master/example.json"
        candidate = dict(self.obs.candidate, changedFiles=[PATH, source])
        with patch.object(active.subprocess, "run") as diff:
            diff.return_value.returncode = 0
            self.assertTrue(active.covered_changes(candidate, self.obs.previous, {PATH}))
            self.assertEqual(diff.call_args.args[0][-3:], [MAIN, "--", source])
            diff.return_value.returncode = 1
            self.assertFalse(active.covered_changes(candidate, self.obs.previous, {PATH}))
        self.assertFalse(active.covered_changes(candidate, None, {PATH}))


class OwnerProposalTests(unittest.TestCase):
    def setUp(self):
        self.obs = observed()
        self.key = ec.generate_private_key(ec.SECP256R1())
        credential = AttestedCredentialData.create(bytes(16), os.urandom(32),
                                                   ES256.from_cryptography_key(self.key.public_key()))
        self.policy = proposed.Policy(OWNER["id"], OWNER["login"], RP, credential, "1"*64, 99)
        self.session = proposed.ReviewSession(self.policy, self.obs)
        self.comment = dict(id=10, body=self.session.command, user=OWNER.copy(),
                            created_at="2026-01-01T10:02:00Z", updated_at="2026-01-01T10:02:00Z",
                            issue_url=f"https://api.github.com/repos/{proposed.REPOSITORY}/issues/31",
                            performed_via_github_app=None)

    def assertion(self, flags=FLAGS.UP | FLAGS.UV, origin="https://" + RP, key=None,
                  cross_origin=False):
        # Ephemeral software authenticator for testing only, never an enrolled device.
        options = self.session.options(self.comment).public_key
        client = CollectedClientData.create("webauthn.get", options.challenge, origin, cross_origin)
        data = AuthenticatorData.create(proposed.sha256(RP.encode()).digest(), flags, 1)
        signature = (key or self.key).sign(data + client.hash, ec.ECDSA(hashes.SHA256()))
        return AuthenticationResponse(raw_id=self.policy.credential.credential_id,
                                      response=AuthenticatorAssertionResponse(
                                          client_data=client, authenticator_data=data, signature=signature))

    def test_owner_success_is_not_a_permit(self):
        result = self.session.evaluate(self.obs, self.comment, dict(self.assertion()))
        self.assertEqual(result["decision"], "proposal-only")
        self.assertIs(result["publication_authorized"], False)
        self.assertEqual(result["comment_id"], 10)

    def test_replay(self):
        proof = self.assertion()
        self.session.evaluate(self.obs, self.comment, proof)
        with self.assertRaises(ValueError):
            self.session.evaluate(self.obs, self.comment, proof)
        with self.assertRaises(ValueError):
            proposed.ReviewSession(self.policy, self.obs).evaluate(self.obs, self.comment, proof)

    def test_owner_signature_cannot_open_live_path(self):
        self.session.evaluate(self.obs, self.comment, self.assertion())
        with patch.object(active, "api", return_value=[]), self.assertRaises(ValueError):
            active.authorize(self.obs.candidate, self.obs.previous)

    def test_expired(self):
        with patch.object(proposed.time, "monotonic", return_value=float("inf")), self.assertRaises(ValueError):
            self.session.evaluate(self.obs, self.comment, self.assertion())

    def test_revoked_insufficient_or_wrong_account(self):
        proof = self.assertion()
        for permission in (dict(user=OWNER, permission="write"),
                           dict(user=dict(OWNER, id=102), permission="admin")):
            session = proposed.ReviewSession(self.policy, self.obs)
            with self.assertRaisesRegex(ValueError, "admin"):
                session.evaluate(replace(self.obs, permission=permission), self.comment, proof)

    def test_reject_automated_edited_revoked_and_cross_pr_comments(self):
        for changes in (dict(user=dict(OWNER, type="Bot")), dict(user=dict(OWNER, id=456)),
                        dict(performed_via_github_app={"id": 5}), dict(updated_at="later"),
                        dict(body="/dtc-owner reject"), dict(issue_url="another PR")):
            session = proposed.ReviewSession(self.policy, self.obs)
            comment = dict(self.comment, body=session.command)
            comment.update(changes)
            with self.assertRaisesRegex(ValueError, "decision"):
                session.evaluate(self.obs, comment, self.assertion())

    def test_hardware_proof_is_required(self):
        with self.assertRaisesRegex(ValueError, "assertion required"):
            self.session.evaluate(self.obs, self.comment, None)

    def test_wrong_signing_key(self):
        with self.assertRaisesRegex(ValueError, "signature"):
            self.session.evaluate(self.obs, self.comment, self.assertion(key=ec.generate_private_key(ec.SECP256R1())))

    def test_wrong_origin(self):
        with self.assertRaisesRegex(ValueError, "origin"):
            self.session.evaluate(self.obs, self.comment, self.assertion(origin="https://other.example.test"))

    def test_cross_origin(self):
        with self.assertRaisesRegex(ValueError, "origin"):
            self.session.evaluate(self.obs, self.comment, self.assertion(cross_origin=True))

    def test_no_touch(self):
        with self.assertRaisesRegex(ValueError, "Present"):
            self.session.evaluate(self.obs, self.comment, self.assertion(FLAGS.UV))

    def test_no_user_verification(self):
        with self.assertRaisesRegex(ValueError, "verification"):
            self.session.evaluate(self.obs, self.comment, self.assertion(FLAGS.UP))

    def test_synced_credential(self):
        with self.assertRaisesRegex(ValueError, "device-bound"):
            self.session.evaluate(self.obs, self.comment, self.assertion(FLAGS.UP | FLAGS.UV | FLAGS.BE))

    def test_signature_bound_to_comment(self):
        proof = self.assertion()
        with self.assertRaisesRegex(ValueError, "challenge"):
            self.session.evaluate(self.obs, dict(self.comment, id=11), proof)

    def test_changed_files_payload_inventory_or_channel(self):
        for update in ("files", "sections", "publishedAt", "previous", "channel_tip", "tree"):
            fresh = copy.deepcopy(self.obs)
            if update == "previous":
                fresh.previous["revision"] = "9"*40
            elif update == "channel_tip":
                fresh = replace(fresh, channel_tip="9"*40)
            elif update == "tree":
                fresh = replace(fresh, head_tree="9"*40, merge_tree="9"*40)
            else:
                if update == "sections":
                    fresh.candidate["sections"]["dtc"]["P0001"]["ar"] = "changed"
                elif update == "files":
                    fresh.candidate["files"][PATH] = "0"*64
                else:
                    fresh.candidate[update] = "changed"
            session = proposed.ReviewSession(self.policy, self.obs)
            with self.subTest(field=update), self.assertRaisesRegex(ValueError, "release changed"):
                session.evaluate(fresh, self.comment, self.assertion())

    def test_fresh_successful_rerun_invalidates_previous_decision(self):
        o = self.obs
        fresh = replace(o, latest_run=dict(o.latest_run, run_attempt=2),
                        verify_jobs=(dict(o.verify_jobs[0], run_attempt=2, id=900),))
        with self.assertRaisesRegex(ValueError, "release changed"):
            self.session.evaluate(fresh, self.comment, self.assertion())

    def test_new_head_even_if_tree_unchanged(self):
        fresh = copy.deepcopy(self.obs)
        fresh.pr["head"]["sha"] = "5"*40
        fresh.latest_run["head_sha"] = fresh.verify_jobs[0]["head_sha"] = "5"*40
        with self.assertRaisesRegex(ValueError, "release changed"):
            self.session.evaluate(fresh, self.comment, self.assertion())

    def test_foreign_repository(self):
        self.obs.pr["head"]["repo"]["id"] = 123
        with self.assertRaisesRegex(ValueError, "repository"):
            proposed.ReviewSession(self.policy, self.obs)

    def test_deleted_decision(self):
        with self.assertRaisesRegex(ValueError, "decision"):
            self.session.evaluate(self.obs, None, self.assertion())

    def test_failed_checks_stale_job_or_missing_verify(self):
        o = self.obs
        for changes in (dict(integrity_verified=False), dict(outstanding_changes=True),
                        dict(verify_jobs=()), dict(verify_jobs=o.verify_jobs*2),
                        dict(latest_run=dict(o.latest_run, workflow_id=10)),
                        dict(latest_run=dict(o.latest_run, run_attempt=2)),
                        dict(latest_run=dict(o.latest_run, conclusion="failure")),
                        dict(verify_jobs=(dict(o.verify_jobs[0], conclusion="skipped"),)),
                        dict(verify_jobs=(dict(o.verify_jobs[0], head_sha="0"*40),))):
            with self.assertRaises(ValueError):
                proposed.ReviewSession(self.policy, replace(o, **changes))

    def test_wrong_branch_unmerged_or_mismatched_tree(self):
        o = self.obs
        for obs in (replace(o, main="9"*40), replace(o, merge_tree="9"*40),
                    replace(o, pr=dict(o.pr, merged_at=None)),
                    replace(o, pr=dict(o.pr, base=dict(o.pr["base"], ref="feature")))):
            with self.assertRaises(ValueError):
                proposed.ReviewSession(self.policy, obs)

    def test_reject_unreviewed_dependency_or_workflow_change(self):
        for path in ("ci/authorize_website.py", proposed.WORKFLOW, "website-library/sections/dtc/other.json"):
            with self.assertRaises(ValueError):
                proposed.ReviewSession(self.policy, replace(self.obs, changed_paths=frozenset({path, "WORK_STATUS.md"})))
