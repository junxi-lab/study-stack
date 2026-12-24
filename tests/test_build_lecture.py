from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import build_lecture  # noqa: E402


class BuildLectureTests(unittest.TestCase):
    def test_flagship_demo_passes_zero_errors(self):
        demo = REPO_ROOT / "examples" / "demo-lecture-right-triangle-circles.html"
        self.assertTrue(demo.exists(), "Built demo HTML must exist")
        errors = build_lecture.lint_html(demo.read_text(encoding="utf-8"))
        self.assertEqual(errors, [])

    def test_rejects_transfer_keys_even_outside_the_question(self):
        key = '<details class="ans"><summary>Check</summary>42</details>'
        card = '<div class="q-card">Question</div>'
        for html in (
            f'<div class="q-card">{key}</div>',
            f'<div class="quiz">{card}{key}</div>',
            f'<div class="quiz">{card}</div>{key}',
            f'{card}<details><summary>核对答案</summary>42</details>',
            '<div class="q-card"><span class="final">42</span></div>',
            f'<section class="solution" hidden>42</section>{card}',
            f'<div class="q-card"><div class="faded-card">{key}</div></div>',
            '<div class="q-card"><details><summary>Check</summary>42</details></div>',
            '<div class="q-card" data-answer="42"></div>',
        ):
            with self.subTest(html=html):
                errors = build_lecture.lint_html(html)
                self.assertTrue(any("answer key" in e for e in errors), errors)

    def test_answer_in_textarea_or_detached_print_check(self):
        for html in (
            '<div class="q-card"><textarea>42</textarea></div>',
            '<div class="q-card">6×7?</div><details><summary>Check</summary><p>42</p></details>',
            '<details><summary>自测</summary>42</details>',
        ):
            with self.subTest(html=html):
                self.assertTrue(build_lecture.lint_html(html))

    def test_allows_faded_feedback_next_to_independent_question(self):
        html = (
            '<div class="quiz"><div class="faded-card">'
            '<details class="ans"><summary>Check step</summary>42</details></div>'
            '<div class="q-card"><div class="dot-pad"></div></div></div>'
        )
        self.assertEqual(build_lecture.lint_html(html), [])

    def test_rejects_placeholder_inside_practice_input(self):
        bad = '<div class="quiz"><div class="q-card"><input type="text" placeholder="Hint: use r=(a+b-c)/2"></div></div>'
        errors = build_lecture.lint_html(bad)
        self.assertTrue(any("placeholder" in e for e in errors), errors)

    def test_rejects_predict_gate_inside_independent_quiz(self):
        bad = '<div class="quiz"><div class="q-card"><div class="predict-gate"><button class="predict-opt">A</button></div></div></div>'
        errors = build_lecture.lint_html(bad)
        self.assertTrue(any("inside independent practice" in e for e in errors), errors)

    def test_rejects_boundary_lab_without_print_pair(self):
        bad = '<div class="lab boundary-lab has-print-pair"><div class="lab-live"></div></div>'
        errors = build_lecture.lint_html(bad)
        self.assertTrue(any("lab-print-pair" in e for e in errors), errors)

    def test_rejects_raw_svg_transform(self):
        bad = '<svg viewBox="0 0 100 100"><g transform="translate(10,20)"><circle cx="5" cy="5" r="2"/></g></svg>'
        errors = build_lecture.lint_html(bad)
        self.assertTrue(any("transform" in e for e in errors), errors)

    def test_rejects_unresolved_template_tokens(self):
        bad = "<style>%%LECTURE_CSS%%</style><script>%%LECTURE_JS%%</script>"
        errors = build_lecture.lint_html(bad)
        self.assertEqual(len(errors), 2)

    def test_rejects_unresolved_lesson_meta_placeholders(self):
        bad = (
            '<head><meta name="lesson-date" content="YYYY-MM-DD">'
            '<meta name="source-problem" content="[Exact Source Problem]"></head>'
        )
        errors = build_lecture.lint_html(bad)
        self.assertEqual(len(errors), 2, errors)

    def test_rejects_stale_lesson_when_source_date_is_newer(self):
        old_lesson = (
            '<head><meta name="lesson-date" content="2026-11-22">'
            '<meta name="source-problem" content="Skier v-t graph at t=8s"></head>'
        )
        errors = build_lecture.lint_html(old_lesson, expected_source_date="2026-12-06")
        self.assertTrue(any("STALE_LESSON_LINK" in e for e in errors), errors)

    def test_accepts_fresh_lesson_matching_source_date(self):
        fresh = (
            '<head><meta name="lesson-date" content="2026-12-06">'
            '<meta name="source-problem" content="Cart v-t graph at t=2.0s and t=10.0s"></head>'
        )
        errors = build_lecture.lint_html(fresh, expected_source_date="2026-12-06")
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
