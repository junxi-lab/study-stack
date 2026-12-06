from pathlib import Path
import sys
import unittest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))

import read_vault  # noqa: E402


class ReadVaultTests(unittest.TestCase):
    def test_extracts_item_with_header(self):
        ledger = REPO_ROOT / "examples" / "self-learner-vault" / "weakness-ledger.md"
        lines = ledger.read_text(encoding="utf-8").splitlines()
        out = read_vault.extract_item(lines, "2")
        self.assertIn("Mean Value Theorem", out)
        self.assertIn("| ID | Target Skill |", out)

    def test_extracts_section(self):
        ledger = REPO_ROOT / "examples" / "self-learner-vault" / "weakness-ledger.md"
        lines = ledger.read_text(encoding="utf-8").splitlines()
        out = read_vault.extract_section(lines, "Active Focus Pool")
        self.assertIn("Focus 1", out)
        self.assertNotIn("## Closed or Merged", out)

    def test_extracts_chinese_item_and_section(self):
        lines = [
            "# 弱项清单",
            "## 当前主攻池（上限 5 项，单科 ≤ 2 项）",
            "| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |",
            "|---|---|---|---|---|---|",
            "| 主攻1 | 数学 | [#2 求内切圆半径](#w02) | `1/5` | 换图复测 | `2026-12-07` |",
            "## 数学",
            "| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |",
            "|---|---|---|---|---|",
            "| 2 | <a id=\"w02\"></a>**求内切圆半径** | `1/5` | [日志](maths/log.md) | 换图验 |",
        ]
        item_out = read_vault.extract_item(lines, "2")
        self.assertIn("| 编号 | 要会的动作 |", item_out)
        self.assertIn("求内切圆半径", item_out)
        sec_out = read_vault.extract_section(lines, "当前主攻池")
        self.assertIn("主攻1", sec_out)
        self.assertNotIn("## 数学", sec_out)

    def test_html_text_strips_style_script_and_redacts_data_uri(self):
        sample = (
            "<html><head><style>.x{color:red}</style></head>"
            "<body><h1>Demo</h1><p>Hello <sup>2</sup></p>"
            "<img alt='diag' src='data:image/png;base64,AAAA1234'/>"
            "<script>const secret=1;</script></body></html>"
        )
        text = read_vault.html_to_text(sample)
        self.assertIn("# Demo", text)
        self.assertIn("Hello <sup>2</sup>", text)
        self.assertNotIn("color:red", text)
        self.assertNotIn("secret=1", text)
        redacted = read_vault.redact_data(sample)
        self.assertIn("[embedded data URI omitted]", redacted)
        self.assertNotIn("AAAA1234", redacted)


if __name__ == "__main__":
    unittest.main()
