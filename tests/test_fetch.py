import io
import json
import unittest
from unittest import mock

from duw import fetch


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class Fetch(unittest.TestCase):
    def test_pages_until_empty_sends_referer_and_drops_contact_data(self):
        hit = {"modelIdentifier": "X", "contactDetails": {"email": "a@b.c"}, "organisation": {"x": 1}}
        pages = [{"size": 3, "hits": [hit, hit]}, {"size": 3, "hits": [hit]}, {"size": 3, "hits": []}]
        seen = []

        def opener(req, timeout):
            seen.append(req)
            return FakeResp(json.dumps(pages[len(seen) - 1]).encode())

        with mock.patch("time.sleep"):
            size, hits = fetch.fetch_all(opener=opener)
        self.assertEqual((size, len(hits)), (3, 3))
        self.assertIn("electronicdisplays", seen[0].get_header("Referer"))
        self.assertIn("_page=2", seen[1].full_url)
        self.assertEqual(hits[0]["modelIdentifier"], "X")
        self.assertNotIn("contactDetails", hits[0])
        self.assertNotIn("organisation", hits[0])
