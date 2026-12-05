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


class CheckVaultTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studystack-test-"))
        self.vault = self.tmp / "vault"
        shutil.copytree(REPO_ROOT / "examples" / "self-learner-vault", self.vault)
        self.as_of = date(2026, 12, 5)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_valid_example_vault_passes(self):
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 0, "\n".join(msgs))

    def test_catches_rest_weekday_due_date(self):
        # 2026-12-06 is Sunday (weekday 6, configured rest day in example vault)
        ledger = self.vault / "weakness-ledger.md"
        ledger.write_text(
            ledger.read_text(encoding="utf-8").replace("`2026-12-08`", "`2026-12-06`"),
            encoding="utf-8",
        )
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("configured rest day" in m for m in msgs), "\n".join(msgs))

    def test_catches_three_fifths_in_focus_pool(self):
        # 3/5 near-graduation items must NOT occupy Focus Pool slots
        ledger = self.vault / "weakness-ledger.md"
        text = ledger.read_text(encoding="utf-8")
        text = text.replace(
            "| Focus 2 | Python Systems | [#4 Isolate mutable default arguments across recursive calls](#w04) | `2/5` |",
            "| Focus 2 | Calculus | [#3 Choose u-substitution vs. integration by parts from integrand structure](#w03) | `3/5` |",
        )
        ledger.write_text(text, encoding="utf-8")
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("not allowed in Focus Pool" in m for m in msgs), "\n".join(msgs))

    def test_catches_graduated_item_left_in_active_table(self):
        ledger = self.vault / "weakness-ledger.md"
        text = ledger.read_text(encoding="utf-8").replace(
            "| 3 | <a id=\"w03\"></a>**Choose u-substitution vs. integration by parts from integrand structure** | `3/5` |",
            "| 3 | <a id=\"w03\"></a>**Choose u-substitution vs. integration by parts from integrand structure** | `4/5` |",
        )
        ledger.write_text(text, encoding="utf-8")
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("reached 4/5 and must graduate" in m for m in msgs), "\n".join(msgs))

    def test_catches_global_focus_wip_cap(self):
        cfg_path = self.vault / "study.config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["limits"]["focus_pool_max"] = 1
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("WIP cap 1" in m for m in msgs), "\n".join(msgs))

    def test_catches_per_subject_focus_wip_cap(self):
        cfg_path = self.vault / "study.config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["limits"]["focus_pool_max"] = 5
        cfg["limits"]["focus_per_subject_max"] = 1
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        ledger = self.vault / "weakness-ledger.md"
        text = ledger.read_text(encoding="utf-8")
        text = text.replace(
            "| 3 | <a id=\"w03\"></a>**Choose u-substitution vs. integration by parts from integrand structure** | `3/5` |",
            "| 3 | <a id=\"w03\"></a>**Choose u-substitution vs. integration by parts from integrand structure** | `2/5` |",
        ).replace(
            "| Focus 2 | Python Systems | [#4 Isolate mutable default arguments across recursive calls](#w04) | `2/5` | Unhinted fresh debugging task (full runnable test) | `2026-12-09` |",
            "| Focus 2 | Calculus | [#3 Choose u-substitution vs. integration by parts from integrand structure](#w03) | `2/5` | Route-selection micro-lesson | `2026-12-09` |",
        )
        ledger.write_text(text, encoding="utf-8")
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("per-subject cap 1" in m for m in msgs), "\n".join(msgs))

    def test_catches_stale_snapshot(self):
        # Checking 30 days later should flag stale snapshots older than 14 days
        code, msgs = check_vault.run_checks(self.vault, as_of=date(2027, 1, 5), skip_weakness=True)
        self.assertEqual(code, 1)
        self.assertTrue(any("older than 14 days" in m for m in msgs), "\n".join(msgs))

    def test_catches_broken_local_anchor(self):
        ledger = self.vault / "weakness-ledger.md"
        ledger.write_text(
            ledger.read_text(encoding="utf-8").replace("#mvt-probe-1204", "#nonexistent-anchor"),
            encoding="utf-8",
        )
        code, msgs = check_vault.run_checks(self.vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("missing target anchor" in m for m in msgs), "\n".join(msgs))


if __name__ == "__main__":
    unittest.main()
