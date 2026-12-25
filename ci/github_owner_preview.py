"""Read-only GitHub owner policy proposal. Never returns a publication permit.

Run from a trusted Updates checkout with the PR and base Git objects present.
The channel adapter consumes evidence only after checking the trusted event.
"""
import argparse
import json
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from website_library import build, encode, parse, read_snapshot, require, sha

REPO = "dtcnexis/DTC-Nexis-Updates"
REPO_ID = 1423866611
OWNER_ID = 74399489
OWNER = "jamilsy"
WORKFLOW_ID = 432777037
WORKFLOW = ".github/workflows/website-library.yml"
ACTIONS_APP_ID = 15368
MAX_AGE = 600


def get(path, *, pages=False, raw=False):
    args = ["gh", "api", "--hostname", "github.com", "--method", "GET"]
    if pages:
        rows = []
        for page in range(1, 101):
            batch = get(f"{path}&page={page}")
            require(isinstance(batch, list) and len(batch) <= 100, "invalid response page")
            rows.extend(batch)
            if len(batch) < 100:
                return rows
        raise ValueError("review exceeds inspection limit")
    if raw:
        args += ["-H", "Accept: application/vnd.github.raw+json"]
    return parse(subprocess.check_output([*args, f"repos/{REPO}/{path}"], text=True, timeout=60))


def owner(user):
    return (user["id"] == OWNER_ID and user["login"] == OWNER and user["type"] == "User")


def oid(value):
    require(re.fullmatch("[0-9a-f]{40}", value) and int(value, 16), "invalid object ID")
    return value


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args])


def tip(branch):
    return oid(get("git/ref/heads/" + branch)["object"]["sha"])


def rebuild(revision, previous):
    # Read committed source bytes without checking out or executing the PR.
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


def content(snapshot):
    # Rebuilding after merge necessarily changes revision and publishedAt. Bind
    # every other field, including file hashes, the diff and all translations.
    return sha(encode({k: v for k, v in snapshot.items() if k not in ("revision", "publishedAt")}))


def association(pr, run, job):
    """Match immutable event values from the existing Actions verify step.

    Only open historical PRs may be inspected without P6 evidence. An absent
    association cannot turn a historical job into a publication decision.
    """
    base, head = oid(pr["base"]["sha"]), oid(pr["head"]["sha"])
    links = run["pull_requests"]
    require(isinstance(links, list) and len(links) <= 1, "ambiguous PR association")
    if links:
        link = links[0]
        require(link["number"] == pr["number"] and link["head"]["sha"] == head
                and link["base"]["sha"] == base, "conflicting PR association")
    else:
        require(pr["merged"] and pr["merged_at"] and pr["state"] == "closed",
                "missing association on open PR")
    marker = f"P6 PR {pr['number']} {base} {head}"
    steps = [step for step in job["steps"] if step["name"].startswith("P6 PR ")]
    if not steps:
        require(links and not pr["merged"] and not pr["merged_at"] and pr["state"] == "open",
                "missing retained PR evidence")
        return None
    require(len(steps) == 1 and steps[0]["name"] == marker and steps[0]["status"] == "completed"
            and steps[0]["conclusion"] == "success", "wrong or incomplete PR evidence")
    if pr["merged_at"]:
        merge = oid(pr["merge_commit_sha"])
        require(pr["merged"] and pr["state"] == "closed" and
                git("show", "-s", "--format=%P", merge).decode().split() == [base, head],
                "unexpected merge parents")
        require(timestamp(run["updated_at"]) < timestamp(pr["merged_at"]),
                "verification did not precede merge")
    return marker


def complete_pages(endpoint, key):
    result = get(endpoint)
    total = result["total_count"]
    # Refuse results at the API's search cap: the newest result must be unambiguous.
    require(type(total) is int and 0 <= total < 1000, "invalid or capped Actions result count")
    rows = []
    for offset in range(0, max(total, 1), 100):
        if offset:
            result = get(f"{endpoint}&page={offset // 100 + 1}")
        batch = result[key]
        require(result["total_count"] == total and isinstance(batch, list)
                and len(batch) == min(100, total - offset), "incomplete Actions result pages")
        rows.extend(batch)
    require(len({row["id"] for row in rows}) == total, "duplicate Actions results")
    return rows


def retained_runs(head):
    # Actions search can omit an existing PR run. Use the exact commit's
    # GitHub Actions suites only to discover run IDs, then read the runs afresh.
    suites = complete_pages(f"commits/{head}/check-suites?app_id={ACTIONS_APP_ID}&per_page=100",
                            "check_suites")
    candidates = []
    for suite in suites:
        suite_id = suite["id"]
        require(type(suite_id) is int and suite_id > 0 and suite["head_sha"] == head
                and suite["app"]["id"] == ACTIONS_APP_ID, "unexpected Actions check suite")
        checks = complete_pages(f"check-suites/{suite_id}/check-runs?filter=all&per_page=100",
                                "check_runs")
        run_ids = set()
        for check in checks:
            check_id = check["id"]
            require(type(check_id) is int and check_id > 0, "invalid Actions check run ID")
            match = re.fullmatch(rf"https://github\.com/{re.escape(REPO)}/actions/runs/"
                                 rf"([1-9][0-9]*)/job/{check_id}", check["details_url"])
            require(check["app"]["id"] == ACTIONS_APP_ID and check["head_sha"] == head
                    and check["check_suite"]["id"] == suite_id and match,
                    "unexpected Actions check run")
            run_ids.add(int(match[1]))
        require(len(run_ids) == 1, "Actions check suite has no unique workflow run")
        run_id = run_ids.pop()
        run = get(f"actions/runs/{run_id}")
        require(run["id"] == run_id and run["check_suite_id"] == suite_id
                and run["head_sha"] == head and run["repository"]["id"] == REPO_ID
                and run["head_repository"]["id"] == REPO_ID, "inconsistent Actions run discovery")
        if run["workflow_id"] == WORKFLOW_ID and run["event"] == "pull_request":
            candidates.append(run)
    return candidates


def verify_run(pr):
    head = oid(pr["head"]["sha"])
    endpoint = f"actions/workflows/{WORKFLOW_ID}/runs?event=pull_request&head_sha={head}&per_page=100"
    runs = complete_pages(endpoint, "workflow_runs")
    if not runs:
        runs = retained_runs(head)
    require(runs, "no workflow runs for exact PR head")
    run = max(runs, key=lambda r: r["id"])
    require(run["repository"]["id"] == REPO_ID and run["head_repository"]["id"] == REPO_ID
            and run["workflow_id"] == WORKFLOW_ID and run["event"] == "pull_request"
            and run["path"] == WORKFLOW and run["head_sha"] == head
            and run["head_branch"] == pr["head"]["ref"]
            and run["status"] == "completed" and run["conclusion"] == "success",
            "no successful check for this release")
    jobs = get(f"actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs?per_page=100")
    checks = [j for j in jobs["jobs"] if j["name"] == "verify"]
    require(jobs["total_count"] == len(jobs["jobs"]) and len(checks) == 1, "ambiguous verify")
    job = checks[0]
    require(job["head_sha"] == head and job["run_id"] == run["id"]
            and job["run_attempt"] == run["run_attempt"] and job["status"] == "completed"
            and job["conclusion"] == "success", "failed or stale verify")
    return dict(run=run["id"], attempt=run["run_attempt"], job=job["id"],
                completed=run["updated_at"], association=association(pr, run, job))


# V9 one-time atomic activation. Both the registry and the five already reviewed
# explanation records are pinned; all prior data/files must remain unchanged.
# Atomic publication avoids briefly hiding the bundled V9 examples.
V9_REGISTRY = "website-library/sections.json"
V9_OLD_REGISTRY_HASH = "2f4281944573477b2039672828e11f6c6c0f2be2feb2efd23edc70c955fc9979"
V9_INITIAL_FILES = {
    V9_REGISTRY: "7f036e846da7d626d5a5de232957f3c82f9937f55b4b6ceb0fdac13559e9dab1",
    "website-library/sections/dtc-explain-p/approved-five-review.json": "1a1ebd37c7a0d0fbbd875fabf2279acb7e4ee7a4e2e72446619536b84f83cbfd",
    "website-library/sections/dtc-explain-u/approved-five-review.json": "627b92f5f513fb327f2b57c8dd2902c8ad8777e1d2f3b7f90c988bf6cb2a3ae2",
    "website-library/sections/dtc-explain-oem/approved-five-review.json": "804e4ada72b19736af9c82a03236294d4eadea17ec874dae95df32f38f7deaf0",
}
V9_INITIAL_SECTIONS = {
    "dtc-explain-p": "8ab8b8e0e6d8947a793923ee8ad73ccc04e64418d74b9a984646fb99f4ea8472",
    "dtc-explain-b": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
    "dtc-explain-c": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
    "dtc-explain-u": "3315e1017b8ce14bc70ed555d2cde32ae633c4a47d599127532493d15d985f29",
    "dtc-explain-oem": "2e894b2e5455479501ef56e862f02b9f237921bf07b9477a1f71945d722c16f1",
}


def v9_initial_registry(snapshot, previous):
    old, new = previous["sections"], snapshot["sections"]
    files, prior = snapshot["files"], previous["files"]
    routes = set(V9_INITIAL_SECTIONS)
    if len(old) != 46 or set(old) & routes or set(new) != set(old) | routes:
        return False
    if prior.get(V9_REGISTRY) != V9_OLD_REGISTRY_HASH:
        return False
    if set(prior) & (set(V9_INITIAL_FILES) - {V9_REGISTRY}):
        return False
    return (set(snapshot["changedFiles"]) == set(V9_INITIAL_FILES)
            and files == {**prior, **V9_INITIAL_FILES}
            and all(new[k] == old[k] for k in old)
            and all(sha(encode(new[k])) == digest for k, digest in V9_INITIAL_SECTIONS.items()))


def binding(pr, permission, main, channel, paths, snapshot, previous, check, *, registry=False):
    head, base = oid(pr["head"]["sha"]), oid(pr["base"]["sha"])
    require(pr["base"]["ref"] == "main" and not pr["draft"] and pr["auto_merge"] is None
            and owner(pr["user"]) and owner(permission["user"]) and permission["permission"] == "admin",
            "expected manual owner PR and current admin permission")
    for ref in (pr["base"], pr["head"]):
        require(ref["repo"]["id"] == REPO_ID and ref["repo"]["full_name"] == REPO, "foreign PR")
    if pr["merged_at"]:
        require(pr["state"] == "closed" and pr["merged"] and owner(pr["merged_by"])
                and main == pr["merge_commit_sha"], "not the current owner merge")
    else:
        require(pr["state"] == "open" and not pr["merged"] and main == base, "stale or closed PR")
    tree = git("rev-parse", head + "^{tree}").decode().strip()
    if pr["merged_at"]:
        require(git("rev-parse", main + "^{tree}").decode().strip() == tree, "merge differs")
    changed = {f["filename"] for f in paths}
    require(len(changed) == len(paths) == pr["changed_files"], "incomplete PR paths")
    if registry:
        original_registry = changed == {"website-library/sections.json"} and paths[0]["status"] == "modified"
        exact_v9 = (v9_initial_registry(snapshot, previous)
                    and changed == set(V9_INITIAL_FILES)
                    and all(f["status"] == ("modified" if f["filename"] == V9_REGISTRY else "added")
                            for f in paths))
        require(original_registry or exact_v9, "registry activation must contain only the exact approved registry scope")
    else:
        require(all(f["status"] in ("added", "modified") and
            (f["filename"] == "WORK_STATUS.md" or re.fullmatch(
                r"website-library/sections/[a-z][a-z0-9-]*/[A-Za-z0-9_-]+\.json", f["filename"]))
            for f in paths), "only scoped data changes can be proposed")
    actual = set(git("diff", "--name-only", "-z", base, head).decode().rstrip("\0").split("\0"))
    require(actual == changed and snapshot["revision"] == head and snapshot["changedFiles"]
            and set(snapshot["changedFiles"]) <= changed, "unexpected inputs")
    return dict(policy="DTC-NEXIS-AUTH-20261219-P6", repository=REPO, repository_id=REPO_ID,
                owner_id=OWNER_ID, pr=pr["number"], head=head, base=base, tree=oid(tree),
                destination="website-data", channel=oid(channel), previous=sha(encode(previous)),
                content=content(snapshot), verify=check)


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def decision(pr, facts, comments, now):
    """Report only. A matching comment cannot authorize publication in this branch."""
    digest = sha(encode(facts))
    result = dict(pr=pr["number"], head=facts["head"], digest=digest,
                  status="no-owner-consent", publication_authorized=False)
    latest = max((c for c in comments if c["user"]["id"] == OWNER_ID),
                 key=lambda c: c["id"], default=None)
    if not latest or latest["body"] != "/dtc-publish " + digest:
        return result
    require(facts["verify"]["association"] == f"P6 PR {pr['number']} {facts['base']} {facts['head']}",
            "legacy check is inspection only")
    when = timestamp(latest["created_at"])
    require(owner(latest["user"]) and latest["performed_via_github_app"] is None
            # GitHub may label the pinned, current admin as CONTRIBUTOR outside the org.
            # binding() independently verified the actual admin permission and owner identity.
            and latest["author_association"] in {"MEMBER", "OWNER", "COLLABORATOR", "CONTRIBUTOR"}
            and latest["issue_url"] == f"https://api.github.com/repos/{REPO}/issues/{pr['number']}"
            and latest["created_at"] == latest["updated_at"], "not an original owner decision")
    require(timestamp(facts["verify"]["completed"]) < when <= now
            and (now - when).total_seconds() < MAX_AGE, "expired or premature decision")
    if pr["merged_at"]:
        require(when < timestamp(pr["merged_at"]), "decision came after merge")
    return dict(result, status="matched-merge-preview" if pr["merged_at"] else "matched-open-preview",
                comment_id=latest["id"])


def preview(number, staged=None, *, standing=False, registry=False):
    require(type(number) is int and number > 0, "invalid PR")
    pr = get(f"pulls/{number}")
    require(pr["number"] == number, "wrong PR")
    main, channel = tip("main"), tip("website-data")
    envelope = get(f"contents/current.json?ref={channel}", raw=True)
    require(sha(envelope["payload"]) == envelope["sha256"], "channel integrity failure")
    previous = parse(envelope["payload"])
    snapshot = rebuild(pr["head"]["sha"], previous)
    require(not pr["merged_at"] or staged is not None, "merged preview requires staged snapshot")
    if staged is not None:
        expected = main if pr["merged_at"] else pr["head"]["sha"]
        require(staged["revision"] == expected and content(staged) == content(snapshot),
                "staged release does not match the reviewed content")
    paths = get(f"pulls/{number}/files?per_page=100", pages=True)
    reviews = get(f"pulls/{number}/reviews?per_page=100", pages=True)
    latest = {r["user"]["id"]: r["state"] for r in sorted(reviews, key=lambda x: x["id"])
              if r["state"] != "COMMENTED"}
    require("CHANGES_REQUESTED" not in latest.values(), "outstanding objections")
    permission = get(f"collaborators/{OWNER}/permission")
    facts = binding(pr, permission, main, channel, paths, snapshot, previous, verify_run(pr), registry=registry)
    comments = get(f"issues/{number}/comments?per_page=100", pages=True)
    fresh = get(f"pulls/{number}")
    require((main, channel) == (tip("main"), tip("website-data"))
            and fresh["head"]["sha"] == facts["head"] and fresh["base"]["sha"] == facts["base"]
            and fresh["updated_at"] == pr["updated_at"] and fresh["state"] == pr["state"],
            "PR or channel changed during inspection")
    if pr["merged_at"]:
        require(get(f"collaborators/{OWNER}/permission") == permission
                and verify_run(fresh) == facts["verify"]
                and get(f"issues/{number}/comments?per_page=100", pages=True) == comments,
                "authorization changed during inspection")
    require(not registry or standing, "registry requires scoped standing activation")
    if standing:
        # Standing authority is restricted to freshly reviewed, owner-merged
        # additive data. A manual owner comment takes precedence; a non-matching
        # comment cannot silently become consent.
        require(pr["merged_at"] and number > 37 and facts["verify"]["attempt"] == 1
                and facts["verify"]["association"] == f"P6 PR {number} {facts['base']} {facts['head']}",
                "standing release requires a new exact verified merge")
        require(not any(c["user"]["id"] == OWNER_ID for c in comments),
                "owner commented; use explicit owner review")
        result = dict(pr=number, head=facts["head"], digest=sha(encode(facts)),
                      status="matched-standing-preview", publication_authorized=False)
    else:
        result = decision(pr, facts, comments, datetime.now(timezone.utc))
    return dict(result, evidence=facts, records=sum(map(len, snapshot["sections"].values())))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", type=int)
    parser.add_argument("--candidate", type=Path, help="optionally compare an existing release snapshot")
    args = parser.parse_args()
    print(json.dumps(preview(args.pr, read_snapshot(args.candidate) if args.candidate else None), indent=2))
    # Never substitute this inspection command for the fail-closed production CLI.
    raise SystemExit(2)
