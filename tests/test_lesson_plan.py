import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "tools" / "lesson_plan.py"


def lesson(block, day="2026-12-24", event="untested", **fields):
    record = {"block": block, "event": event, "minutes": 10, **fields}
    return f"- {day}: @lesson {json.dumps(record)}\n"


class LessonPlanTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "math" / "log.md"
        self.other = self.root / "physics" / "log.md"
        for log in (self.log, self.other):
            log.parent.mkdir()
            log.touch()
        self.configure([4])

    def configure(self, rest):
        config = {
            "mode": "self",
            "subjects": [{"name": "数学", "slug": "math"}, {"name": "物理", "slug": "physics"}],
            "rhythm": {"daily_budget_minutes": 20, "rest_weekdays": rest},
        }
        (self.root / "study.config.json").write_text(json.dumps(config), encoding="utf-8")

    def run_cli(self, *args, day="2026-12-24"):
        return subprocess.run(
            [sys.executable, str(CLI), "--root", str(self.root), "--as-of", day, *args],
            capture_output=True, text=True, timeout=5,
        )

    def plan(self, *args, **kwargs):
        run = self.run_cli(*args, **kwargs)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn("private answer", run.stdout)
        return json.loads(run.stdout)

    def test_as_of_newest_per_subject_and_block_without_exposing_answers(self):
        text = (
            "- 2026-12-24: Ordinary entry.\n"
            + lesson("a", "2026-12-25")
            + lesson("a", event="recall-pass", due="2026-12-24", evidence="private answer")
            + lesson("a")
            + lesson("a", "2026-12-21")
            + "```md\n" + lesson("sample") + "```\n"
        )
        self.log.write_text(text, encoding="utf-8")
        self.other.write_text(lesson("a"), encoding="utf-8")
        plan = self.plan()
        self.assertEqual([i["subject"] for i in plan["today"]], ["physics"])
        item, = plan["pending"]
        self.assertEqual(item["event"], "recall-pass")
        self.assertEqual(item["due"], "2026-12-25")
        self.assertEqual(item["next_date"], "2026-12-26")
        self.assertEqual(item["source"], "math/log.md:3")
        self.assertEqual(self.plan("--subject", "math")["today"], [])
        self.assertEqual(self.log.read_text(encoding="utf-8"), text)

    def test_focus_merges_once_without_pulling_lesson_forward(self):
        (self.root / "weakness-ledger.md").write_text(
            "## 当前主攻池\n\n"
            "| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 数学 | [#7 图形](#w07) | 1/5 | 换题 | 2026-12-24 |\n"
            "| 2 | 物理 | [#8 电路](#w08) | 2/5 | 画图 | 2026-12-24 |\n",
            encoding="utf-8",
        )
        self.log.write_text(lesson("a", wid=7, due="2026-12-26", minutes=6), encoding="utf-8")
        plan = self.plan()
        self.assertEqual([i["wid"] for i in plan["today"]], [8])
        item, = plan["pending"]
        self.assertEqual((item["wid"], item["block"], item["minutes"]), (7, "a", 6))
        self.assertTrue(item["focus"])
        self.assertEqual(self.plan("--subject", "math")["today"], [])
        self.assertEqual([i["wid"] for i in self.plan("--minutes", "6", day="2026-12-26")["today"]], [7])

    def test_retired_lesson_does_not_hide_an_active_weakness(self):
        (self.root / "weakness-ledger.md").write_text(
            "## 当前主攻池\n\n"
            "| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |\n"
            "|---|---|---|---|---|---|\n"
            "| 1 | 数学 | [#7 图形](#w07) | 1/5 | 换题 | 2026-12-24 |\n",
            encoding="utf-8",
        )
        self.log.write_text(lesson("old", event="done", evidence="retired", wid=7), encoding="utf-8")
        self.assertEqual([item["wid"] for item in self.plan()["today"]], [7])

    def test_finished_block_stays_closed_and_vocab_uses_its_own_action(self):
        self.log.write_text(
            lesson("a", event="done", evidence="verified")
            + lesson("a", "2026-12-23")
            + lesson("b", kind="vocab", event="probe-miss", evidence="private answer"),
            encoding="utf-8",
        )
        plan = self.plan()
        item, = plan["today"]
        self.assertEqual((item["block"], item["action"]), ("b", "small-set"))
        self.assertEqual(plan["pending"], [])

    def test_same_weakness_in_two_blocks_only_consumes_time_once_today(self):
        self.log.write_text(lesson("a", wid=7) + lesson("b", wid=7), encoding="utf-8")
        plan = self.plan()
        self.assertEqual([i["wid"] for i in plan["today"]], [7])
        deferred, = plan["pending"]
        self.assertEqual(deferred["next_date"], "2026-12-26")
        self.assertNotEqual(deferred["block"], plan["today"][0]["block"])

    def test_budget_caps_work_and_never_multiplies_overdue_tasks(self):
        self.log.write_text(
            lesson("old", "2026-12-01", minutes=14)
            + lesson("another", minutes=10)
            + lesson("short", minutes=6), encoding="utf-8",
        )
        plan = self.plan("--minutes", "100")
        self.assertEqual([i["block"] for i in plan["today"]], ["old", "short"])
        self.assertEqual([i["block"] for i in plan["pending"]], ["another"])
        plan = self.plan("--minutes", "9")
        self.assertEqual([i["block"] for i in plan["today"]], ["short"])
        self.assertEqual(len(plan["pending"]), 2)

    def test_rest_and_exclusive_deadline_even_when_every_day_is_rest(self):
        self.log.write_text(
            lesson("expired", deadline="2026-12-25")
            + lesson("too-late", deadline="2026-12-26")
            + lesson("ok", deadline="2026-12-27"), encoding="utf-8",
        )
        plan = self.plan(day="2026-12-25")
        self.assertEqual(plan["today"], [])
        self.assertEqual([i["next_date"] for i in plan["pending"]], ["2026-12-26"])
        self.assertEqual({i["block"] for i in plan["blocked"]}, {"expired", "too-late"})
        self.configure(list(range(7)))
        self.assertEqual(len(self.plan()["blocked"]), 3)

    def test_budget_deferral_cannot_cross_deadline(self):
        self.log.write_text(lesson("urgent", deadline="2026-12-26"), encoding="utf-8")
        self.assertEqual([i["block"] for i in self.plan("--minutes", "5")["blocked"]], ["urgent"])

    def test_malformed_records_fail_with_location_and_no_evidence(self):
        for record in (
            "- 2026-12-24: @lesson {private answer}", lesson("a", event="recall-pass"),
            lesson("", minutes=5), lesson("a", event="unknown"), lesson("a", minutes=True),
            lesson("a", minutes=0), lesson("a", due="2026-02-30"), lesson("a", wid=-1),
            lesson("a", event="recall-pass", evidence="  "), lesson("a", kind=[]),
        ):
            with self.subTest(record=record):
                self.log.write_text(record, encoding="utf-8")
                run = self.run_cli()
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("math/log.md:1", run.stderr)
                self.assertNotIn("private answer", run.stderr)
                self.assertNotIn("Traceback", run.stderr)

    def test_future_capacity_is_shared_before_deadline(self):
        self.log.write_text("".join(lesson(block, minutes=20, deadline="2026-12-27")
                                    for block in ("a", "b", "c")), encoding="utf-8")
        plan = self.plan()
        self.assertEqual([t["next_date"] for t in plan["pending"]], ["2026-12-26"])
        self.assertEqual([t["reason"] for t in plan["blocked"]], ["deadline"])

    def test_invalid_arguments_do_not_fall_back_to_all_subjects_or_full_budget(self):
        for flags in (("--subject", "missing"), ("--minutes", "-1")):
            self.assertNotEqual(self.run_cli(*flags).returncode, 0)
