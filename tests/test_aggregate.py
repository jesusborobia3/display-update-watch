import unittest

from duw.aggregate import by_brand, totals
from duw.normalize import normalize


def hit(i, brand, sw, parts=7, cat="MONITOR"):
    return {"eprelRegistrationNumber": i, "productModelCoreId": i, "versionNumber": 1, "supplierOrTrademark": brand,
            "modelIdentifier": f"M{i}", "category": cat, "minAvailabilitySoftwareUpdatesYears": sw,
            "minAvailabilitySparePartsYears": parts, "minGuaranteedGuarantee": 2}


class Aggregate(unittest.TestCase):
    def setUp(self):
        self.recs = normalize([hit(1, "Good", 8), hit(2, "Good", 10), hit(3, "Bad", 1, 1), hit(4, "Bad", None),
                               hit(5, "Bad", 8, cat="TELEVISION")])

    def test_ranking_worst_first(self):
        rows = by_brand(self.recs)
        self.assertEqual([r["brand_key"] for r in rows], ["bad", "good"])
        bad = rows[0]
        self.assertEqual(bad["models"], 3)
        self.assertEqual(bad["sw_below_pct"], 33.3)
        self.assertEqual(bad["sw_missing_pct"], 33.3)
        self.assertEqual(bad["parts_below_pct"], 33.3)
        self.assertEqual(bad["sw_median"], 4.5)
        self.assertEqual(rows[1]["sw_median"], 9.0)

    def test_filter_by_kind_and_min_models(self):
        self.assertEqual([r["brand_key"] for r in by_brand(self.recs, kind="tv")], ["bad"])
        self.assertEqual([r["brand_key"] for r in by_brand(self.recs, min_models=3)], ["bad"])

    def test_totals_split_by_kind(self):
        t = totals(self.recs)
        self.assertEqual(t["all"]["models"], 5)
        self.assertEqual(t["monitor"]["models"], 4)
        self.assertEqual(t["tv"]["sw_below_pct"], 0.0)
        self.assertNotIn("signage", t)
