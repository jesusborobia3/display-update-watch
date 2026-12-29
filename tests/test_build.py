import csv
import json
import os
import tempfile
import unittest

from duw.build import brand_page, build, distribution, file_key, kind_page
from duw.normalize import normalize


def hit(i, brand, sw, parts=7, cat="MONITOR", guarantee=2):
    return {"eprelRegistrationNumber": i, "productModelCoreId": i, "versionNumber": 1, "supplierOrTrademark": brand,
            "modelIdentifier": f"M{i}", "category": cat, "minAvailabilitySoftwareUpdatesYears": sw,
            "minAvailabilitySparePartsYears": parts, "minGuaranteedGuarantee": guarantee,
            "onMarketStartDateTS": 1700000000}


class Build(unittest.TestCase):
    def test_same_value_in_all_fields(self):
        rows = normalize([dict(hit(i, "Demo", 2, 2), minGuaranteedSupportYears=2)
                          for i in range(1, 5)])
        rows[1]["durations"]["parts"]["years"] = 3
        rows[2]["durations"]["support"]["source"] = "date"
        rows[3]["durations"]["support"] = {"years": None, "source": None}
        self.assertIn("same value in all fields: 25.0% (1/4)", brand_page(rows))


    def test_csv_matches_json_brand_rows_and_is_linked(self):
        recs = self.recs + normalize([hit(20, 'Márka, "TV"', None)])
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = os.path.join(tmp, "snapshot.json")
            with open(snapshot, "w", encoding="utf-8") as f:
                json.dump({"fetched_at": "2026-11-30T00:00:00Z", "source": "EPREL", "records": recs}, f)
            out = os.path.join(tmp, "site")
            build(snapshot, out)
            with open(os.path.join(out, "data", "brands.json"), encoding="utf-8") as f:
                data = json.load(f)
            expected = [{"kind": kind, **row} for kind, rows in data["brands"].items() for row in rows]
            with open(os.path.join(out, "data", "brands.csv"), encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                self.assertEqual(set(reader.fieldnames), set(expected[0]))
            self.assertEqual(rows, [{k: "" if v is None else str(v) for k, v in row.items()}
                                    for row in expected])
            self.assertTrue(any(row["brand"] == 'Márka, "TV"' for row in rows))
            for page in ("index.html", "tv.html", "monitor.html", "signage.html", "about.html"):
                with open(os.path.join(out, page), encoding="utf-8") as f:
                    self.assertIn('href="data/brands.csv"', f.read())

    def test_empty_snapshot_still_writes_csv_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = os.path.join(tmp, "snapshot.json")
            with open(snapshot, "w", encoding="utf-8") as f:
                json.dump({"fetched_at": "2026-11-30T00:00:00Z", "source": "EPREL", "records": []}, f)
            out = os.path.join(tmp, "site")
            build(snapshot, out)
            with open(os.path.join(out, "data", "brands.csv"), encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                self.assertIn("kind", reader.fieldnames)
                self.assertIn("brand", reader.fieldnames)
                self.assertIn("sw_median", reader.fieldnames)
                self.assertEqual(list(reader), [])

    def setUp(self):
        self.recs = normalize([dict(hit(1, "Good", 8), diagonalInch=27),
                               dict(hit(2, "Good", 10), diagonalInch=31.5), hit(3, "Bad", 2, 2, guarantee=0),
                               hit(4, "Bad", None), hit(5, "Bad", 5, cat="TELEVISION"),
                               hit(6, "<b>Evil</b>", 1), hit(7, "", 8)])

    def test_distribution_buckets(self):
        d = dict((label, count) for label, count, _ in distribution(self.recs))
        self.assertEqual(d, {"≤ 2": 2, "3–4": 0, "5–7": 1, "8": 2, "9 or more": 1, "not declared": 1})
        self.assertEqual(sum(d.values()), len(self.recs))

    def test_kind_page_filters_and_escapes(self):
        html, rows = kind_page(self.recs, "tv", "2026-11-29T00:00:00Z")
        self.assertEqual([r["brand_key"] for r in rows], ["bad"])
        self.assertIn("<b>1</b> models", html)
        html, _ = kind_page(self.recs, "all", "2026-11-29T00:00:00Z")
        self.assertNotIn("<b>Evil</b>", html)
        self.assertIn("&lt;b&gt;Evil&lt;/b&gt;", html)

    def test_kind_page_without_models(self):
        html, rows = kind_page(self.recs, "signage", "2026-11-29T00:00:00Z")
        self.assertEqual(rows, [])
        self.assertIn("No models", html)

    def test_brand_page_marks_below_and_missing(self):
        html = brand_page([r for r in self.recs if r["brand_key"] == "bad"])
        self.assertIn('<td class="below">2</td>', html)
        self.assertIn('<td class="miss">not declared</td>', html)
        self.assertIn("electronicdisplays/3", html)
        # la garantía propia (0) se enseña sin marcarla como incumplimiento
        self.assertIn("<td>0</td></tr>", html)

    def test_file_key_for_empty_brand(self):
        self.assertEqual(file_key(""), "unnamed")
        self.assertEqual(file_key("lg"), "lg")

    def test_build_writes_site(self):
        with tempfile.TemporaryDirectory() as d:
            snap = os.path.join(d, "snap.json")
            with open(snap, "w", encoding="utf-8") as f:
                json.dump({"fetched_at": "2026-11-29T00:00:00Z", "source": "EPREL", "records": self.recs}, f)
            out = os.path.join(d, "site")
            n = build(snap, out)
            self.assertEqual(n, 4)
            for name in ("index.html", "tv.html", "monitor.html", "signage.html", "search.html", "about.html",
                         "style.css", "sort.js", "search.js", "brand/unknown.html", "brand/bad.html"):
                self.assertTrue(os.path.exists(os.path.join(out, name)), name)
            with open(os.path.join(out, "search.html"), encoding="utf-8") as f:
                self.assertIn('<script src="search-v2.js"></script>', f.read())
            with open(os.path.join(out, "search-v2.js"), "rb") as current:
                with open(os.path.join(out, "search.js"), "rb") as legacy:
                    self.assertEqual(current.read(), legacy.read())
            data = json.load(open(os.path.join(out, "data", "brands.json"), encoding="utf-8"))
            self.assertEqual(data["minimums_years"], {"software": 8, "parts": 7})
            self.assertEqual(data["totals"]["all"]["models"], 7)
            models = json.load(open(os.path.join(out, "data", "models.json"), encoding="utf-8"))
            self.assertEqual(len(models["rows"]), 7)
            self.assertEqual(models["columns"][-2:], ["brand_page", "diagonal_in"])
            diagonals = {row[1]: row[-1] for row in models["rows"]}
            self.assertEqual(diagonals, {"M1": 27, "M2": 31.5, "M3": None, "M4": None,
                                         "M5": None, "M6": None, "M7": None})
            self.assertNotIn("contact", json.dumps(models))


if __name__ == "__main__":
    unittest.main()
