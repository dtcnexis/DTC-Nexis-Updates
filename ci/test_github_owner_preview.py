"""Synthetic GitHub events only. No account writes, merges or workflow dispatches."""
import copy
import unittest
from datetime import timedelta
from unittest.mock import patch

import authorize_website
import github_owner_preview as policy
from website_library import encode, sha


class OwnerPreviewTests(unittest.TestCase):
    def setUp(self):
        self.base, self.head, self.channel, self.tree = (x*40 for x in "abcd")
        self.file = "website-library/sections/dtc/first-1969.json"
        self.owner = dict(id=policy.OWNER_ID, login=policy.OWNER, type="User")
        self.admin = dict(user=self.owner, permission="admin")
        repo = dict(id=policy.REPO_ID, full_name=policy.REPO)
        self.pr = dict(number=31, user=self.owner, draft=False, state="open", auto_merge=None,
                       merged=False, merged_at=None, changed_files=1, updated_at="t",
                       base=dict(ref="main", sha=self.base, repo=repo),
                       head=dict(ref="release/data", sha=self.head, repo=repo))
        self.paths = [dict(filename=self.file, status="added")]
        self.current = dict(format=1, revision=self.head, publishedAt="t", changedFiles=[self.file],
                            files={self.file: "e"*64}, sections={"dtc": {"P0001": {"en": "Example"}}})
        self.previous = dict(revision=self.base, files={}, sections={"dtc": {}})
        self.check = dict(association=f"P6 PR 31 {self.base} {self.head}", run=1, attempt=1, job=2, completed="2026-12-19T10:00:00Z")
        self.now = policy.timestamp("2026-12-19T10:02:00Z")

        def git(command, *args):
            if command == "rev-parse":
                return self.tree.encode()
            self.assertEqual(command, "diff")
            return (self.file + "\0").encode()
        helper = patch.object(policy, "git", side_effect=git)
        self.git = helper.start()
        self.addCleanup(helper.stop)
        self.facts = self.bind()
        time = "2026-12-19T10:01:00Z"
        self.comment = dict(id=42, user=self.owner, created_at=time, updated_at=time,
                            performed_via_github_app=None, author_association="MEMBER",
                            issue_url=f"https://api.github.com/repos/{policy.REPO}/issues/31",
                            body="/dtc-publish " + sha(encode(self.facts)))

    def bind(self, **kw):
        args = dict(pr=self.pr, permission=self.admin, main=self.base, channel=self.channel,
                    paths=self.paths, snapshot=self.current, previous=self.previous, check=self.check)
        return policy.binding(**dict(args, **kw))

    def decide(self, **kw):
        args = dict(pr=self.pr, facts=self.facts, comments=[self.comment], now=self.now)
        return policy.decision(**dict(args, **kw))

    def merged(self):
        return dict(self.pr, state="closed", merged=True, merged_at="2026-12-19T10:01:30Z",
                    merged_by=self.owner, merge_commit_sha="f"*40)

    def test_v9_one_time_atomic_registry_scope(self):
        from copy import deepcopy
        old = dict(revision=self.base, sections={f"existing-{i}": {"known": {"en": "existing"}} for i in range(46)},
                   files={policy.V9_REGISTRY: policy.V9_OLD_REGISTRY_HASH, self.file: "e" * 64})
        new_sections = {"dtc-explain-p": {"P0420": {"en": "first"}, "P0117": {"en": "second"}},
                        "dtc-explain-b": {}, "dtc-explain-c": {}, "dtc-explain-u": {"U0100": {"en": "third"}},
                        "dtc-explain-oem": {"B108107:ford": {"en": "fourth"}, "C00312F:ram": {"en": "fifth"}}}
        hashes = {k: sha(encode(v)) for k, v in new_sections.items()}
        new = dict(revision=self.head, sections={**old["sections"], **new_sections},
                   files={**old["files"], **policy.V9_INITIAL_FILES}, changedFiles=sorted(policy.V9_INITIAL_FILES))
        paths = [dict(filename=k, status="modified" if k == policy.V9_REGISTRY else "added") for k in policy.V9_INITIAL_FILES]
        pr = dict(self.pr, changed_files=len(paths))
        with patch.object(policy, "V9_INITIAL_SECTIONS", hashes):
            self.assertTrue(policy.v9_initial_registry(new, old))
            with patch.object(policy, "git", side_effect=[self.tree.encode(), ("\0".join(sorted(policy.V9_INITIAL_FILES))+"\0").encode()]):
                self.assertEqual(self.bind(pr=pr, paths=paths, snapshot=new, previous=old, registry=True)["head"], self.head)
            for change in ("old_row", "extra_file", "changed_hash", "missing_initial", "extra_route", "new_row", "retry"):
                a,b=deepcopy(new),deepcopy(old)
                if change == "old_row": a["sections"]["existing-0"] = {}
                elif change == "extra_file": a["files"]["extra"] = "0" * 64
                elif change == "changed_hash": a["files"][policy.V9_REGISTRY] = "0" * 64
                elif change == "missing_initial": a["sections"]["dtc-explain-u"] = {}
                elif change == "extra_route": a["sections"]["unexpected"] = {}
                elif change == "new_row": a["sections"]["dtc-explain-p"]["P0420"]["en"] = "other"
                elif change == "retry": b = deepcopy(a)
                self.assertFalse(policy.v9_initial_registry(a,b),change)
            incorrect = [dict(x) for x in paths]; incorrect[-1]["status"] = "modified"
            with self.assertRaises(ValueError):
                self.bind(pr=pr, paths=incorrect, snapshot=new, previous=old, registry=True)

    def test_exact_owner_open_is_preview_only(self):
        result = self.decide()
        self.assertEqual(result["status"], "matched-open-preview")
        self.assertIs(result["publication_authorized"], False)

    def test_native_pinned_admin_with_contributor_label(self):
        facts = self.bind(permission=self.admin)
        comment = dict(self.comment, author_association="CONTRIBUTOR")
        self.assertEqual(self.decide(facts=facts, comments=[comment])["status"], "matched-open-preview")
        with self.assertRaises(ValueError):
            self.decide(comments=[dict(comment, performed_via_github_app={"id": 8})])
        with self.assertRaises(ValueError):
            self.bind(permission=dict(self.admin, permission="write"))

    def test_owner_merge_same_tree_is_preview_only(self):
        pr = self.merged()
        facts = self.bind(pr=pr, main=pr["merge_commit_sha"])
        self.assertEqual(self.facts, facts)
        result = self.decide(pr=pr, facts=facts)
        self.assertEqual(result["status"], "matched-merge-preview")
        self.assertIs(result["publication_authorized"], False)

    def test_no_consent_or_revocation(self):
        for comments in ([], [dict(self.comment, id=43, body="cancel"), self.comment]):
            self.assertEqual(self.decide(comments=comments)["status"], "no-owner-consent")

    def test_wrong_owner_or_app(self):
        forged = dict(self.owner, id=policy.OWNER_ID+1)
        self.assertEqual(self.decide(comments=[dict(self.comment, user=forged)])["status"], "no-owner-consent")
        for update in (dict(user=dict(self.owner, type="Bot")), dict(performed_via_github_app={"id": 8}),
                       dict(user=dict(self.owner, login="renamed")), dict(author_association="NONE")):
            with self.assertRaises(ValueError):
                self.decide(comments=[dict(self.comment, **update)])

    def test_edited_or_other_pr(self):
        for update in (dict(updated_at="later"), dict(issue_url=self.comment["issue_url"]+"0")):
            with self.assertRaises(ValueError):
                self.decide(comments=[dict(self.comment, **update)])

    def test_expired_premature_or_future(self):
        for shift in (-120, 600):
            with self.assertRaises(ValueError):
                self.decide(now=self.now + timedelta(seconds=shift))
        early = "2026-12-19T09:59:59Z"
        with self.assertRaises(ValueError):
            self.decide(comments=[dict(self.comment, created_at=early, updated_at=early)])

    def test_after_merge_not_accepted(self):
        with self.assertRaises(ValueError):
            self.decide(pr=dict(self.merged(), merged_at="2026-12-19T10:00:30Z"))

    def test_stale_digest_on_new_content_attempt_or_channel(self):
        values = [self.bind(snapshot=dict(self.current, files={self.file: "9"*64})),
                  self.bind(snapshot=dict(self.current, sections={"dtc": {"P0001": {"ar": "اختبار"}}})),
                  self.bind(check=dict(self.check, attempt=2)), self.bind(channel="7"*40),
                  self.bind(previous=dict(self.previous, revision="6"*40))]
        for value in values:
            self.assertEqual(self.decide(facts=value)["status"], "no-owner-consent")

    def test_unauthorized_or_automated_merge(self):
        for pr in (dict(self.merged(), merged_by=dict(self.owner, id=78)),
                   dict(self.merged(), auto_merge={"x": 1})):
            with self.assertRaises(ValueError):
                self.bind(pr=pr, main=pr["merge_commit_sha"])

    def test_admin_required(self):
        for level in ("write", "maintain", "read", "none"):
            with self.assertRaises(ValueError):
                self.bind(permission=dict(self.admin, permission=level))

    def test_stale_base_or_wrong_branch_or_fork(self):
        with self.assertRaises(ValueError):
            self.bind(main="9"*40)
        for ref in (dict(base=dict(self.pr["base"], ref="feature")),
                    dict(head=dict(self.pr["head"], repo=dict(id=34, full_name=policy.REPO)))):
            with self.assertRaises(ValueError):
                self.bind(pr=dict(self.pr, **ref))

    def test_mismatched_merge_tree(self):
        self.git.side_effect = [self.tree.encode(), b"1"*40]
        with self.assertRaisesRegex(ValueError, "merge differs"):
            self.bind(pr=self.merged(), main="f"*40)

    def test_changed_scripts_unreviewed_or_deleted_files(self):
        for path in ("ci/authorize_website.py", policy.WORKFLOW, "website-library/sections/dtc/extra.json"):
            with self.assertRaises(ValueError):
                self.bind(paths=[dict(filename=path, status="added")])
        with self.assertRaises(ValueError):
            self.bind(paths=[dict(filename=self.file, status="removed")])

    def test_p6_rejects_an_earlier_unpublished_pr_in_the_candidate(self):
        snapshot = dict(self.current, changedFiles=[
            self.file, "website-library/sections/card-vehiclesystems/se-volvo-2015-2016-abs-eba.json",
        ])
        with self.assertRaisesRegex(ValueError, "unexpected inputs"):
            self.bind(snapshot=snapshot)

    def test_preserve_exact_payload_across_rebuild(self):
        other = dict(self.current, revision="f"*40, publishedAt="later")
        self.assertEqual(policy.content(other), policy.content(self.current))
        other["changedFiles"] = []
        self.assertNotEqual(policy.content(other), policy.content(self.current))

    def test_skipped_publish_is_normal_only_successful_verify_counts(self):
        run = dict(repository=dict(id=policy.REPO_ID), head_repository=dict(id=policy.REPO_ID),
                   workflow_id=policy.WORKFLOW_ID,
                   id=1, run_attempt=1, status="completed", conclusion="success",
                   path=policy.WORKFLOW, event="pull_request", head_sha=self.head,
                   head_branch=self.pr["head"]["ref"], pull_requests=[self.pr],
                   updated_at=self.check["completed"])
        step = dict(name=self.check["association"], status="completed", conclusion="success")
        job = dict(id=2, run_id=1, run_attempt=1, head_sha=self.head, name="verify", steps=[step],
                   status="completed", conclusion="success")
        def verify(r, j):
            responses = [dict(workflow_runs=[r], total_count=1),
                         dict(total_count=2, jobs=[j, dict(name="publish", conclusion="skipped")])]
            with patch.object(policy, "get", side_effect=responses):
                return policy.verify_run(self.pr)
        self.assertEqual(verify(run, job), self.check)
        for altered in (dict(job, conclusion="failure"), dict(job, conclusion="skipped"),
                        dict(job, run_attempt=2), dict(job, head_sha="0"*40)):
            with self.assertRaises(ValueError):
                verify(run, altered)
        with self.assertRaises(ValueError):
            verify(dict(run, conclusion="failure"), job)

    def retained(self, *, pr=None, links=None, steps=None, run_overrides=None):
        pr = self.merged() if pr is None else pr
        repo = {"id": policy.REPO_ID}
        run = dict(repository=repo, head_repository=repo, workflow_id=policy.WORKFLOW_ID,
                   id=1, run_attempt=1, status="completed", conclusion="success",
                   path=policy.WORKFLOW, event="pull_request", head_sha=self.head,
                   head_branch=self.pr["head"]["ref"], pull_requests=[] if links is None else links,
                   updated_at=self.check["completed"])
        run.update(run_overrides or {})
        step = dict(name=self.check["association"], status="completed", conclusion="success")
        job = dict(id=2, run_id=1, run_attempt=1, head_sha=self.head, name="verify",
                   steps=[step] if steps is None else steps, status="completed", conclusion="success")
        replies = [dict(total_count=1, workflow_runs=[run]), dict(total_count=1, jobs=[job])]
        with patch.object(policy, "get", side_effect=replies):
            return policy.verify_run(pr)

    def test_p6_missing_link_after_merge_keeps_same_digest(self):
        before = self.retained(pr=self.pr, links=[self.pr])
        self.assertEqual(self.check, before)
        with patch.object(policy, "git", return_value=(self.base+" "+self.head).encode()):
            after = self.retained()
        self.assertEqual(before, after)
        facts = self.bind(pr=self.merged(), main="f"*40, check=after)
        self.assertEqual(self.decide(pr=self.merged(), facts=facts)["status"], "matched-merge-preview")

    def checks_discovery(self, *, extra_suite=False):
        app = {"id": policy.ACTIONS_APP_ID}
        repo = {"id": policy.REPO_ID}
        run = dict(repository=repo, head_repository=repo, workflow_id=policy.WORKFLOW_ID,
                   id=1, check_suite_id=14, run_attempt=1, status="completed", conclusion="success",
                   event="pull_request", path=policy.WORKFLOW, head_sha=self.head,
                   head_branch=self.pr["head"]["ref"], pull_requests=[],
                   updated_at=self.check["completed"])
        suite = dict(id=14, app=app, head_sha=self.head)
        check = dict(id=2, app=app, head_sha=self.head, check_suite={"id": 14},
                     details_url=f"https://github.com/{policy.REPO}/actions/runs/1/job/2")
        step = dict(name=self.check["association"], status="completed", conclusion="success")
        job = dict(id=2, run_id=1, run_attempt=1, head_sha=self.head, name="verify", steps=[step],
                   status="completed", conclusion="success")
        suites = [suite]
        replies = {
            f"actions/workflows/{policy.WORKFLOW_ID}/runs?event=pull_request&head_sha={self.head}&per_page=100":
                dict(total_count=0, workflow_runs=[]),
            f"commits/{self.head}/check-suites?app_id={policy.ACTIONS_APP_ID}&per_page=100":
                dict(total_count=2 if extra_suite else 1, check_suites=suites),
            "check-suites/14/check-runs?filter=all&per_page=100": dict(total_count=1, check_runs=[check]),
            "actions/runs/1": run,
            "actions/runs/1/attempts/1/jobs?per_page=100": dict(total_count=1, jobs=[job]),
        }
        if extra_suite:
            suites.append(dict(suite, id=15))
            second = dict(check, id=4, check_suite={"id": 15},
                          details_url=f"https://github.com/{policy.REPO}/actions/runs/3/job/4")
            replies["check-suites/15/check-runs?filter=all&per_page=100"] = dict(
                total_count=1, check_runs=[second])
            replies["actions/runs/3"] = dict(run, id=3, check_suite_id=15, conclusion="failure")
        return replies

    def test_p6_recovers_exact_run_via_checks_when_actions_index_is_empty(self):
        replies = self.checks_discovery()
        with patch.object(policy, "get", side_effect=replies.__getitem__) as get, \
                patch.object(policy, "git", return_value=(self.base+" "+self.head).encode()):
            self.assertEqual(policy.verify_run(self.merged()), self.check)
        self.assertEqual([call.args[0] for call in get.call_args_list], list(replies))

    def test_p6_checks_discovery_rejects_latest_failure_and_unresolved_suite(self):
        replies = self.checks_discovery(extra_suite=True)
        with patch.object(policy, "get", side_effect=replies.__getitem__), \
                self.assertRaisesRegex(ValueError, "no successful check"):
            policy.verify_run(self.merged())
        replies["check-suites/15/check-runs?filter=all&per_page=100"] = dict(total_count=0, check_runs=[])
        with patch.object(policy, "get", side_effect=replies.__getitem__), \
                self.assertRaisesRegex(ValueError, "no unique workflow run"):
            policy.verify_run(self.merged())

    def test_p6_checks_discovery_rejects_invalid_links_and_run_binding(self):
        endpoint = "check-suites/14/check-runs?filter=all&per_page=100"
        for field, value in (("app", {"id": 1}), ("head_sha", "e"*40),
                             ("check_suite", {"id": 15}),
                             ("details_url", "https://github.com/other/repo/actions/runs/1/job/2")):
            with self.subTest(field=field):
                replies = self.checks_discovery()
                replies[endpoint]["check_runs"][0][field] = value
                with patch.object(policy, "get", side_effect=replies.__getitem__), \
                        self.assertRaisesRegex(ValueError, "unexpected Actions check run"):
                    policy.verify_run(self.merged())
        replies = self.checks_discovery()
        replies["actions/runs/1"]["check_suite_id"] = 15
        with patch.object(policy, "get", side_effect=replies.__getitem__), \
                self.assertRaisesRegex(ValueError, "inconsistent Actions run discovery"):
            policy.verify_run(self.merged())

    def test_p6_checks_discovery_still_requires_retained_marker(self):
        replies = self.checks_discovery()
        replies["actions/runs/1/attempts/1/jobs?per_page=100"]["jobs"][0]["steps"] = []
        with patch.object(policy, "get", side_effect=replies.__getitem__), \
                self.assertRaisesRegex(ValueError, "missing retained PR evidence"):
            policy.verify_run(self.merged())

    def test_actions_collection_requires_complete_unique_pages(self):
        first = dict(total_count=101, rows=[{"id": i} for i in range(1, 101)])
        last = dict(total_count=101, rows=[{"id": 101}])
        endpoint = "checks?per_page=100"
        with patch.object(policy, "get", side_effect=[first, last]) as get:
            self.assertEqual(len(policy.complete_pages(endpoint, "rows")), 101)
        self.assertEqual([call.args[0] for call in get.call_args_list], [endpoint, endpoint + "&page=2"])
        for reason, second in (
            ("incomplete", dict(total_count=100, rows=[])),
            ("duplicate", dict(total_count=101, rows=[{"id": 1}])),
        ):
            with patch.object(policy, "get", side_effect=[first, second]), \
                    self.assertRaisesRegex(ValueError, reason):
                policy.complete_pages(endpoint, "rows")

    def test_p6_open_needs_link_and_legacy_never_approves(self):
        with self.assertRaises(ValueError):
            self.retained(pr=self.pr)
        old = self.retained(pr=self.pr, links=[self.pr], steps=[])
        legacy = self.bind(check=old)
        self.assertIsNone(old["association"])
        with self.assertRaises(ValueError):
            self.decide(facts=legacy, comments=[dict(self.comment, body="/dtc-publish "+sha(encode(legacy)))])
        for links in ([], [self.pr]):
            with self.assertRaises(ValueError):
                self.retained(links=links, steps=[])

    def test_p6_wrong_or_ambiguous_link_never_falls_back(self):
        for links in ([dict(self.pr, number=30)], [self.pr, self.pr],
                      [dict(self.pr, base={"sha": "9"*40})], [dict(self.pr, head={"sha": "3"*40})]):
            with self.assertRaisesRegex(ValueError, "association"):
                self.retained(links=links)

    def test_p6_reject_nonmatching_evidence_even_with_link(self):
        marker = self.check["association"]
        step = dict(name=marker, status="completed", conclusion="success")
        for steps in ([step, step], [dict(step, name=marker.replace("31", "39"))],
                      [dict(step, name=marker.replace(self.head, "0"*40))],
                      [dict(step, name=marker.replace(self.base, "1"*40))],
                      [dict(step, conclusion="skipped")], [dict(step, status="in_progress")]):
            with self.assertRaisesRegex(ValueError, "evidence"):
                self.retained(links=[self.pr], steps=steps)

    def test_p6_wrong_merge_parents_or_post_merge_check(self):
        for parents in (self.base, self.head+" "+self.base, self.base+" "+"0"*40):
            with patch.object(policy, "git", return_value=parents.encode()), self.assertRaisesRegex(ValueError, "parents"):
                self.retained()
        with patch.object(policy, "git", return_value=(self.base+" "+self.head).encode()), \
                self.assertRaisesRegex(ValueError, "precede merge"):
            self.retained(run_overrides=dict(updated_at=self.merged()["merged_at"]))

    def test_p6_reject_fork_stale_job_and_other_workflow(self):
        for change in (dict(head_repository={"id": 8}), dict(workflow_id=7), dict(event="push"),
                       dict(run_attempt=2), dict(head_branch="other"), dict(conclusion="cancelled")):
            with self.assertRaises(ValueError):
                self.retained(run_overrides=change)

    def test_no_automatic_fallback_in_active_publisher(self):
        self.decide()
        with patch.object(authorize_website, "api", return_value=[]), self.assertRaises(ValueError):
            authorize_website.authorize(self.current, self.previous)

    def test_staged_mismatch_and_changed_refs(self):
        values = [self.pr, dict(payload=encode(self.previous), sha256=sha(encode(self.previous))),
                  self.paths, [], self.admin, [], self.pr]
        for staged, tip, reason in ((dict(self.current, files={}), self.channel, "staged release"),
                                    (self.current, "9"*40, "changed during")):
            with patch.object(policy, "get", side_effect=copy.deepcopy(values)), \
                    patch.object(policy, "tip", side_effect=[self.base, self.channel, self.base, tip]), \
                    patch.object(policy, "rebuild", return_value=self.current), \
                    patch.object(policy, "verify_run", return_value=self.check), self.assertRaisesRegex(ValueError, reason):
                policy.preview(31, staged)

    def test_no_merged_preview_without_staged_snapshot(self):
        values = [self.merged(), dict(payload=encode(self.previous), sha256=sha(encode(self.previous)))]
        with patch.object(policy, "get", side_effect=values), \
                patch.object(policy, "tip", side_effect=["f"*40, self.channel]), \
                patch.object(policy, "rebuild", return_value=self.current), \
                self.assertRaisesRegex(ValueError, "requires staged"):
            policy.preview(31)

    def test_successful_inspection_is_not_a_publisher_exit_code(self):
        import runpy
        from pathlib import Path
        import subprocess
        import sys
        # The CLI exercises the normal read-only flow with simulated API responses.
        values = [self.pr, dict(payload=encode(self.previous), sha256=sha(encode(self.previous))),
                  self.paths, [], self.admin, [], self.pr]
        responses = iter(values)
        def request(args, **kw):
            self.assertEqual(args[:6], ["gh", "api", "--hostname", "github.com", "--method", "GET"])
            path = args[-1]
            if "/git/ref/heads/" in path:
                return encode({"object": {"sha": self.base if path.endswith("/main") else self.channel}})
            if "/actions/workflows/" in path:
                run = dict(repository=dict(id=policy.REPO_ID), head_repository=dict(id=policy.REPO_ID),
                           workflow_id=policy.WORKFLOW_ID,
                           id=1, run_attempt=1, status="completed", conclusion="success",
                           path=policy.WORKFLOW, event="pull_request", head_sha=self.head,
                           head_branch=self.pr["head"]["ref"], pull_requests=[self.pr],
                           updated_at=self.check["completed"])
                return encode(dict(total_count=1, workflow_runs=[run]))
            if "/actions/runs/" in path:
                return encode(dict(total_count=1, jobs=[dict(id=2, run_id=1, run_attempt=1,
                              head_sha=self.head, name="verify", steps=[], status="completed", conclusion="success")]))
            return encode(next(responses))
        def fake(args, **kw):
            if args[0] == "gh":
                return request(args, **kw)
            if args[2] == "ls-tree":
                return b"100644 blob " + b"a"*40 + b"\twebsite-library/sections.json\0"
            if args[2] == "cat-file":
                return b'["dtc"]'
            return self.git(*args[2:])
        with patch.object(sys, "argv", ["github_owner_preview.py", "31"]), \
                patch.object(subprocess, "check_output", side_effect=fake), \
                patch("website_library.build", return_value=self.current), \
                patch("builtins.print"), self.assertRaises(SystemExit) as result:
            runpy.run_path(str(Path(policy.__file__)), run_name="__main__")
        self.assertEqual(result.exception.code, 2)
