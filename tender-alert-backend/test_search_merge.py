import unittest
from datetime import datetime, timedelta

from main import _merge_active_results


def deadline(days: int) -> str:
    return (datetime.now() + timedelta(days=days)).strftime("%d-%m-%Y %I:%M %p")


class SearchMergeTests(unittest.TestCase):
    def test_live_refreshes_duplicate_and_preserves_database_cache(self):
        stored = {"id": "db-1", "source_site": "GeM Portal", "reference_number": "GEM/2026/B/123",
                  "title": "Drone survey", "deadline": deadline(2), "key_points": {"cached": True}}
        live = {"source_site": "GeM Portal", "reference_number": "GEM/2026/B/123",
                "title": "Drone survey updated", "deadline": deadline(8), "document_id": "123"}
        rows, metrics = _merge_active_results([live], [stored], "drone", None)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["deadline"], live["deadline"])
        self.assertEqual(rows[0]["id"], "db-1")
        self.assertEqual(rows[0]["key_points"], {"cached": True})
        self.assertEqual(rows[0]["result_source"], "live_and_database")
        self.assertEqual(metrics["duplicates_removed"], 1)

    def test_expired_removed_and_furthest_deadline_first(self):
        rows, metrics = _merge_active_results([], [
            {"source_site": "GeM Portal", "reference_number": "A", "title": "Drone A", "deadline": deadline(2)},
            {"source_site": "GeM Portal", "reference_number": "B", "title": "Drone B", "deadline": deadline(8)},
            {"source_site": "GeM Portal", "reference_number": "C", "title": "Drone C", "deadline": deadline(-1)},
            {"source_site": "GeM Portal", "reference_number": "D", "title": "Drone D", "deadline": deadline(44)},
            {"source_site": "GeM Portal", "reference_number": "E", "title": "Drone E", "deadline": deadline(46)},
        ], "drone", None)
        self.assertEqual([row["reference_number"] for row in rows], ["D", "B", "A"])
        self.assertEqual(metrics["expired_removed"], 2)

    def test_short_ai_is_word_aware(self):
        rows, metrics = _merge_active_results([], [
            {"source_site": "GeM Portal", "reference_number": "A", "title": "AI surveillance", "deadline": deadline(5)},
            {"source_site": "GeM Portal", "reference_number": "B", "title": "Railway painting repair", "deadline": deadline(6)},
        ], "AI", None)
        self.assertEqual([row["reference_number"] for row in rows], ["A"])
        self.assertEqual(metrics["relevance_removed"], 1)

    def test_reference_live_merges_with_url_only_database_row(self):
        url = "https://bidplus.gem.gov.in/showbidDocument/456"
        stored = {"id": "db-456", "source_site": "GeM Portal", "source_url": url,
                  "title": "Drone camera", "deadline": deadline(2)}
        live = {"source_site": "GeM Portal", "source_url": url, "document_id": "456",
                "reference_number": "GEM/2026/B/456", "title": "Drone camera", "deadline": deadline(7)}
        rows, metrics = _merge_active_results([live], [stored], "drone", None)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "db-456")
        self.assertEqual(metrics["duplicates_removed"], 1)


if __name__ == "__main__":
    unittest.main()
