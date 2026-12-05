from datetime import date
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import check_vault  # noqa: E402
import init_vault  # noqa: E402


class InitVaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studystack-init-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_self_mode_vault_passes_linter_out_of_box(self):
        cfg = json.loads((REPO_ROOT / "templates" / "study.config.json").read_text(encoding="utf-8"))
        cfg["mode"] = "self"
        vault = self.tmp / "self-vault"
        today = date(2026, 12, 5)
        init_vault.init_vault(vault, cfg, today=today)
        code, msgs = check_vault.run_checks(vault, as_of=today)
        self.assertEqual(code, 0, "\n".join(msgs))

    def test_companion_mode_custom_subjects_passes_linter(self):
        cfg = json.loads((REPO_ROOT / "templates" / "study.config.json").read_text(encoding="utf-8"))
        cfg["mode"] = "companion"
        cfg["rhythm"]["rest_weekdays"] = [4]  # Friday rest day
        cfg["subjects"] = [
            {"slug": "maths", "name": "Mathematics", "profile_max_chars": 12000},
            {"slug": "physics", "name": "Physics", "profile_max_chars": 12000},
        ]
        vault = self.tmp / "companion-vault"
        today = date(2026, 12, 5)
        init_vault.init_vault(vault, cfg, today=today)
        code, msgs = check_vault.run_checks(vault, as_of=today)
        self.assertEqual(code, 0, "\n".join(msgs))
        self.assertIn("Companion mode", (vault / "maths" / "profile.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
