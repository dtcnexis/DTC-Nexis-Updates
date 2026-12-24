import json
import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path

from website_library import ARCHIVE, ROOT, build, encode, sha


class WebsiteLibraryTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        archive = self.root / ARCHIVE
        archive.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / ARCHIVE, archive)
        self.registry = self.root / "website-library/sections.json"
        self.folder = self.root / "website-library/sections/dtc"
        self.folder.mkdir(parents=True)
        self.registry.write_text('["dtc"]', encoding="utf8")
        contents = archive.read_bytes().replace(b"\r\n", b"\n")
        blob = hashlib.sha1(b"blob " + str(len(contents)).encode() + b"\0" + contents).hexdigest()
        rows = json.loads(contents)["entries"]
        trilingual = json.loads((ROOT / "data/master/dtc_text_catalog.json").read_text(encoding="utf8"))
        keep = {r["code"] for r in trilingual["entries"]}
        selector = {"source": ARCHIVE, "blob": blob, "exclude": [r["code"] for r in rows if r["code"] not in keep]}
        (self.folder / "existing.json").write_text(encode(selector), encoding="utf8")
        self.old = self.build()

    def build(self, previous=None):
        return build(self.root, "0" * 40, previous)

    def test_new_file_same_record_and_real_translation(self):
        catalog_path = "data/master/dtc_text_catalog.json"
        catalog = json.loads((ROOT / catalog_path).read_text(encoding="utf8"))
        row = next(r for r in catalog["entries"] if r["code"] in self.old["sections"]["dtc"])
        key = row["code"]
        selector = self.folder / "existing.json"
        config = json.loads(selector.read_text())
        config["exclude"].append(key)
        selector.write_text(encode(config), encoding="utf8")
        moved = self.old["sections"]["dtc"][key].copy()
        batch = self.folder / "moved.json"
        batch.write_text(encode([moved]), encoding="utf8")
        next_release = self.build(self.old)
        self.assertEqual(next_release["sections"], self.old["sections"])
        moved["sv"] = row["translation_sv"]
        batch.write_text(encode([moved]), encoding="utf8")
        updated = self.build(next_release)
        self.assertEqual(updated["changedFiles"], ["website-library/sections/dtc/moved.json"])
        self.assertEqual(updated["sections"]["dtc"][key]["sv"], row["translation_sv"])
        self.assertEqual(len(updated["sections"]["dtc"]), len(self.old["sections"]["dtc"]))
        del moved["sv"]
        batch.write_text(encode([moved]), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "removed"):
            self.build(updated)

    def test_duplicate_malformed_and_loss(self):
        batch = self.folder / "duplicate.json"
        batch.write_text(encode([next(iter(self.old["sections"]["dtc"].values()))]), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.build()
        batch.write_text("{", encoding="utf8")
        with self.assertRaises(ValueError):
            self.build()
        batch.unlink()
        (self.folder / "existing.json").unlink()
        with self.assertRaisesRegex(ValueError, "removed"):
            self.build(self.old)

    def test_new_section_and_empty_english(self):
        name = "diagnostic-references"
        registry = json.loads(self.registry.read_text())
        self.registry.write_text(encode([*registry, name]), encoding="utf8")
        folder = self.folder.parent / name
        folder.mkdir()
        file = folder / "existing.json"
        record = next(iter(self.old["sections"]["dtc"].values())).copy()
        file.write_text(encode([record]), encoding="utf8")
        self.assertEqual(self.build(self.old)["sections"][name][record["id"]], record)
        record["en"] = ""
        file.write_text(encode([record]), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "invalid en"):
            self.build()


class SharedTechnicalRouteTest(unittest.TestCase):
    def test_exact_empty_registry_activation_and_reject_mutations(self):
        import copy
        from website_channel import registry_only
        current = json.loads((ROOT / "website-library/sections.json").read_text())
        extra = ["dtc-oem", "component-directory", "symptom-diagnostics"]
        # Preserve this historical 43-route fixture when the exact V9 routes become live.
        # Do not silently ignore unrecognized future routes.
        from github_owner_preview import V9_INITIAL_SECTIONS
        old_names = [name for name in current if name not in {*extra, *V9_INITIAL_SECTIONS}]
        self.assertEqual(len(old_names), 43)
        path = "website-library/sections.json"
        old = {"sections": {name: {} for name in old_names},
               "files": {path: "5626b6c70feecea72172b50958a79c828fef8993e047c698b4d704b688c93977"}, "changedFiles": []}
        old["sections"]["dtc"]["P0001"] = {"id": "P0001", "en": "test"}
        new = copy.deepcopy(old)
        new["sections"].update({name: {} for name in extra})
        new["files"][path] = "2f4281944573477b2039672828e11f6c6c0f2be2feb2efd23edc70c955fc9979"
        new["changedFiles"] = [path]
        self.assertTrue(registry_only(new, old))
        for mode in ("nonempty", "extra", "existing-record", "bad-hash", "other-file", "missing-route"):
            changed = copy.deepcopy(new)
            if mode == "nonempty": changed["sections"]["dtc-oem"]["x"] = {}
            elif mode == "extra": changed["sections"]["unrelated"] = {}
            elif mode == "existing-record": changed["sections"]["dtc"].clear()
            elif mode == "bad-hash": changed["files"][path] = "invalid"
            elif mode == "other-file": changed["files"]["unrelated"] = "invalid"
            elif mode == "missing-route": changed["sections"].pop("symptom-diagnostics")
            self.assertFalse(registry_only(changed, old), mode)

    def test_shared_contract_accepts_empty_routes_rejects_generic_override(self):
        import subprocess
        base = ["dtc", "makes", "models", "years", "engines", "fuel-types", "transmissions", "sensors-multimeter", "fuses-relays", "can-bus", "obd2", "trailer-7-pin", "trailer-13-pin", "dtc-oem", "component-directory", "symptom-diagnostics"]
        sections = {name: {} for name in base}
        def verify():
            return subprocess.run(["node", str(ROOT / "ci/website_cards.mjs")], input=encode(sections), text=True, capture_output=True, timeout=30)
        self.assertEqual(verify().returncode, 0)
        record = {"id":"test","en":"Synthetic","ar":"تجريبي","sv":"Test","source":"https://example.com/ref",
                  "values":{"schemaVersion":1,"code":"P1128","make":"Hyundai","model":"Elantra","modelYear":2001,
                            "market":None,"engineCode":None,"engineVariant":"2.0 DOHC","engineDisplacementL":2,"ecu":"ECM"}}
        sections["dtc-oem"]["test"] = record
        self.assertEqual(verify().returncode, 0)
        record["values"]["code"]="P2161"
        self.assertNotEqual(verify().returncode, 0)

    def test_shared_gearbox_contract_accepts_exact_link_rejects_invalid_records(self):
        import copy, subprocess
        base = ["dtc", "makes", "models", "years", "engines", "fuel-types", "transmissions", "sensors-multimeter", "fuses-relays", "can-bus", "obd2", "trailer-7-pin", "trailer-13-pin"]
        sections = {name: {} for name in base}
        sections.update(json.loads('{"engines":{"vs.e.f4933274c3242935304b3aa7":{"ar":"T4 · B4164T · 132 kW · السويد/أوروبا","en":"T4 · B4164T · 132 kW · Sweden/Europe","id":"vs.e.f4933274c3242935304b3aa7","source":"https://www.volvocars.com/uk/support/car/v60/2014/article/051b13e2c4f62dc7c0a801e8002ae137/","sv":"T4 · B4164T · 132 kW · Sverige/Europa","values":{"cc":1596,"engineCode":"B4164T","evidence":["https://www.volvocars.com/se/support/car/v60/2014/article/4ce54cf8c4ef63adc0a801e80065d43b/","https://www.volvocars.com/se/media/press-releases/CC064602367BA11E/"],"fuelType":"petrol","make":"Volvo","marketScope":"SE/EU manufacturer documentation; availability varies","model":"V60","name":"T4 · B4164T · 132 kW · Sweden/Europe","powerKW":132,"yearBasis":"manufacturer model year","yearEnd":2014,"yearStart":2014}}},"transmissions":{"gbx.fit.030f2817e8c64432c6b623c6":{"id":"gbx.fit.030f2817e8c64432c6b623c6","en":"MMT6","ar":"MMT6","sv":"MMT6","source":"https://www.volvocars.com/se/support/car/v60/2014/article/1d55b37be21cadc8c0a801e8011420c5/0ecb0bfb0206d564c0a801e800861366/07457517c4f3e9b3c0a801e8007a8784/","values":{"recordType":"gearbox-fitment","schemaVersion":1,"gearboxId":"gbx.catalog.volvo.mmt6","engineId":"vs.e.f4933274c3242935304b3aa7","make":"Volvo","model":"V60","modelYear":2014,"yearBasis":"manufacturer model year","engineName":"T4 · B4164T · 132 kW · Sweden/Europe","gearboxCode":"MMT6","transmissionType":"manual","sourceTransmissionType":"manual","sourceMarketScope":"Sweden-language manufacturer support/European handbook; certain markets and options may vary. Source offering, not actual selected vehicle market.","conditions":[],"alternativeConditions":[],"sourceOfferings":["T4"],"supportingSources":["https://www.volvocars.com/se/support/car/v60/2014/article/1d55b37be21cadc8c0a801e8011420c5/0ecb0bfb0206d564c0a801e800861366/07457517c4f3e9b3c0a801e8007a8784/"],"sourceLocator":"Volvo Support SE · Dragvikt och kultryck · V60 2014","fitmentStatus":"manufacturer-listed candidate, verify gearbox label; not installed vehicle proof","engineCode":"B4164T","powerKW":132}},"gbx.fit.309f86eaab4ae0c24b7db072":{"id":"gbx.fit.309f86eaab4ae0c24b7db072","en":"MPS6","ar":"MPS6","sv":"MPS6","source":"https://www.volvocars.com/se/support/car/v60/2014/article/1d55b37be21cadc8c0a801e8011420c5/0ecb0bfb0206d564c0a801e800861366/07457517c4f3e9b3c0a801e8007a8784/","values":{"recordType":"gearbox-fitment","schemaVersion":1,"gearboxId":"gbx.catalog.volvo.mps6","engineId":"vs.e.f4933274c3242935304b3aa7","make":"Volvo","model":"V60","modelYear":2014,"yearBasis":"manufacturer model year","engineName":"T4 · B4164T · 132 kW · Sweden/Europe","gearboxCode":"MPS6","transmissionType":"dual-clutch","sourceTransmissionType":"automatic","sourceMarketScope":"Sweden-language manufacturer support/European handbook; certain markets and options may vary. Source offering, not actual selected vehicle market.","conditions":["OEM manual calls automatic; technical classification dual-clutch"],"alternativeConditions":[],"sourceOfferings":["T4"],"supportingSources":["https://www.volvocars.com/se/support/car/v60/2014/article/1d55b37be21cadc8c0a801e8011420c5/0ecb0bfb0206d564c0a801e800861366/07457517c4f3e9b3c0a801e8007a8784/"],"sourceLocator":"Volvo Support SE · Dragvikt och kultryck · V60 2014","fitmentStatus":"manufacturer-listed candidate, verify gearbox label; not installed vehicle proof","engineCode":"B4164T","powerKW":132}},"gbx.catalog.volvo.mmt6":{"id":"gbx.catalog.volvo.mmt6","en":"MMT6","ar":"MMT6","sv":"MMT6","source":"https://www.volvocars.com/se/support/car/v60/2015/article/95303e52f78eaaf3c0a801e8004ed71e/","values":{"recordType":"gearbox-master","schemaVersion":1,"codeAuthority":"Volvo","gearboxCode":"MMT6","transmissionType":"manual","codeResolution":"oem-designation","code":"MMT6","supplierConfirmed":false,"speeds":6}},"gbx.catalog.volvo.mps6":{"id":"gbx.catalog.volvo.mps6","en":"MPS6 · Powershift","ar":"MPS6 · Powershift","sv":"MPS6 · Powershift","source":"https://www.volvocars.com/se/support/car/v60/2015/article/95303e52f78eaaf3c0a801e8004ed71e/","values":{"recordType":"gearbox-master","schemaVersion":1,"codeAuthority":"Volvo","gearboxCode":"MPS6","transmissionType":"dual-clutch","codeResolution":"oem-designation","code":"MPS6","family":"Powershift","classificationSource":"https://www.volvocars.com/se/support/car/v60/2015/article/8702779769165d29c0a801e80169ca47/","supplierConfirmed":false}}}}'))
        def verify(candidate):
            return subprocess.run(["node", str(ROOT / "ci/website_cards.mjs")], input=encode(candidate), text=True, capture_output=True, timeout=30)
        self.assertEqual(verify(sections).returncode, 0)
        fit = next(x for x in sections["transmissions"].values() if x["values"]["recordType"] == "gearbox-fitment")
        for mode in ("orphan", "wrong-year", "wrong-code", "bad-source", "unknown-tag", "duplicate-master"):
            changed = copy.deepcopy(sections)
            row = changed["transmissions"][fit["id"]]
            if mode == "orphan": del changed["transmissions"][fit["values"]["gearboxId"]]
            elif mode == "wrong-year": row["values"]["modelYear"] = 1900
            elif mode == "wrong-code": row["values"]["gearboxCode"] = "WRONG"
            elif mode == "bad-source": row["source"] = "javascript:avoid"
            elif mode == "unknown-tag": row["values"]["recordType"] = "unknown-type"
            elif mode == "duplicate-master":
                master = copy.deepcopy(changed["transmissions"][fit["values"]["gearboxId"]])
                master["id"] = "duplicate-master"
                changed["transmissions"][master["id"]] = master
            self.assertNotEqual(verify(changed).returncode, 0, mode)
