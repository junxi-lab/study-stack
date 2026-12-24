from pathlib import Path
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import print_lecture  # noqa: E402


class PrintLectureTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studystack-print-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_inject_print_harness_adds_css_and_js(self):
        injected = print_lecture.inject_print_harness("<html><body><main></main></body></html>")
        self.assertIn("studystack-print-css", injected)
        self.assertIn("studystack-print-js", injected)

    def test_refuses_independent_answer_before_invoking_chrome(self):
        src = self.tmp / "unsafe.html"
        src.write_text('<div class="q-card"><details class="ans"><summary>Check</summary>42</details></div>')
        out = self.tmp / "unsafe.pdf"
        with self.assertRaisesRegex(ValueError, "Student"):
            print_lecture.render_pdf(src, out, chrome_bin=str(self.tmp / "absent"))
        self.assertFalse(out.exists())

    def test_renders_flagship_demo_to_valid_pdf(self):
        try:
            print_lecture.find_chrome()
        except FileNotFoundError:
            self.skipTest("Chrome not installed in test environment")
        demo = REPO_ROOT / "examples" / "demo-lecture-right-triangle-circles.html"
        out_pdf = self.tmp / "demo.pdf"
        print_lecture.render_pdf(demo, out_pdf)
        self.assertTrue(out_pdf.exists())
        self.assertTrue(out_pdf.read_bytes().startswith(b"%PDF-"))
        self.assertGreater(out_pdf.stat().st_size, 15000)


if __name__ == "__main__":
    unittest.main()
