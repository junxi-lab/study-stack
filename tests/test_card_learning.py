from contextlib import nullcontext
from datetime import date
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import card_learning as learning
import lesson_plan as planner


class LearningTests(unittest.TestCase):
    def setUp(self):
        self.day = date(2026, 12, 26)
        self.options = dict(enabled=True, server="fixture", subjects={"math": "数学"})
        self.config = dict(flashcards=dict(learning=self.options), subjects=[
            dict(slug="math", name="中考数学"), dict(slug="eng", name="English")])
        self.common = dict(scope=dict(mode="scoped", subjects=[dict(subjectId="s", name="数学")]),
                           freshness=dict(accountTimezone="Asia/Shanghai", serverLastWriteAt="t"))
        self.summary = dict(self.common, reviewCount=4, cardLearningAvailable=True,
                            cardCounts=dict(total=2, queuedNew=0, asOfDate=self.day.isoformat()))
        self.cards = [dict(cardId=k, groupId="g", subjectId="s", inReview=k == "a",
                           fsrsLapses=0, forgotCount=2, dueDay="2026-12-25", nextReviewDate=1798128000000,
                           introducedAt=None, lastReviewedAt=None) for k in ("a", "b")]
        self.rows = [dict(kind="review", recordId=str(i), cardId=k, groupId="g", subjectId="s",
                          date=f"2026-12-{d}", recordedAt=f"2026-12-{d}T01:00:00Z", rating=r)
                     for i, (k, d, r) in enumerate([("a", 26, 3), ("a", 25, 1), ("a", 24, 1), ("b", 24, 1)])]
        self.calls = []

    def invoke(self, tool, **kwargs):
        self.calls.append(tool)
        if tool == "get_learning_summary":
            self.assertEqual(kwargs, dict(fromDate="2026-12-20", toDate="2026-12-26"))
            return self.summary
        if tool == "get_card_learning":
            return dict(self.common, cards=self.cards, asOfDate=self.day.isoformat())
        self.assertEqual(tool, "get_learning_records")
        self.assertFalse(kwargs["includeOpenQuestions"])
        if "cursor" in kwargs:
            return dict(self.common, records=self.rows[2:])
        return dict(self.common, records=self.rows[:2], nextCursor="next")

    def read(self):
        return learning.analyze(self.invoke, self.config, self.day)

    def test_today_week_and_repeated_misses(self):
        report = self.read()
        self.assertEqual(report["missingSubjects"], ["eng"])
        item = report["subjects"]["math"]
        self.assertEqual((item["reviews"], item["todayReviews"], item["forgot"], item["todayForgot"]), (4, 1, 3, 0))
        self.assertEqual(item["due"], 1)
        self.assertEqual(item["overdue"], 1)
        self.assertEqual(item["repeatCards"][0]["fsrsLapses"], 0)
        self.assertEqual(item["repeatCards"][0]["days"], 2)
        receipt = learning.finish(report)
        self.assertNotIn("cardId", json.dumps(receipt))
        self.assertEqual(receipt["subjects"]["math"]["repeatCards"], 1)

    def test_new_cycle_and_same_day_do_not_trigger_repeated_miss(self):
        self.cards[0]["introducedAt"] = 1798128000000 + 12 * 3600000
        self.assertEqual(self.read()["subjects"]["math"]["repeatCards"], [])
        self.cards[0]["introducedAt"] = None
        self.rows[2]["date"] = self.rows[1]["date"]
        self.assertEqual(self.read()["subjects"]["math"]["repeatCards"], [])

    def test_old_server_and_historical_day_never_invent_due_cards(self):
        del self.summary["cardLearningAvailable"]
        for row in self.rows:
            del row["cardId"]
        report = self.read()
        self.assertNotIn("get_card_learning", self.calls)
        self.assertIsNone(report["subjects"]["math"]["due"])
        self.assertEqual(report["subjects"]["math"]["unlinked"], 4)
        self.assertEqual(planner.card_tasks(report, self.day, self.options), [])
        self.summary.update(cardLearningAvailable=True, cardCounts=dict(asOfDate="2026-12-27"))
        self.assertIsNone(self.read()["scopeCardCounts"])
        self.assertNotIn("get_card_learning", self.calls)

    def test_partial_reads_and_scope_changes_do_not_schedule(self):
        with patch.object(learning, "connect", return_value=nullcontext(self.invoke)):
            self.summary["reviewCount"] = 5
            self.assertEqual(learning.load(self.config, self.day)["status"], "unavailable")
            self.summary["reviewCount"] = 4
            self.summary["scope"] = dict(self.common["scope"], mode="all")
            self.assertEqual(learning.load(self.config, self.day)["status"], "unavailable")

    def test_incomplete_card_snapshot_and_duplicate_events(self):
        self.summary["cardCounts"]["total"] = 3
        with self.assertRaisesRegex(ValueError, "Incomplete card snapshot"):
            self.read()
        self.summary["cardCounts"]["total"] = 2
        self.rows[2]["recordId"] = self.rows[0]["recordId"]
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.read()

    def test_explicit_subject_does_not_include_scope_totals(self):
        report = learning.analyze(self.invoke, self.config, self.day, "math")
        self.assertIsNone(report["scopeCardCounts"])
        self.assertEqual(list(report["subjects"]), ["math"])
        with self.assertRaisesRegex(ValueError, "not mapped"):
            learning.analyze(self.invoke, self.config, self.day, "eng")

    def test_no_connection_without_opt_in(self):
        with patch.object(learning, "connect") as connect:
            self.assertIsNone(learning.load({}, self.day))
            connect.assert_not_called()

    def test_schedule_honors_shared_budget_rest_and_sync(self):
        report = self.read()
        tasks = planner.card_tasks(report, self.day, self.options)
        self.assertEqual([t.subject for t in tasks], ["math"])
        self.assertEqual(planner.schedule(tasks, self.day, {}, 5)["today"][0]["minutes"], 5)
        self.assertFalse(planner.schedule(tasks, self.day, {}, 4)["today"])
        self.assertFalse(planner.schedule(tasks, self.day, dict(rest_weekdays=[5]), 5)["today"])
        report["warnings"] = ["partial_sync_possible"]
        self.assertEqual(planner.card_tasks(report, self.day, self.options), [])

    def load_with(self, invoke):
        with patch.object(learning, "connect", return_value=nullcontext(invoke)):
            return learning.load(self.config, self.day)

    def assert_unavailable(self, invoke):
        report = self.load_with(invoke)
        self.assertEqual(report["status"], "unavailable")
        self.assertNotIn("subjects", report)
        self.assertNotIn("private", json.dumps(learning.finish(report)))
        self.assertEqual(planner.card_tasks(report, self.day, self.options), [])

    def test_transport_failures_discard_partial_results(self):
        for error in (TimeoutError("private"), ConnectionError("private"),
                      PermissionError("401 private"), ValueError("Unauthorized private")):
            def interrupted(tool, **args):
                if "cursor" in args:
                    raise error
                return self.invoke(tool, **args)

            with self.subTest(error=error):
                self.assert_unavailable(interrupted)

    def test_empty_and_malformed_pages(self):
        for change in [dict(nextCursor=c) for c in ("", " ", False, 0, {}, [], "next")] + [
            dict(records=[]), dict(records={}), dict(records=None), dict(records=["bad"]),
            dict(freshness=dict(self.common["freshness"], serverLastWriteAt="changed")),
        ]:
            def broken(tool, **args):
                page = self.invoke(tool, **args)
                if "cursor" in args:
                    page.update(change)
                return page

            with self.subTest(change=change):
                self.assert_unavailable(broken)
        self.summary["reviewCount"] = 0
        self.summary["cardCounts"]["total"] = 0
        self.rows.clear()
        self.cards.clear()
        report = self.read()
        self.assertEqual(report["mappedReviews"], 0)
        self.assertEqual(planner.card_tasks(report, self.day, self.options), [])

    def test_cross_subject_continuation_rejected_even_when_filtered(self):
        self.rows[-1]["subjectId"] = "other"
        self.assert_unavailable(self.invoke)
        self.common["scope"]["subjects"].append(dict(subjectId="other", name="English"))
        with self.assertRaisesRegex(ValueError, "scope disagree"):
            learning.analyze(self.invoke, self.config, self.day, "math")
        self.cards[0]["subjectId"] = "outside"
        self.assert_unavailable(self.invoke)

    def test_eight_subjects_share_one_budget(self):
        self.config["subjects"].pop()  # Remove the unmapped English fixture.
        for i in range(1, 8):
            slug = f"subject{i}"
            self.config["subjects"].append(dict(slug=slug, name=slug))
            self.common["scope"]["subjects"].append(dict(subjectId=slug, name=slug))
            self.cards.append(dict(self.cards[0], subjectId=slug, cardId=slug))
        self.summary["cardCounts"]["total"] = len(self.cards)
        tasks = planner.card_tasks(self.read(), self.day, self.options)
        self.assertEqual(len({t.subject for t in tasks}), 8)
        plan = planner.schedule(tasks, self.day, {}, 15)
        self.assertEqual((len(plan["today"]), len(plan["pending"])), (3, 5))
        self.assertEqual(self.calls, ["get_learning_summary", "get_card_learning",
                                     "get_learning_records", "get_learning_records"])

    def test_offline_and_unavailable_preserve_local_plan(self):
        from contextlib import redirect_stdout
        import io

        local = planner.Task("math", "lesson", "review", self.day, 10, "log.md")
        with patch.object(planner.build_board, "parse_vault_data", return_value=dict(config=self.config)), \
                patch.object(planner, "collect_tasks", return_value=[local]), \
                patch.object(learning, "connect", side_effect=ConnectionError("private")) as connect:
            for flags in (["--offline"], []):
                output = io.StringIO()
                with patch.object(sys, "argv", ["plan", "--as-of", self.day.isoformat(), *flags]), \
                        redirect_stdout(output):
                    planner.main()
                plan = json.loads(output.getvalue())
                self.assertEqual([t["block"] for t in plan["today"]], ["lesson"])
                if flags:
                    connect.assert_not_called()
                    self.assertNotIn("card_learning", plan)
                else:
                    connect.assert_called_once_with("fixture")
                    self.assertEqual(plan["card_learning"]["status"], "unavailable")
