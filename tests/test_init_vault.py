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

    def test_zh_cn_vault_generates_chinese_headers_and_passes_linter(self):
        cfg = json.loads((REPO_ROOT / "templates" / "study.config.json").read_text(encoding="utf-8"))
        cfg["mode"] = "companion"
        cfg["language"] = "zh-CN"
        cfg["rhythm"]["rest_weekdays"] = [6]
        cfg["subjects"] = [
            {"slug": "calculus", "name": "微积分", "profile_max_chars": 12000},
            {"slug": "physics", "name": "大学物理", "profile_max_chars": 12000},
        ]
        vault = self.tmp / "zh-vault"
        today = date(2026, 12, 5)
        init_vault.init_vault(vault, cfg, today=today)
        ledger_text = (vault / "weakness-ledger.md").read_text(encoding="utf-8")
        self.assertIn("## 当前主攻池", ledger_text)
        self.assertIn("| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |", ledger_text)
        self.assertIn("| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |", ledger_text)
        self.assertIn("| 编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 验收或并号依据 |", ledger_text)
        code, msgs = check_vault.run_checks(vault, as_of=today)
        self.assertEqual(code, 0, "\n".join(msgs))

    def test_cli_language_flag_scaffolds_chinese_vault(self):
        vault = self.tmp / "cli-zh-vault"
        rc = init_vault.main([
            "--root", str(vault),
            "--mode", "self",
            "--language", "zh-CN",
            "--subjects", "maths:数学",
            "--rest-weekdays", "6",
        ])
        self.assertEqual(rc, 0)
        cfg = json.loads((vault / "study.config.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["language"], "zh-CN")
        self.assertIn("| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |", (vault / "weakness-ledger.md").read_text(encoding="utf-8"))
        code, msgs = check_vault.run_checks(vault)
        self.assertEqual(code, 0, "\n".join(msgs))


if __name__ == "__main__":
    unittest.main()
