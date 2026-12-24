import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from lesson_policy import next_action


class LessonPolicyTests(unittest.TestCase):
    def test_prior_coverage_or_prepared_packet_is_not_evidence(self):
        for event in ("untested", "probe-sent"):
            self.assertEqual(next_action(event, "concept"), "probe")
        self.assertEqual(next_action("route-pass", "concept"), "mixed-transfer")

    def test_newcomer_and_post_teaching_miss_get_different_followups(self):
        self.assertEqual(next_action("probe-miss", "concept"), "teach")
        self.assertEqual(next_action("assisted", "concept"), "fresh-attempt")
        self.assertEqual(next_action("independent-miss", "concept"), "diagnose")

    def test_closed_book_stage_cannot_be_skipped_after_guided_completion(self):
        self.assertEqual(next_action("modeled", "concept"), "fade")
        self.assertEqual(next_action("faded", "concept"), "fresh-attempt")
        self.assertEqual(next_action("applied", "concept"), "closed-recall")
        self.assertEqual(next_action("recall-pass", "concept"), "recall-then-mix")
        self.assertEqual(next_action("transfer-pass", "concept"), "spaced-check")

    def test_vocabulary_uses_covered_recall(self):
        self.assertEqual(next_action("probe-miss", "vocab"), "small-set")
        self.assertEqual(next_action("recall-pass", "vocab"), "bidirectional-recall")
        with self.assertRaises(ValueError):
            next_action("unknown", "concept")
        with self.assertRaises(ValueError):
            next_action("recall-pass", "typo")
