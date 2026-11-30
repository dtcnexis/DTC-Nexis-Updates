"""Read-only review check. Build a candidate in memory, never write a release."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "ci"))
from website_library import parse, validate


def read(path):
    return parse(path.read_text(encoding="utf-8"))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def protected_tokens(text):
    return Counter(re.findall(
        r"(?<![A-Za-z0-9])(?:[0-9]+|[A-L]|[A-Z][A-Z0-9]{1,7}|NOx)(?![A-Za-z0-9])"
        r"|\([+-]\)", text))


def verify():
    ledger = read(HERE.parent / "baseline-2042.json")
    source = ledger["source"]
    raw = (REPO / source).read_bytes().replace(b"\r\n", b"\n")
    check(hashlib.sha256(raw).hexdigest() == ledger["sourceSHA256"], "archive digest")
    archive = json.loads(raw)["entries"]
    original = {r["code"]: r["index"] for r in ledger["items"]}
    older = read(HERE.parent / "technical-review-195.json")
    deferred_digest = hashlib.sha256(json.dumps(older["deferred"], ensure_ascii=False,
                                                sort_keys=True).encode()).hexdigest()
    check(deferred_digest == "0a7c903b68be821c54e28900c651938d3b15771fe8cb5c8f7a10ad79a665b3a6", "original 67 holds changed")
    glossary = read(HERE / "references.json")
    seen, held, candidate = set(), set(), {}
    files = sorted(HERE.glob("[0-9][0-9]-*.json"))
    check(len(files) == 8, "missing batch")

    def record(row, previous=False):
        code = row["code"]
        check(code not in seen and code in original, f"{code}: duplicate or unknown code")
        seen.add(code)
        idx = original[code]
        item = archive[idx]
        check(item["code"] == code and row["pointer"] == f"/entries/{idx}", f"{code}: original pointer")
        if previous:
            check(row["original"] == {k: item[k] for k in ("en", "ar", "sv")}, f"{code}: changed original")
        if "hold" in row:
            check(row["hold"].strip(), f"{code}: empty hold reason")
            held.add(code)
        if "proposed" not in row:
            check(previous and code in held, f"{code}: missing translation")
            return
        drafts = row["proposed"]
        check(set(drafts) == {"ar", "sv"}, f"{code}: language keys")
        check(re.search(r"[ؠ-ي]", drafts["ar"]) and re.search("[a-zåäö]", drafts["sv"])
              and not re.search(r"[ؠ-ي]", drafts["sv"]), f"{code}: language script")
        en = row.get("proposedEnglishDisplay", item["en"])
        technical_en = re.sub(r"^\d+\)\s*", "", en)
        for lang, text in drafts.items():
            check(not any(ch in text for ch in ("{", "}", "@", "\ufffd")), f"{code}: placeholder")
            missing = protected_tokens(technical_en) - protected_tokens(text)
            check(not missing, f"{code}/{lang}: missing technical tokens {missing}")
        if code not in held:
            candidate[code] = dict(id=code, en=en, source=source, **drafts)
            validate("dtc", candidate[code])

    for row in older["proposed"] + older["deferred"]:
        record(row, previous=True)
    counts = []
    for file in files:
        pack = read(file)
        check(pack["archive"] == source and pack["blob"] == ledger["blob"]
              and pack["status"] == "review-only", f"{file.name}: provenance")
        rows = pack["records"]
        counts.append(len(rows))
        lookups = Counter()
        for row in rows:
            record(row)
            refs = row["evidence"]
            check(refs and set(refs) <= glossary["sources"].keys(), f"{row['code']}: sources")
            for source_id, locator in refs.items():
                check(locator and (source_id not in {"audi", "autel"} or
                                   (type(locator) is int and locator > 0)), f"{row['code']}: locator")
                lookups[source_id] += 1
            check(set(row.get("arCorrections", [])) <= glossary["correctionReasons"].keys(),
                  f"{row['code']}: classification")
            check(bool(row.get("svReviewAr")) == file.name.startswith("01-"), "prior Swedish review")
        totals = dict(records=len(rows), svDrafts=len(rows), arDrafts=len(rows),
                      arWithDocumentedCorrections=sum(bool(r.get("arCorrections")) for r in rows),
                      displayEnglishCorrections=sum("proposedEnglishDisplay" in r for r in rows),
                      deferred=sum("hold" in r for r in rows), lookupsBySource=dict(lookups))
        check(totals == pack["summary"], f"{file.name}: inconsistent counts")

    check(seen == set(original) and len(seen) == 2042, "coverage")
    check(counts[0] == 29 and sum(counts[1:]) == 1818, "Swedish cohorts")
    check(len(candidate) == 1969 and len(held) == 73 and not (candidate.keys() & held), "eligibility")
    check(candidate["P2605"]["en"].startswith("Intake air heater B"), "heater B display")
    check("(-)" in candidate["U0017"]["sv"] and "(+)" not in candidate["U0017"]["sv"], "CAN polarity")
    check("Ogiltiga data" in candidate["U0426"]["sv"] and
          "انقطع الاتصال" in candidate["U0140"]["ar"], "invalid data versus loss of communication")
    print(f"{len(seen)} unique codes; 29 prior + 1818 new Swedish drafts; "
          f"{len(candidate)} owner-review candidates; {len(held)} held.")
    return candidate


if __name__ == "__main__":
    verify()
