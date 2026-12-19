"""Read-only materialization of release facts from GitHub and local Git objects."""
import re
import subprocess
import tempfile
from pathlib import Path

from website_library import build, encode, parse, require, sha
from website_owner_enrollment import check_account
from website_owner_proposal import Observation, REPOSITORY, REPO_ID, WORKFLOW

BASE = "repos/" + REPOSITORY + "/"


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def oid(value):
    require(re.fullmatch("[0-9a-f]{40}", value) and int(value, 16), "invalid ref")
    return value


def controls(revision):
    return sha(git("ls-tree", "-r", oid(revision), "--", "ci", ".github/workflows").decode())


def rebuild(revision, previous):
    # Don't execute a checked-out PR or use untracked files, Git filters or symlinks.
    listing = git("ls-tree", "-rz", oid(revision), "--", "website-library/sections.json",
                  "website-library/sections", "data/master", "volkswagen")
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for record in listing.rstrip(b"\0").split(b"\0"):
            meta, name = record.decode().split("\t", 1)
            mode, kind, blob = meta.split()
            require(kind == "blob" and mode == "100644" and not Path(name).is_absolute()
                    and ".." not in Path(name).parts, "unsafe source")
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(git("cat-file", "blob", oid(blob)))
        return build(root, revision, previous)


def request(route, *, pages=False, raw=False):
    args = ["gh", "api", "--hostname", "github.com", "--method", "GET"]
    if pages:
        args += ["--paginate", "--slurp"]
    if raw:
        args += ["-H", "Accept: application/vnd.github.raw+json"]
    data = parse(subprocess.check_output([*args, route], text=True, timeout=60))
    if pages:
        require(isinstance(data, list) and all(isinstance(p, list) for p in data),
                "unexpected pagination")
        return [r for page in data for r in page]
    return data


class Source:
    def __init__(self, pins):
        pins.validate()
        self.pins = pins

    def account(self):
        repo = request("repos/" + REPOSITORY)
        require(repo["id"] == REPO_ID and repo["full_name"] == REPOSITORY
                and repo["default_branch"] == "main", "repository changed")
        actor = request("user")
        permission = request(BASE + f"collaborators/{self.pins.login}/permission")
        check_account(self.pins, actor, permission)
        return actor, permission

    def tip(self, name):
        return oid(request(BASE + "git/ref/heads/" + name)["object"]["sha"])

    def comment(self, number):
        comments = request(BASE + f"issues/{number}/comments?per_page=100", pages=True)
        # Any later owner comment invalidates an earlier instruction. Never search
        # backwards for a matching command after a revocation or edit.
        return max((c for c in comments if c["user"]["id"] == self.pins.owner_id),
                   key=lambda c: c["id"], default=None)

    def verify_job(self, pr):
        head = oid(pr["head"]["sha"])
        route = f"actions/workflows/{self.pins.workflow_id}/runs"
        runs = request(BASE + route + f"?event=pull_request&head_sha={head}&per_page=100")
        require(0 < runs["total_count"] == len(runs["workflow_runs"]), "ambiguous CI history")
        run = max(runs["workflow_runs"], key=lambda r: r["id"])
        require(run["path"] == WORKFLOW and run["workflow_id"] == self.pins.workflow_id
                and run["head_branch"] == pr["head"]["ref"]
                and any(p["number"] == pr["number"] for p in run["pull_requests"]),
                "run not bound to this PR")
        jobs = request(BASE + f"actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100")
        require(jobs["total_count"] == len(jobs["jobs"]), "truncated jobs")
        return run, tuple(j for j in jobs["jobs"] if j["name"] == "verify")

    def observe(self, number, frozen=None):
        require(type(number) is int and number > 0, "invalid PR number")
        pr = request(BASE + f"pulls/{number}")
        require(pr["number"] == number and pr["merged_at"] and pr["state"] == "closed",
                "owner trial requires a previously merged PR; no merge performed")
        _, permission = self.account()
        main, channel = self.tip("main"), self.tip("website-data")
        require(pr["merge_commit_sha"] == main and controls(main) == self.pins.controls_sha256,
                "unexpected merge or control files")
        head = oid(pr["head"]["sha"])
        tree = git("rev-parse", main + "^{tree}").decode().strip()
        head_tree = git("rev-parse", head + "^{tree}").decode().strip()
        require(tree == head_tree, "tree changed")
        changes = request(BASE + f"pulls/{number}/files?per_page=100", pages=True)
        require(changes and all(f["status"] in ("added", "modified") for f in changes),
                "unsupported file changes")
        paths = frozenset(f["filename"] for f in changes)
        reviews = request(BASE + f"pulls/{number}/reviews?per_page=100", pages=True)
        latest = {r["user"]["id"]: r["state"] for r in sorted(reviews, key=lambda x: x["id"])
                  if r["state"] != "COMMENTED"}
        run, jobs = self.verify_job(pr)
        envelope = request(BASE + f"contents/current.json?ref={channel}", raw=True)
        require(sha(envelope["payload"]) == envelope["sha256"], "previous digest")
        previous = parse(envelope["payload"])
        candidate = rebuild(main, previous)
        require(set(candidate["changedFiles"]) <= paths, "unreviewed source change")
        if frozen is not None:
            candidate["publishedAt"] = frozen["publishedAt"]
            require(encode(candidate) == encode(frozen), "staged payload changed")
        require((main, channel) == (self.tip("main"), self.tip("website-data")), "refs moved")
        return Observation(pr, main, head_tree, tree, channel, paths, permission, run, jobs,
                           candidate, previous, True, "CHANGES_REQUESTED" in latest.values())
