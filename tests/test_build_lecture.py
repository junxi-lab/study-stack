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


if __name__ == "__main__":
    unittest.main()
