from datetime import date, timedelta
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build_board
from lesson_plan import make_plan, schedule, verify_coverage
from lesson_records import Task
from record_lesson import register
from plan_view import verify_board


DAY = date(2024, 4, 1)
DUE = DAY + timedelta(days=1)


class ReviewHandoffTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "math" / "log.md"
        self.log.parent.mkdir()
        self.config = dict(mode="self", subjects=[dict(slug="math", name="Math")],
                           planning=dict(start=str(DAY), require_handoff_from=str(DAY)))
        (self.root / "study.config.json").write_text(json.dumps(self.config))
        self.original = '# Observations\n- 2024-04-01: <a id="try"></a>private observation\n'
        self.log.write_text(self.original)
        self.row = dict(id="circles", block="graph <x>", event="review", action="full-check",
                        due=str(DUE), evidence="#try", minutes=8)

    def plan(self, day=DAY):
        return make_plan(self.root, day, offline=True)

    def write(self, *rows, day=DAY):
        return register(self.root, "math", day, list(rows), apply=True)

    def test_preview_register_retry_and_no_false_activity(self):
        self.assertEqual(register(self.root, "math", DAY, [self.row])["would_add"], 1)
        self.assertEqual(self.log.read_text(), self.original)
        self.assertEqual(self.write(self.row, self.row)["added"], 1)
        before = self.log.read_bytes()
        self.assertEqual(self.write(dict(reversed(list(self.row.items()))))["added"], 0)
        self.assertEqual(self.log.read_bytes(), before)
        self.assertTrue(self.log.read_text().endswith(self.original.split("\n", 1)[1]))
        data = build_board.parse_vault_data(self.root, DAY)
        self.assertEqual(len(data["events"]), 1)
        bundle = build_board.board_bundle(self.root, data, offline=True)
        self.assertIn("graph &lt;x&gt;", bundle["agenda"])
        self.assertNotIn("private observation", json.dumps(bundle["plan"], default=str))
        self.assertEqual(bundle["board"].count('data-task-id="math:id:circles"'), 1)

    def test_empty_unlinked_duplicate_and_omitted_evidence_rejected(self):
        for entry, message in [
            ("", "matching evidence"),
            ("- 2024-04-01: no anchor\n", "stable evidence"),
            (self.original * 2, "matching evidence"),
            (self.original + '- 2024-04-01: <a id="other"></a> second\n', "missing @lesson"),
            (self.original + "  - #42 still owed\n", "#42"),
        ]:
            with self.subTest(entry=entry):
                self.log.write_text("# Log\n" + entry)
                before = self.log.read_bytes()
                with self.assertRaisesRegex(ValueError, message):
                    self.write(self.row)
                self.assertEqual(self.log.read_bytes(), before)

    def test_same_day_conflict_and_superseding_revision(self):
        self.write(self.row)
        original = self.log.read_bytes()
        with self.assertRaisesRegex(ValueError, "conflicting"):
            self.write(dict(self.row, minutes=9))
        self.assertEqual(self.log.read_bytes(), original)
        self.write(dict(self.row, revision=2, block="renamed", minutes=9))
        task, = self.plan()["pending"]
        self.assertEqual((task["task_id"], task["minutes"]), ("math:id:circles", 9))
        self.write(dict(event="record-only", evidence="#try", reason="linked above", block="note"))
        self.assertEqual(self.plan()["pending"][0]["task_id"], task["task_id"])

    def test_same_day_done_and_unverified_done_cannot_clear_delayed_check(self):
        self.write(self.row)
        done = dict(id="circles", block="checked", event="done", revision=2, evidence="#try")
        with self.assertRaisesRegex(ValueError, "verified result"):
            self.write(done)
        with self.assertRaisesRegex(ValueError, "same-day"):
            self.write(dict(done, result="verified"))
        self.assertEqual(len(self.plan()["pending"]), 1)

    def test_awaiting_then_verified_is_one_continuous_task(self):
        self.write(self.row)
        self.log.write_text(self.log.read_text() + '- 2024-04-02: <a id="paper"></a>provided\n')
        waiting = dict(id="circles", block="handout", event="awaiting", evidence="#paper", minutes=8)
        self.write(waiting, day=DUE)
        task, = self.plan(DUE)["blocked"]
        self.assertEqual((task["task_id"], task["reason"]), ("math:id:circles", "awaiting-response"))
        self.log.write_text(self.log.read_text() + '- 2024-04-03: <a id="check"></a>verified\n')
        later = DUE + timedelta(days=1)
        self.write(dict(id="circles", block="return", event="done", evidence="#check", result="verified"), day=later)
        self.assertEqual(self.plan(later)["coverage"]["registered"], 0)
        self.assertEqual(len(self.plan()["pending"]), 1)

    def test_unknown_weakness_rejected_before_mutating_file(self):
        with self.assertRaisesRegex(ValueError, "unknown weakness"):
            self.write(dict(self.row, wid=8))
        self.assertEqual(self.log.read_text(), self.original)

    def test_distinct_ids_for_one_block_and_shared_exercise(self):
        self.write(dict(self.row, exercise="paper"), dict(self.row, id="angles", exercise="paper", minutes=4))
        plan = make_plan(self.root, DUE, minutes=10, offline=True)
        self.assertFalse(plan["today"])
        self.assertEqual([t["next_date"] for t in plan["pending"]], [DUE + timedelta(days=1)] * 2)
        self.assertEqual(sum(t["minutes"] for t in self.plan(DUE)["today"]), 12)

    def test_board_rejects_a_hidden_loss_and_duplicate(self):
        self.write(self.row)
        bundle = build_board.board_bundle(self.root, build_board.parse_vault_data(self.root, DAY), offline=True)
        for bad in ("", bundle["agenda"] * 2):
            with self.assertRaisesRegex(ValueError, "board coverage failure"):
                verify_board(bundle["plan"], bad)

    def test_coverage_rejects_loss_or_duplicate_even_if_counts_match(self):
        tasks = [Task("math", k, "full-check", DAY, 2, "test") for k in ("a", "b")]
        items = schedule(tasks, DAY, {}, None)["today"]
        for bad in (items[:1], items + items[:1], [items[0]] * 2):
            with self.assertRaisesRegex(ValueError, "coverage failure"):
                verify_coverage(tasks, bad)

    def test_closed_retention_needs_a_handoff_and_minimum_interval(self):
        (self.root / "weakness-ledger.md").write_text(
            "## 已销号或已并号\n\n"
            "| 编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 验收或并号依据 |\n"
            "|---|---|---|---|---|\n"
            "| 8 | angle | 4/5 | 2024-04-01 | [try](math/log.md#try) |\n")
        with self.assertRaisesRegex(ValueError, "#8 missing"):
            self.write(self.row)
        with self.assertRaisesRegex(ValueError, "retention before"):
            self.write(dict(self.row, wid=8))
        self.write(dict(self.row, wid=8, action="spaced-check", due="2024-04-15"))
        self.assertEqual(self.plan()["pending"][0]["wid"], 8)
