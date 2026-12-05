from datetime import date
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import build_board  # noqa: E402


class BuildBoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studystack-board-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_builds_offline_board_from_example_vault(self):
        vault = REPO_ROOT / "examples" / "self-learner-vault"
        out = self.tmp / "board.html"
        built = build_board.build_board(vault, out, as_of=date(2026, 12, 5))
        self.assertTrue(built.exists())
        html_text = built.read_text(encoding="utf-8")
        self.assertIn("2 / 5", html_text)
        self.assertIn("Mean Value Theorem", html_text)
        self.assertIn("Graduated (4/5+)", html_text)
        self.assertIn("Rest: Sun", html_text)
        self.assertIn("Toggle Light / Dark", html_text)


if __name__ == "__main__":
    unittest.main()
