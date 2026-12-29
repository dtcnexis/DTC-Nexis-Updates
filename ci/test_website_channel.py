"""Local Git-only exercises. Never use a network remote or a real approval."""
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import github_owner_preview as owner
import website_channel as channel
from website_library import encode, parse, read_snapshot, sha


def envelope(value):
    payload = encode(value)
    return encode(dict(payload=payload, sha256=sha(payload))).encode()


class DefaultsTest(unittest.TestCase):
    def test_release_default_is_scoped_standing_authority(self):
        self.assertEqual(channel.ACTIVE_POLICY, "verified-data-auto")


class ChannelTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.remote, self.work = self.root / "isolated.git", self.root / "checkout"
        self.candidate, self.event = self.root / "candidate.json", self.root / "event.json"
        self.current, self.backup = self.work / "current.json", self.work / "previous.json"
        self.base, self.head, self.revision, self.tree = (x*40 for x in "abfd")
        self.before = dict(revision=self.base, files={}, sections={"dtc": {}})
        self.file = "website-library/sections/dtc/codes.json"
        self.after = dict(revision=self.head, files={self.file: "e"*64}, changedFiles=[self.file],
                          sections={"dtc": {"P0001": {"id": "P0001", "en": "Example"}}})
        self.user = dict(login=owner.OWNER, type="User", id=owner.OWNER_ID)
        self.permission = dict(user=self.user, permission="admin")
        repo = dict(id=owner.REPO_ID, full_name=owner.REPO)
        now = datetime.now(timezone.utc)
        self.time = lambda seconds: (now + timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.pr = dict(number=31, merged=True, state="closed", merged_at=self.time(-5),
                       merged_by=self.user, merge_commit_sha=self.revision, draft=False, auto_merge=None,
                       user=self.user, base=dict(ref="main", sha=self.base, repo=repo),
                       head=dict(ref="test", sha=self.head, repo=repo), updated_at="now", changed_files=1)
        self.check = dict(association=f"P6 PR 31 {self.base} {self.head}", run=1, job=2, attempt=1, completed=self.time(-60))
        self.start(patch.dict(os.environ, dict(GITHUB_ACTIONS="true", GITHUB_RUN_ID="12",
            GITHUB_SHA=self.revision, GITHUB_REPOSITORY=owner.REPO, GITHUB_REPOSITORY_ID=str(owner.REPO_ID),
            GITHUB_ACTOR=owner.OWNER, GITHUB_ACTOR_ID=str(owner.OWNER_ID), GITHUB_TRIGGERING_ACTOR=owner.OWNER,
            GITHUB_EVENT_NAME="push", GITHUB_EVENT_PATH=str(self.event), GITHUB_RUN_ATTEMPT="1",
            GITHUB_WORKFLOW_REF=f"{owner.REPO}/{owner.WORKFLOW}@refs/heads/main", GITHUB_REF="refs/heads/main",
            GIT_ALLOW_PROTOCOL="file", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)))
        self.event.write_text(encode(dict(ref="refs/heads/main", before=self.base, after=self.revision,
                                          sender=self.user, forced=False, deleted=False)))
        channel.git(self.root, "init", "--quiet", "--bare", str(self.remote))
        channel.git(self.root, "init", "--quiet", "-b", "website-data", str(self.work))
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "test@localhost")
        self.git("remote", "add", "origin", self.remote.as_uri())
        self.start(patch.object(owner, "get", side_effect=self.api))
        self.start(patch.object(owner, "git", side_effect=self.source))
        self.start(patch.object(owner, "rebuild", side_effect=lambda *a: self.after))
        self.start(patch.object(owner, "verify_run", side_effect=lambda *a: self.check))
        self.start(patch.object(channel, "ACTIVE_POLICY", "github-owner"))
        self.parents = self.base + " " + self.head
        self.reviews = []
        self.seed()

    def start(self, patcher):
        self.addCleanup(patcher.stop)
        return patcher.start()

    def git(self, *args):
        return channel.git(self.work, *args)

    def push(self):
        self.git("push", "--quiet", "origin", "HEAD:refs/heads/website-data")

    def seed(self):
        self.check["association"] = f"P6 PR 31 {self.base} {self.head}"
        self.current.write_bytes(envelope(self.before))
        self.git("add", "current.json")
        self.git("commit", "-qm", "test snapshot")
        self.push()
        self.tip = self.git("rev-parse", "HEAD").decode().strip()
        self.candidate.write_bytes(envelope(dict(self.after, revision=self.revision)))
        self.paths = [dict(filename=self.file, status="added")]
        facts = owner.binding(self.pr, self.permission, self.revision, self.tip, self.paths,
                              self.after, self.before, self.check)
        self.comment = dict(id=12, user=self.user, author_association="MEMBER",
                            body="/dtc-publish " + sha(encode(facts)), performed_via_github_app=None,
                            created_at=self.time(-30), updated_at=self.time(-30),
                            issue_url=f"https://api.github.com/repos/{owner.REPO}/issues/31")
        self.comments = [self.comment]

    def source(self, command, *args):
        if command == "rev-parse":
            return self.tree.encode()
        if command == "diff":
            return (self.file + "\0").encode()
        self.assertEqual(command, "show")
        return self.parents.encode()

    def api(self, path, **kwargs):
        if path.startswith("commits/"):
            return [self.pr]
        if path.startswith("git/ref/"):
            return dict(object=dict(sha=self.revision if path.endswith("/main") else self.tip))
        if path.startswith("contents/"):
            return parse(envelope(self.before))
        if path.startswith("collaborators/"):
            return self.permission
        if path.startswith("pulls/31/files"):
            return self.paths
        if path.startswith("pulls/31/reviews"):
            return self.reviews
        if path.startswith("issues/31/comments"):
            return self.comments
        self.assertEqual(path, "pulls/31")
        return self.pr

    def prepare(self, operation="publish"):
        return channel.prepare(self.work, self.candidate, operation, self.revision)

    def denied(self, operation="publish"):
        before = (self.git("rev-parse", "HEAD"), self.current.read_bytes(), self.backup.exists())
        with self.assertRaises((ValueError, KeyError)):
            self.prepare(operation)
        self.assertEqual(before, (self.git("rev-parse", "HEAD"), self.current.read_bytes(), self.backup.exists()))

    def rollback_event(self):
        self.tip = self.git("rev-parse", "HEAD").decode().strip()
        os.environ["GITHUB_EVENT_NAME"] = "workflow_dispatch"
        self.event.write_text(encode(dict(sender=self.user, ref="refs/heads/main", inputs={"action": "rollback"})))

    def roundtrip(self):
        original, candidate = self.current.read_bytes(), self.candidate.read_bytes()
        receipt = self.prepare()
        self.push()
        self.assertEqual(parse(self.git("log", "-1", "--format=%b")), receipt)
        self.assertEqual(receipt["approval"]["comment"], self.comment["id"])
        self.assertEqual(channel.git(self.remote, "show", "website-data:current.json"), candidate)
        self.assertEqual(self.backup.read_bytes(), original)
        self.rollback_event()
        self.prepare("rollback")
        self.push()
        self.assertEqual(channel.git(self.remote, "show", "website-data:current.json"), original)
        self.assertEqual(channel.git(self.remote, "show", "website-data:previous.json"), candidate)
        self.assertEqual(read_snapshot(self.current), self.before)

    def standing_setup(self):
        self.pr["number"] = 38
        self.check["association"] = f"P6 PR 38 {self.base} {self.head}"
        self.after["sections"]["dtc"]["P0001"]["source"] = "https://example.test/oem"
        self.comments = []
        self.candidate.write_bytes(envelope(dict(self.after, revision=self.revision)))
        self.start(patch.object(channel, "ACTIVE_POLICY", "verified-data-auto"))
        original_api = self.api
        def api(path, **kwargs):
            if path == "pulls/38": return self.pr
            return original_api(path.replace("pulls/38/", "pulls/31/").replace("issues/38/", "issues/31/"), **kwargs)
        self.start(patch.object(owner, "get", side_effect=api))

    def test_standing_additions_publish_without_comment_and_rollback(self):
        self.standing_setup()
        original = self.current.read_bytes()
        receipt = self.prepare()
        self.assertEqual(receipt["approval"]["standing"], "owner-approved-additive-data")
        self.assertIsNone(receipt["approval"]["comment"])
        self.assertEqual(self.backup.read_bytes(), original)
        self.push()
        self.rollback_event()
        self.prepare("rollback")
        self.assertEqual(self.current.read_bytes(), original)

    def test_standing_old_pr_denied(self):
        self.standing_setup()
        self.pr["number"] = 31
        self.check["association"] = f"P6 PR 31 {self.base} {self.head}"
        self.denied()

    def test_standing_owner_objection_or_comment_denied(self):
        self.standing_setup()
        self.comments = [dict(self.comment, body="cancel")]
        self.denied()
        self.comments = []
        self.reviews = [dict(id=4,user=self.user,state="CHANGES_REQUESTED")]
        self.denied()

    def test_standing_requires_current_admin_and_first_success(self):
        self.standing_setup()
        self.permission = dict(self.permission, permission="write")
        self.denied()
        self.permission = dict(self.permission, permission="admin")
        self.check["attempt"] = 2
        self.denied()

    def test_standing_no_non_https_or_existing_edits_or_registry_change(self):
        self.standing_setup()
        row = self.after["sections"]["dtc"]["P0001"]
        row["source"] = "data/master/file.json"
        self.candidate.write_bytes(envelope(dict(self.after, revision=self.revision)))
        self.denied()
        row["source"] = "https://example.test/oem"
        self.before["sections"]["dtc"]["P0001"] = dict(row, en="Old")
        self.assertFalse(channel.additive_only(self.after,self.before))
        self.before["sections"]["dtc"].clear()
        self.before["files"][self.file] = "f"*64
        self.assertFalse(channel.additive_only(self.after,self.before))
        self.before["files"].clear()
        self.after["sections"]["new_registry"] = {}
        self.assertFalse(channel.additive_only(self.after,self.before))

    def test_standing_infra_change_rejected(self):
        self.standing_setup()
        self.paths = [dict(filename="ci/website_channel.py",status="modified")]
        self.denied()

    def registry_setup(self):
        self.standing_setup()
        self.file = channel._REGISTRY_FILE
        old_sections = {x:{} for x in ("dtc","makes","models","years","engines","fuel-types","transmissions",
                                     "sensors-multimeter","fuses-relays","can-bus","obd2","trailer-7-pin","trailer-13-pin")}
        self.before = dict(revision=self.base,files={self.file:channel._BASE_REGISTRY_HASH},sections=old_sections)
        self.after = dict(revision=self.head,files={self.file:channel._CARD_REGISTRY_HASH},
                          changedFiles=[self.file],sections={**old_sections,**{x:{} for x in channel._CARD_ROUTES}})
        self.paths = [dict(filename=self.file,status="modified")]
        self.current.write_bytes(envelope(self.before))
        self.git("add","current.json");self.git("commit","-qm","registry baseline")
        self.tip=self.git("rev-parse","HEAD").decode().strip()
        self.push()
        self.candidate.write_bytes(envelope(dict(self.after,revision=self.revision)))

    def test_exact_card_registry_one_time_activation(self):
        self.registry_setup()
        receipt=self.prepare()
        self.assertEqual(receipt["approval"]["standing"],"owner-approved-card-registry")
        self.assertEqual(len(read_snapshot(self.current)["sections"]),43)
        self.assertFalse(channel.registry_only(self.after,self.after))

    def test_registry_rejects_nonempty_or_changed_or_extra_routes(self):
        self.registry_setup()
        for modification in ("extra","row","hash","extra_file"):
            from copy import deepcopy
            a=deepcopy(self.after)
            if modification=="extra": a["sections"]["extra"]={}
            elif modification=="row": a["sections"]["card-vehiclemaintenance"]["fake"]={"id":"fake"}
            elif modification=="hash": a["files"][self.file]="c"*64
            else: a["files"]["ci/policy.py"]="f"*64
            self.assertFalse(channel.registry_only(a,self.before))

    def test_registry_cannot_approve_code_changes(self):
        self.registry_setup()
        self.paths = [dict(filename="ci/website_channel.py",status="modified")]
        self.denied()

    def test_owner_publish_receipt_and_exact_rollback(self):
        self.roundtrip()

    def test_p6_split_and_exact_rollback(self):
        original = self.current.read_bytes()
        with patch.object(channel, "LEGACY_LIMIT", 1):
            receipt = self.prepare()
        self.push()
        index = self.current.read_bytes()
        self.assertEqual(parse(index.decode())["format"], 2)
        self.assertEqual(sha(index.decode()), receipt["manifest"])
        self.assertEqual(sha(self.candidate.read_text()), receipt["approvedEnvelope"])
        self.assertEqual(read_snapshot(self.current), parse(parse(self.candidate.read_text())["payload"]))
        self.rollback_event()
        self.prepare("rollback")
        self.assertEqual(self.backup.read_bytes(), index)
        self.assertEqual(self.current.read_bytes(), original)
        self.assertEqual(read_snapshot(self.work / "manifest.json"), read_snapshot(self.current))

    def test_native_pinned_admin_contributor_roundtrip(self):
        self.comments = [dict(self.comment, author_association="CONTRIBUTOR")]
        self.roundtrip()

    def test_independent_policy_never_falls_back(self):
        with patch.object(channel, "ACTIVE_POLICY", "independent"), \
                patch.object(channel.authorize_website, "api", return_value=[]):
            self.denied()
        with patch.object(channel, "ACTIVE_POLICY", "invalid"):
            self.denied()

    def test_no_consent_or_withdrawn_consent(self):
        self.comments = []
        self.denied()
        self.comments = [self.comment, dict(self.comment, id=13, body="cancel")]
        self.denied()

    def test_forgery_or_delegated_application(self):
        self.comments = [dict(self.comment, user=dict(self.user, id=7))]
        self.denied()
        self.comments = [dict(self.comment, performed_via_github_app={"id": 5})]
        self.denied()

    def test_wrong_actor_ref_run_or_event(self):
        for k, v in dict(GITHUB_REF="refs/heads/review", GITHUB_EVENT_NAME="workflow_dispatch",
                         GITHUB_ACTOR_ID="23", GITHUB_TRIGGERING_ACTOR="other", GITHUB_RUN_ATTEMPT="2",
                         GITHUB_REPOSITORY_ID="1", GITHUB_SHA=self.head).items():
            with patch.dict(os.environ, {k: v}):
                self.denied()

    def test_admin_lost_or_approval_revoked_during_check(self):
        self.permission = dict(self.permission, permission="write")
        self.denied()
        self.permission["permission"] = "admin"
        checks = iter([self.comments, []])
        with patch.object(owner, "get", side_effect=lambda path, **kw:
                          next(checks) if path.startswith("issues/") else self.api(path)):
            self.denied()

    def test_changed_run_and_objection(self):
        self.check = dict(self.check, attempt=2)
        self.denied()
        self.reviews = [dict(id=4, user=self.user, state="CHANGES_REQUESTED")]
        self.denied()

    def test_non_merge_or_wrong_parent(self):
        self.parents = self.base
        self.denied()
        self.parents = self.head + " " + self.base
        self.denied()

    def test_staged_tamper_and_invalid_digest(self):
        self.candidate.write_bytes(envelope(dict(self.after, files={}, revision=self.revision)))
        self.denied()
        self.candidate.write_text('{"sha256":"invalid","payload":"{}"}')
        self.denied()

    def test_noop_does_not_rotate_backup(self):
        self.candidate.write_bytes(envelope(dict(self.before, revision=self.revision)))
        self.assertIsNone(self.prepare())
        self.assertFalse(self.backup.exists())

    def test_wrong_rollback_actor_or_wrong_backup(self):
        self.prepare()
        self.rollback_event()
        with patch.dict(os.environ, {"GITHUB_ACTOR": "other"}):
            self.denied("rollback")
        self.backup.write_bytes(envelope(dict(self.before, revision=self.head)))
        self.git("commit", "-qam", "unexpected backup")
        self.rollback_event()
        self.denied("rollback")
