import unittest

from duw.normalize import normalize, duration, status, YEAR


def hit(**kw):
    base = {"eprelRegistrationNumber": 1, "productModelCoreId": 10, "versionNumber": 1,
            "supplierOrTrademark": "ACME Co., Ltd.", "modelIdentifier": "M1", "category": "TELEVISION",
            "status": "PUBLISHED", "minAvailabilitySoftwareUpdatesYears": 8,
            "minAvailabilitySparePartsYears": 7, "minGuaranteedSupportYears": 7, "minGuaranteedGuarantee": 2}
    base.update(kw)
    return base


class Normalize(unittest.TestCase):
    def test_status_thresholds(self):
        self.assertEqual(status(None, 8), "missing")
        self.assertEqual(status(7.9, 8), "below")
        self.assertEqual(status(8, 8), "meets")

    def test_years_win_over_date(self):
        h = {"minAvailabilitySoftwareUpdatesYears": 3, "minAvailabilitySoftwareUpdatesTS": 2e9, "onMarketStartDateTS": 1e9}
        self.assertEqual(duration(h, "minAvailabilitySoftwareUpdatesYears", "minAvailabilitySoftwareUpdatesTS"),
                         {"years": 3.0, "source": "years"})

    def test_date_only_is_converted_from_market_start(self):
        start = 1_600_000_000
        h = {"minAvailabilitySoftwareUpdatesTS": start + 10 * YEAR, "onMarketStartDateTS": start}
        d = duration(h, "minAvailabilitySoftwareUpdatesYears", "minAvailabilitySoftwareUpdatesTS")
        self.assertEqual(d, {"years": 10.0, "source": "date"})

    def test_date_before_start_or_garbage_is_missing(self):
        h = {"minAvailabilitySoftwareUpdatesTS": 5, "onMarketStartDateTS": 10, "minAvailabilitySoftwareUpdatesYears": "n/a"}
        self.assertEqual(duration(h, "minAvailabilitySoftwareUpdatesYears", "minAvailabilitySoftwareUpdatesTS")["years"], None)

    def test_one_row_per_model_highest_version_and_statuses(self):
        recs = normalize([
            hit(versionNumber=1, minAvailabilitySoftwareUpdatesYears=1),
            hit(versionNumber=2, eprelRegistrationNumber=2, minAvailabilitySoftwareUpdatesYears=8,
                minAvailabilitySparePartsYears=3, minGuaranteedGuarantee=1),
            hit(productModelCoreId=11, status="DRAFT"),
            hit(productModelCoreId=12, blocked=True),
        ])
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual((r["eprel_id"], r["version"]), ("2", 2))
        self.assertEqual(r["brand_key"], "acme")
        self.assertEqual(r["kind"], "tv")
        self.assertEqual((r["software_status"], r["parts_status"]), ("meets", "below"))
        self.assertNotIn("guarantee_status", r)

    def test_unknown_category_is_other_and_no_contact_fields(self):
        r = normalize([hit(category="PROFESSIONAL_DISPLAY", contactDetails={"x": 1})])[0]
        self.assertEqual(r["kind"], "other")
        self.assertNotIn("contactDetails", r)
