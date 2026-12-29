"""Prepare the website-data commit in a detached worktree. Only the workflow pushes it."""
import os
import subprocess
import sys
from pathlib import Path

import authorize_website
import website_transition as transport
from website_manifest import materialize, distribute, digest
import github_owner_preview as owner
from website_library import encode, parse, read_snapshot, require, sha

# Reviewed source only. Never accept this choice from dispatch inputs or the PR.
ACTIVE_POLICY = "verified-data-auto"
LEGACY_LIMIT = 32 * 1024 * 1024


def git(root, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root), *args])


def context(operation, revision):
    env = os.environ
    kind = "workflow_dispatch" if operation == "rollback" else "push"
    require(env["GITHUB_ACTIONS"] == "true" and env["GITHUB_REPOSITORY"] == owner.REPO
            and env["GITHUB_REPOSITORY_ID"] == str(owner.REPO_ID)
            and env["GITHUB_WORKFLOW_REF"] == f"{owner.REPO}/{owner.WORKFLOW}@refs/heads/main"
            and env["GITHUB_REF"] == "refs/heads/main" and env["GITHUB_EVENT_NAME"] == kind
            and env["GITHUB_ACTOR"] == env["GITHUB_TRIGGERING_ACTOR"] == owner.OWNER
            and env["GITHUB_ACTOR_ID"] == str(owner.OWNER_ID)
            and env["GITHUB_SHA"] == revision and env["GITHUB_RUN_ATTEMPT"] == "1",
            "expected original owner run on main")
    event = parse(Path(env["GITHUB_EVENT_PATH"]).read_text())
    require(owner.owner(event["sender"]) and event["ref"] == "refs/heads/main", "wrong sender or ref")
    if operation == "rollback":
        require(event["inputs"]["action"] == "rollback", "not a rollback request")
    else:
        require(event["after"] == revision and event["forced"] is False
                and event["deleted"] is False, "unexpected push")
    return event


def consent(candidate, previous, tip, revision, event, *, standing=False, registry=False, transition=False):
    require(candidate["revision"] == revision, "incorrect candidate revision")
    pulls = owner.get(f"commits/{revision}/pulls?per_page=100", pages=True)
    numbers = [pr["number"] for pr in pulls if pr["merged_at"] and pr["base"]["ref"] == "main"
               and pr["merge_commit_sha"] == revision]
    require(len(numbers) == 1, "expected exactly one merged PR")
    result = owner.preview(numbers[0], candidate, standing=standing, registry=registry, transition=transition)
    facts = result["evidence"]
    require(result["status"] == ("matched-standing-preview" if standing else "matched-merge-preview")
            and result["pr"] == numbers[0]
            and facts["base"] == event["before"] and facts["channel"] == tip
            and facts["previous"] == sha(encode(previous)), "no exact owner approval")
    parents = owner.git("show", "-s", "--format=%P", revision).decode().split()
    require(parents == [facts["base"], facts["head"]], "expected reviewed merge parents")
    return dict(pr=numbers[0], comment=result.get("comment_id"), digest=result["digest"], evidence=facts,
                **({"standing": ("owner-approved-card-registry" if registry else "owner-approved-additive-data")} if standing else {}))



def additive_only(candidate, previous):
    """Standing authority: add cited records via new JSON files; no edits/deletions.
    Existing snapshots and registry must remain byte/record-identical. All other
    changes stay on the explicit owner approval path.
    """
    import re
    old, new = previous["sections"], candidate["sections"]
    if set(old) != set(new) or any(
            key not in new[section] or new[section][key] != row
            for section, rows in old.items() for key, row in rows.items()):
        return False
    if any(candidate["files"].get(path) != digest for path, digest in previous["files"].items()):
        return False
    paths = set(candidate["files"]) - set(previous["files"])
    if not paths or paths != set(candidate["changedFiles"]) or not all(
            re.fullmatch(r"website-library/sections/[a-z][a-z0-9-]*/[A-Za-z0-9_-]+\.json", path)
            for path in paths):
        return False
    additions = [row for section, rows in new.items() for key, row in rows.items()
                 if key not in old[section]]
    if not additions or not all(isinstance(row.get("source"), str) and row["source"].startswith("https://")
                                for row in additions):
        return False
    return True


# One-time data-channel activation identical to the already-deployed reader.
_BASE_REGISTRY_HASH = 'a183f253306f5f6dbd80e997d2a720f4292d95df19f1ded350f8942a5b1be99e'
_CARD_REGISTRY_HASH = '5626b6c70feecea72172b50958a79c828fef8993e047c698b4d704b688c93977'
_CARD_ROUTES = frozenset(['card-vehicleinfo', 'card-vehicleengine', 'card-vehicletransmission', 'card-vehiclesystems', 'card-vehiclefuse', 'card-vehiclemaintenance', 'card-wiring-diagrams', 'card-remote-key-maintenance', 'card-timing-belt-chain', 'card-torque-specifications', 'card-ecu-list', 'card-vehiclestartmycar', 'card-vehiclepdf', 'card-servicereset', 'card-resetbrake', 'card-resetbattery', 'card-resetdpf', 'card-resetthrottle', 'card-resettpms', 'card-servicevideo', 'card-doorsystems', 'card-wheel-0', 'card-wheel-1', 'card-wheel-2', 'card-electrical', 'card-sensortests', 'card-networktests', 'card-vehiclelighting', 'card-trailer', 'card-multimedia'])
_REGISTRY_FILE = "website-library/sections.json"


def registry_only(candidate, previous):
    if owner.v9_initial_registry(candidate, previous):
        return True
    old, new = previous["sections"], candidate["sections"]
    # NOT APPROVED: proposed one-time empty engine-family-links registry transition.
    # This branch is reviewed separately; it never grants ordinary data changes.
    family_prior = frozenset(['dtc', 'makes', 'models', 'years', 'engines', 'fuel-types', 'transmissions', 'sensors-multimeter', 'fuses-relays', 'can-bus', 'obd2', 'trailer-7-pin', 'trailer-13-pin', 'card-vehicleinfo', 'card-vehicleengine', 'card-vehicletransmission', 'card-vehiclesystems', 'card-vehiclefuse', 'card-vehiclemaintenance', 'card-wiring-diagrams', 'card-remote-key-maintenance', 'card-timing-belt-chain', 'card-torque-specifications', 'card-ecu-list', 'card-vehiclestartmycar', 'card-vehiclepdf', 'card-servicereset', 'card-resetbrake', 'card-resetbattery', 'card-resetdpf', 'card-resetthrottle', 'card-resettpms', 'card-servicevideo', 'card-doorsystems', 'card-wheel-0', 'card-wheel-1', 'card-wheel-2', 'card-electrical', 'card-sensortests', 'card-networktests', 'card-vehiclelighting', 'card-trailer', 'card-multimedia', 'dtc-oem', 'component-directory', 'symptom-diagnostics', 'dtc-explain-p', 'dtc-explain-b', 'dtc-explain-c', 'dtc-explain-u', 'dtc-explain-oem'])
    if set(old) == family_prior and set(new) == family_prior | {"engine-family-links"}:
        return (previous.get("format") == candidate.get("format") == 1
                and new["engine-family-links"] == {}
                and all(new[k] == old[k] for k in old)
                and previous["files"].get(_REGISTRY_FILE) == '7f036e846da7d626d5a5de232957f3c82f9937f55b4b6ceb0fdac13559e9dab1'
                and candidate["files"].get(_REGISTRY_FILE) == '38db6a416684a2231cc05a3905f4334757b95588ccdcef433774584e1215eaa5'
                and candidate["changedFiles"] == [_REGISTRY_FILE]
                and {k:v for k,v in previous["files"].items() if k != _REGISTRY_FILE} ==
                    {k:v for k,v in candidate["files"].items() if k != _REGISTRY_FILE})
    # The owner's Dec23 approved shared data paths. Exact empty registry activation
    # only, after independently deployed and verified site readers. No ordinary
    # additions, permission modifications or existing record edits can qualify.
    new_routes = frozenset(['dtc-oem', 'component-directory', 'symptom-diagnostics'])
    old_registry = frozenset(['dtc', 'makes', 'models', 'years', 'engines', 'fuel-types', 'transmissions', 'sensors-multimeter', 'fuses-relays', 'can-bus', 'obd2', 'trailer-7-pin', 'trailer-13-pin', 'card-vehicleinfo', 'card-vehicleengine', 'card-vehicletransmission', 'card-vehiclesystems', 'card-vehiclefuse', 'card-vehiclemaintenance', 'card-wiring-diagrams', 'card-remote-key-maintenance', 'card-timing-belt-chain', 'card-torque-specifications', 'card-ecu-list', 'card-vehiclestartmycar', 'card-vehiclepdf', 'card-servicereset', 'card-resetbrake', 'card-resetbattery', 'card-resetdpf', 'card-resetthrottle', 'card-resettpms', 'card-servicevideo', 'card-doorsystems', 'card-wheel-0', 'card-wheel-1', 'card-wheel-2', 'card-electrical', 'card-sensortests', 'card-networktests', 'card-vehiclelighting', 'card-trailer', 'card-multimedia'])
    if set(old) == old_registry and set(new) == old_registry | new_routes:
        return (all(new[k] == old[k] for k in old)
                and all(new[k] == {} for k in new_routes)
                and previous["files"].get(_REGISTRY_FILE) == _CARD_REGISTRY_HASH
                and candidate["files"].get(_REGISTRY_FILE) == '2f4281944573477b2039672828e11f6c6c0f2be2feb2efd23edc70c955fc9979'
                and set(candidate["changedFiles"]) == {_REGISTRY_FILE}
                and {k:v for k,v in previous["files"].items() if k != _REGISTRY_FILE} ==
                    {k:v for k,v in candidate["files"].items() if k != _REGISTRY_FILE})
    if set(old) & _CARD_ROUTES or set(new) != set(old) | _CARD_ROUTES:
        return False
    if len(old) != 13 or any(new[k] != old[k] for k in old) or any(new[k] != {} for k in _CARD_ROUTES):
        return False
    if previous["files"].get(_REGISTRY_FILE) != _BASE_REGISTRY_HASH or candidate["files"].get(_REGISTRY_FILE) != _CARD_REGISTRY_HASH:
        return False
    return (set(candidate["changedFiles"]) == {_REGISTRY_FILE}
            and {k:v for k,v in previous["files"].items() if k != _REGISTRY_FILE} ==
                {k:v for k,v in candidate["files"].items() if k != _REGISTRY_FILE})


def verified(raw):
    wrapper = parse(raw.decode("utf8"))
    require(set(wrapper) == {"payload", "sha256"} and sha(wrapper["payload"]) == wrapper["sha256"],
            "invalid snapshot envelope")
    return parse(wrapper["payload"])


def stage(root, candidate_path, operation, revision):
    """Validate before changing either snapshot. The workflow discards failed worktrees."""
    owner.oid(revision)
    require(operation in ("publish", "rollback", "segment"), "unknown operation")
    require(ACTIVE_POLICY in ("independent", "github-owner", "verified-data-auto"), "unknown policy")
    current, backup = root / "current.json", root / "previous.json"
    require(not current.is_symlink() and not backup.is_symlink(), "linked snapshot")
    require(not git(root, "status", "--porcelain"), "unclean channel")
    tip = owner.oid(git(root, "rev-parse", "HEAD").decode().strip())
    old = current.read_bytes()
    previous = verified(materialize(root, old))
    receipt = dict(policy=ACTIVE_POLICY, operation=operation, revision=revision, channel=tip,
                   run=os.environ["GITHUB_RUN_ID"], actor=os.environ["GITHUB_ACTOR"])
    if operation == "rollback":
        target = backup.read_bytes()
        verified(materialize(root, target))
        transport.rollback_parent(root, git, target)
        if ACTIVE_POLICY in ("github-owner", "verified-data-auto"):
            context(operation, revision)
            permission = owner.get(f"collaborators/{owner.OWNER}/permission")
            require(owner.owner(permission["user"]) and permission["permission"] == "admin"
                    and owner.tip("main") == revision and owner.tip("website-data") == tip,
                    "rollback identity or channel changed")
    else:
        target = candidate_path.read_bytes()
        candidate = verified(target)
        require(candidate["revision"] == revision, "unrelated candidate")
        if operation == "segment":
            prior = backup.read_bytes()
            transport.check_source(root, git, old, prior)
            verified(prior)
            require(ACTIVE_POLICY == "verified-data-auto", "unexpected policy")
            event = context(operation, revision)
            receipt["approval"] = consent(candidate, previous, tip, revision, event, transition=True)
            require(receipt["approval"]["evidence"]["operation"] == "segment-existing"
                    and candidate_path.read_bytes() == target, "wrong migration approval")
            target = old
        elif all(candidate[key] == previous[key] for key in ("sections", "files")):
            return None
        elif ACTIVE_POLICY == "independent":
            authorize_website.authorize(candidate, previous)
        else:
            event = context(operation, revision)
            registry = ACTIVE_POLICY == "verified-data-auto" and registry_only(candidate, previous)
            standing = ACTIVE_POLICY == "verified-data-auto" and (registry or additive_only(candidate, previous))
            receipt["approval"] = consent(candidate, previous, tip, revision, event, standing=standing, registry=registry)
        if operation != "segment":
            require(candidate_path.read_bytes() == target, "candidate changed")
    require(current.read_bytes() == old and not git(root, "status", "--porcelain"), "channel changed")
    # Only package after the original P6 approval / exact rollback checks.
    if operation == "publish":
        for section, rows in previous["sections"].items():
            require(section in candidate["sections"] and all(
                encode(candidate["sections"][section].get(key)) == encode(row)
                for key, row in rows.items()), "segmented publication must preserve old rows")
    full = materialize(root, target)
    if operation == "publish":
        from website_manifest import publication_limit
        require(len(parse(full.decode())["payload"].encode()) <= publication_limit(), "publication capacity")
    index, _ = distribute(root, full)
    if operation == "rollback":
        index = encode(dict(parse(index.decode()), operation="rollback",
                            **{"from": sha(encode(previous))})).encode()
    manifest = root / "manifest.json"
    require(not manifest.is_symlink(), "linked manifest")
    manifest.write_bytes(index)
    if operation == "publish" and len(target) > LEGACY_LIMIT:
        target = index
    receipt.update(manifest=digest(index), approvedEnvelope=digest(full))
    if operation == "segment":
        require(digest(index) == transport.INDEX and backup.read_bytes() == prior
                and current.read_bytes() == old, "transition changed")
    else:
        backup.write_bytes(old)
        current.write_bytes(target)
    read_snapshot(current)
    read_snapshot(backup)
    receipt.update(before=digest(old), after=digest(target), backup=digest(prior if operation == "segment" else old))
    return receipt


def prepare(root, candidate_path, operation, revision):
    receipt = stage(root, candidate_path, operation, revision)
    if receipt is None:
        return
    git(root, "add", "--", "current.json", "previous.json", "manifest.json", "parts")
    # Check the staged object bytes, including any effects of Git attributes.
    from website_manifest import restore
    staged = parse(git(root, "show", ":manifest.json").decode())
    require(digest(git(root, "show", ":manifest.json")) == receipt["manifest"], "index changed")
    expected = {"manifest.json", "current.json", "previous.json"}
    refs = [staged["metadata"]] + [p for s in staged["sections"] for p in s["parts"]]
    expected.update("parts/" + ref["hash"] + ".json" for ref in refs)
    if operation == "segment":
        expected -= {"current.json", "previous.json"}
    changed = set(git(root, "diff", "--cached", "--no-renames", "--name-only", "-z").decode().rstrip("\0").split("\0"))
    require(changed <= expected and (operation != "segment" or changed == expected), "unexpected paths")
    exact = restore(staged, lambda name: git(root, "show", ":" + name))
    require(sha(encode(exact)) == receipt["approvedEnvelope"], "unapproved staged parts")
    git(root, "commit", "-m", f"Website library {operation} from {revision}", "-m", encode(receipt))
    require(git(root, "rev-parse", "HEAD^").decode().strip() == receipt["channel"]
            and digest(git(root, "show", "HEAD:manifest.json")) == receipt["manifest"]
            and sha(git(root, "show", "HEAD:current.json").decode()) == receipt["after"]
            and sha(git(root, "show", "HEAD:previous.json").decode()) == receipt["backup"],
            "staged snapshots differ")
    return receipt


if __name__ == "__main__":
    channel, candidate, action = sys.argv[1:]
    prepare(Path(channel), Path(candidate), action, os.environ["GITHUB_SHA"])

