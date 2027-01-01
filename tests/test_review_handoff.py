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

    def _write_active_ledger(self, *, focus_due=None, next_check="Fresh variant"):
        focus_section = ""
        if focus_due:
            focus_section = (
                "## Active Focus Pool\n\n"
                "| Slot | Subject | Skill | Level | Next Action & Channel | Target Date |\n"
                "|---|---|---|---|---|---|\n"
                f"| Focus 1 | Math | [#113 Area ratio](#w113) | 1/5 | Fresh proof | {focus_due} |\n\n"
            )
        (self.root / "weakness-ledger.md").write_text(
            focus_section
            + "## Math\n\n"
            "| ID | Target Skill | Level | Latest Evidence & Source | Next Verification |\n"
            "|---|---|---|---|---|\n"
            f"| 113 | <a id=\"w113\"></a>Area ratio | 1/5 | [try](math/log.md#try) | {next_check} |\n",
            encoding="utf-8",
        )

    def test_correction_coexists_with_delayed_review_and_renders_on_board(self):
        later = date(2024, 4, 4)
        self._write_active_ledger(focus_due=str(later))
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        review = dict(wid=113, block="Fresh area ratio proof", event="review", action="fresh-attempt",
                      due=str(later), evidence="#try", minutes=7)
        corr = dict(wid=113, id="c1-q5b", track="correction", event="awaiting",
                    block="Submit written correction for Q5(2)", evidence="#try", minutes=5)
        self.write(review, corr)
        plan = self.plan()
        self.assertEqual(plan["coverage"], dict(registered=2, accounted=2, missing=0, duplicates=0))
        pending_task, = plan["pending"]
        blocked_task, = plan["blocked"]
        self.assertEqual((pending_task["task_id"], pending_task["focus"], pending_task["track"]),
                         ("math:w113", True, "review"))
        self.assertEqual((blocked_task["task_id"], blocked_task["reason"], blocked_task["focus"], blocked_task["track"]),
                         ("math:corr:c1-q5b", "awaiting-correction", False, "correction"))
        bundle = build_board.board_bundle(self.root, build_board.parse_vault_data(self.root, DAY), offline=True)
        self.assertIn('data-task-id="math:corr:c1-q5b"', bundle["agenda"])
        self.assertIn("Awaiting corrections", bundle["agenda"])
        verify_board(bundle["plan"], bundle["board"])

        self.log.write_text(self.log.read_text(encoding="utf-8") + '- 2024-04-01: <a id="fix1"></a>Fixed #113\n',
                            encoding="utf-8")
        same_day_done = dict(wid=113, id="c1-q5b", track="correction", event="done", result="verified",
                             block="Q5(2) written correction verified", evidence="#fix1")
        with self.assertRaises(ValueError):
            self.write(same_day_done)
        self.write(dict(same_day_done, revision=2))
        after = self.plan()
        self.assertEqual(after["blocked"], [])
        self.assertEqual([t["task_id"] for t in after["pending"]], ["math:w113"])

    def test_later_day_correction_return_satisfies_anchor_and_preserves_review(self):
        later = date(2024, 4, 4)
        self._write_active_ledger()
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        self.write(
            dict(wid=113, block="Fresh proof", event="review", action="fresh-attempt",
                 due=str(later), evidence="#try", minutes=7),
            dict(wid=113, id="c1-q5b", track="correction", event="awaiting",
                 block="Submit Q5(2) correction", evidence="#try", minutes=5),
        )
        self.log.write_text(self.log.read_text(encoding="utf-8") + '- 2024-04-02: <a id="fix2"></a>Returned #113 redo\n',
                            encoding="utf-8")
        self.write(dict(wid=113, id="c1-q5b", track="correction", event="done", result="verified",
                        block="Q5(2) correction verified", evidence="#fix2"), day=DUE)
        plan = self.plan(DUE)
        self.assertEqual(plan["blocked"], [])
        self.assertEqual([t["task_id"] for t in plan["pending"]], ["math:w113"])

    def test_correction_validation_enforced_in_strict_and_nonstrict_vaults(self):
        self._write_active_ledger()
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        base_review = dict(wid=113, block="Fresh proof", event="review", action="fresh-attempt",
                           due="2024-04-04", evidence="#try", minutes=7)
        bad_rows = [
            dict(wid=113, id="c1", track="unknown", event="awaiting", block="x", evidence="#try", minutes=5),
            dict(wid=113, track="correction", event="awaiting", block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="review", action="fresh-attempt",
                 due="2024-04-04", block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="mixed", block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="record-only", reason="note",
                 block="x", evidence="#try"),
            dict(wid=113, id="c1", track="correction", event="awaiting", exercise="set1",
                 block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="awaiting", deadline="2024-04-05",
                 block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="awaiting", action="fresh-attempt",
                 block="x", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="done", block="x", evidence="#try"),
            dict(wid=113, id="c1", track="correction", event="done", result="verified", due="2024-04-05",
                 block="x", evidence="#try"),
            dict(wid=113, id="c1", track="correction", event="retired", block="x", evidence="#try"),
            dict(wid=113, id="c1", track="correction", event="retired", reason="waived", due="2024-04-05",
                 block="x", evidence="#try"),
        ]
        for bad in bad_rows:
            with self.subTest(strict=True, bad=bad):
                with self.assertRaises(ValueError):
                    self.write(base_review, bad)

        # Non-strict vault (no planning config): same safety checks and same-day revision conflict must hold.
        (self.root / "study.config.json").write_text(
            json.dumps(dict(mode="self", subjects=[dict(slug="math", name="Math")])),
            encoding="utf-8",
        )
        for bad in (
            dict(id="c1", track="correction", event="done", block="x", evidence="verbal"),
            dict(id="c1", track="correction", event="done", result="verified", due="2024-04-05",
                 block="x", evidence="photo"),
            dict(id="c1", track="correction", event="retired", block="x", evidence="note"),
            dict(id="c1", track="correction", event="record-only", reason="note", block="x", evidence="note"),
        ):
            with self.subTest(strict=False, bad=bad):
                self.log.write_text(f"- 2024-04-01: @lesson {json.dumps(bad)}\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    make_plan(self.root, DAY, offline=True)

        self.log.write_text(
            '- 2024-04-01: @lesson {"id":"c1","track":"correction","event":"done","result":"verified","block":"Fixed","evidence":"photo"}\n'
            '- 2024-04-01: @lesson {"id":"c1","track":"correction","event":"awaiting","block":"Fix","minutes":5,"evidence":"quiz"}\n',
            encoding="utf-8",
        )
        with self.assertRaises(ValueError):
            make_plan(self.root, DAY, offline=True)

    def test_correction_cannot_replace_active_mastery_followup(self):
        self._write_active_ledger()
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        # Zero mastery follow-up: awaiting, done, and retired must all fail.
        for corr in (
            dict(wid=113, id="c1", track="correction", event="awaiting", block="Fix", evidence="#try", minutes=5),
            dict(wid=113, id="c1", track="correction", event="done", result="verified", block="Fixed", evidence="#try"),
            dict(wid=113, id="c1", track="correction", event="retired", reason="waived", block="Fix", evidence="#try"),
        ):
            with self.subTest(corr=corr["event"]):
                with self.assertRaises(ValueError):
                    self.write(corr)

        # Stale earlier mastery done cannot cover a later correction miss.
        self.log.write_text(
            '# Observations\n'
            '- 2024-04-01: @lesson {"wid":113,"event":"done","result":"verified","block":"old","evidence":"#old"}\n'
            '- 2024-04-01: <a id="old"></a>Old #113\n'
            '- 2024-04-05: <a id="c5"></a>New miss #113\n',
            encoding="utf-8",
        )
        with self.assertRaises(ValueError):
            self.write(
                dict(wid=113, id="c5-q5", track="correction", event="done", result="verified",
                     block="Corrected", evidence="#c5"),
                day=date(2024, 4, 5),
            )

        # Legitimate later-day mastery retirement after an earlier closed correction passes.
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        self.write(
            dict(wid=113, block="Fresh", event="review", action="fresh-attempt",
                 due="2024-04-04", evidence="#try", minutes=7),
            dict(wid=113, id="c1", track="correction", event="awaiting", block="Fix", evidence="#try", minutes=5),
        )
        self.log.write_text(self.log.read_text(encoding="utf-8") + '- 2024-04-02: <a id="fix2"></a>Fixed #113\n',
                            encoding="utf-8")
        self.write(dict(wid=113, id="c1", track="correction", event="done", result="verified",
                        block="Verified", evidence="#fix2"), day=date(2024, 4, 2))
        self.log.write_text(self.log.read_text(encoding="utf-8") + '- 2024-04-05: <a id="ret5"></a>Paused #113\n',
                            encoding="utf-8")
        self.write(dict(wid=113, event="retired", reason="Deferred after finals", block="Pause", evidence="#ret5"),
                   day=date(2024, 4, 5))
        self.assertEqual(self.plan(date(2024, 4, 5))["coverage"]["registered"], 0)

        # Moving #113 to Closed or Merged after an earlier closed correction passes cleanly.
        (self.root / "weakness-ledger.md").write_text(
            "## Closed or Merged\n\n"
            "| ID | Target Skill | Level at Close | Graduated Date or Merged Into | Evidence |\n"
            "|---|---|---|---|---|\n"
            "| 113 | <a id=\"w113\"></a>Area ratio | 4/5 | 2024-04-05 | [ret5](math/log.md#ret5) |\n",
            encoding="utf-8",
        )
        self.assertEqual(self.plan(date(2024, 4, 5))["coverage"]["registered"], 0)

        # A correction record cannot satisfy a focus slot or dated verification obligation.
        self._write_active_ledger(focus_due="2024-04-04", next_check="2024-04-04 fresh variant")
        self.log.write_text('# Observations\n- 2024-04-01: <a id="try"></a>Missed #113\n', encoding="utf-8")
        with self.assertRaises(ValueError):
            self.write(dict(wid=113, id="c1", track="correction", event="awaiting",
                            block="Fix", evidence="#try", minutes=5))

    def test_widless_correction_opens_and_closes_in_strict_mode(self):
        self.config["language"] = "zh-CN"
        (self.root / "study.config.json").write_text(json.dumps(self.config), encoding="utf-8")
        self.log.write_text('# Observations\n- 2024-04-01: <a id="slip1"></a>Sign slip on Q1\n', encoding="utf-8")
        self.write(dict(id="q1-slip", track="correction", event="awaiting",
                        block="Fix Q1 sign slip", evidence="#slip1", minutes=3))
        task, = self.plan()["blocked"]
        self.assertEqual((task["task_id"], task["reason"], task["wid"]), ("math:corr:q1-slip", "awaiting-correction", None))
        bundle = build_board.board_bundle(self.root, build_board.parse_vault_data(self.root, DAY), offline=True)
        self.assertIn("待交订正", bundle["agenda"])
        verify_board(bundle["plan"], bundle["board"])
        self.log.write_text(self.log.read_text(encoding="utf-8") + '- 2024-04-01: <a id="slipfix"></a>Fixed Q1\n',
                            encoding="utf-8")
        self.write(dict(id="q1-slip", track="correction", event="done", result="verified", revision=2,
                        block="Q1 sign fixed", evidence="#slipfix"))
        self.assertEqual(self.plan()["blocked"], [])
