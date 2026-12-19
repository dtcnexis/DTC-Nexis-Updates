"""Read-only, branch-specific compatibility rehearsal for PR 31. No GitHub writes."""
import tempfile
from pathlib import Path

import github_owner_preview as owner
from test_website_channel import ChannelTest
from website_library import encode, read_snapshot, require, sha

HEAD = "17c735254440c95532995b2b40275f548669c6b1"
CONTENT = "27d92ba4162df8810d2dc719c926bbec2cf05884e8bbf1d1564db7664f7d6d86"


def check():
    result = owner.preview(31)
    facts = result["evidence"]
    require(result["head"] == HEAD and result["records"] == 1969 and facts["content"] == CONTENT,
            "PR 31 differs from the verified P3 snapshot")
    require(result["publication_authorized"] is False and result["status"] == "no-owner-consent",
            "unexpected approval state")
    with tempfile.TemporaryDirectory() as temp:
        current = Path(temp) / "current.json"
        current.write_bytes(owner.git("show", facts["channel"] + ":current.json"))
        previous = read_snapshot(current)
        require(sha(encode(previous)) == facts["previous"], "wrong channel state")
        reconstructed = owner.rebuild(HEAD, previous)
        require(owner.content(reconstructed) == CONTENT and len(reconstructed["sections"]["dtc"]) == 1969,
                "unexpected source data")
        # Only the payload and the previous channel snapshot are real. No GitHub writes.
        test = ChannelTest()
        try:
            test.setUp()
            test.before, test.after = previous, reconstructed
            test.head = test.pr["head"]["sha"] = HEAD
            test.parents = test.base + " " + test.head
            test.file, = reconstructed["changedFiles"]
            test.seed()
            test.roundtrip()
        finally:
            test.doCleanups()
        print("Isolated Git publish and rollback matched both snapshots byte for byte.")
        print("PR 31 matches all 1969 records. No authorization. GitHub API read checks passed.")


if __name__ == "__main__":
    check()
