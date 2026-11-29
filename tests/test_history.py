import json
import os
import tempfile
import unittest

from duw.build import build
from duw.fetch import check_complete
from duw.history import changes, iso_week, load_history, record, summarize
from duw.normalize import normalize


def hit(i, brand, sw):
    return {"eprelRegistrationNumber": i, "productModelCoreId": i, "versionNumber": 1, "supplierOrTrademark": brand,
            "modelIdentifier": f"M{i}", "category": "TELEVISION", "minAvailabilitySoftwareUpdatesYears": sw,
            "minAvailabilitySparePartsYears": 7}


def recs(bad_sw):
    return normalize([hit(i, "Big", 8) for i in range(25)] + [hit(100 + i, "Cheap", bad_sw if i < 10 else 8)
                                                            for i in range(20)] + [hit(200, "Tiny", 1)])


class History(unittest.TestCase):
    def test_iso_week(self):
        self.assertEqual(iso_week("2026-11-29T18:00:00Z"), "2026-W48")
        self.assertEqual(iso_week("2026-11-30T05:41:00Z"), "2026-W49")

    def test_summary_keeps_only_ranked_brands(self):
        s = summarize(recs(2), "2026-11-29T00:00:00Z")
        self.assertEqual(set(s["brands"]), {"big", "cheap"})
        self.assertEqual(s["brands"]["cheap"]["sw_below_pct"], 50.0)
        self.assertEqual(s["totals"]["tv"]["models"], 46)

    def test_changes_between_weeks(self):
        h = [summarize(recs(2), "2026-11-29T00:00:00Z"), summarize(recs(8), "2026-12-07T00:00:00Z")]
        self.assertEqual(changes(h), [("cheap", 50.0, 0.0)])
        self.assertEqual(changes(h[:1]), [])

    def test_record_load_and_site_section(self):
        with tempfile.TemporaryDirectory() as d:
            hist = os.path.join(d, "history")
            for ts, sw in (("2026-11-29T00:00:00Z", 2), ("2026-12-07T00:00:00Z", 8)):
                snap = os.path.join(d, "snap.json")
                with open(snap, "w", encoding="utf-8") as f:
                    json.dump({"fetched_at": ts, "source": "EPREL", "records": recs(sw)}, f)
                record(snap, hist)
            open(os.path.join(hist, "notes.txt"), "w").close()
            self.assertEqual([h["week"] for h in load_history(hist)], ["2026-W48", "2026-W50"])
            out = os.path.join(d, "site")
            build(snap, out, hist)
            html = open(os.path.join(out, "index.html"), encoding="utf-8").read()
            self.assertIn("Week by week", html)
            self.assertIn("50.0% → 0.0%", html)
            data = json.load(open(os.path.join(out, "data", "brands.json"), encoding="utf-8"))
            self.assertEqual(len(data["history"]), 2)


class Fetch(unittest.TestCase):
    def test_refuses_cut_off_download(self):
        with self.assertRaises(RuntimeError):
            check_complete(1000, 38000)
        with self.assertRaises(RuntimeError):
            check_complete(0, None)
        check_complete(37000, 38000)
        check_complete(500, None)


if __name__ == "__main__":
    unittest.main()
