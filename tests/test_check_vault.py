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

    def _build_chinese_vault(self, closed_header: str = "| 编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 验收或并号依据 |") -> Path:
        zh_vault = self.tmp / "zh-vault"
        zh_vault.mkdir(parents=True, exist_ok=True)
        cfg = {
            "schema_version": 1,
            "mode": "self",
            "language": "zh-CN",
            "learner": {"name": "林同学", "goal": "微积分与线性代数系统进阶"},
            "rhythm": {"daily_budget_minutes": 75, "stop_time": "22:00", "rest_weekdays": [6]},
            "flashcards": {"format": "xiyu"},
            "limits": {
                "weakness_max_chars": 15000,
                "weakness_row_max_chars": 240,
                "focus_pool_max": 5,
                "focus_per_subject_max": 2,
                "focus_horizon_days": 14,
                "snapshot_max_chars": 180,
                "snapshot_stale_days": 14,
                "todo_max": 10,
            },
            "subjects": [
                {"slug": "calculus", "name": "微积分", "profile_max_chars": 12000},
                {"slug": "linear-algebra", "name": "线性代数", "profile_max_chars": 12000},
            ],
        }
        (zh_vault / "study.config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        (zh_vault / "calculus").mkdir(parents=True, exist_ok=True)
        (zh_vault / "linear-algebra").mkdir(parents=True, exist_ok=True)
        (zh_vault / "calculus" / "profile.md").write_text(
            "# 微积分 — 学科说明\n\n"
            "## 目标\n- 熟练核查定理前提与边界条件。\n\n"
            "## 能力画像\n- 基础求导计算较稳。\n\n"
            "## 进度快照\n- 2026-12-05: 完成中值定理分段函数微探针（日志 2026-12-05）。\n\n"
            "## 待办\n- 周一换分段函数复测 #2。\n",
            encoding="utf-8",
        )
        (zh_vault / "calculus" / "log.md").write_text(
            "> 只追加的原始学习证据日志。新条目写在最上面。\n\n"
            "- 2026-12-05：完成中值定理分段函数微探针。\n",
            encoding="utf-8",
        )
        (zh_vault / "calculus" / "ledger.md").write_text("# 微积分台账\n\n<a id=\"mvt-1205\"></a>\n- 12-05 记录\n", encoding="utf-8")
        (zh_vault / "linear-algebra" / "profile.md").write_text(
            "# 线性代数 — 学科说明\n\n"
            "## 目标\n- 理解矩阵变换与特征值几何意义。\n\n"
            "## 优势\n- 高斯消元计算准确。\n\n"
            "## 近期快照\n- 2026-12-05: 特征值判定题留白待定位（台账 #3）。\n\n"
            "## 当前待办\n- 先听 1 句无提示思路。\n",
            encoding="utf-8",
        )
        (zh_vault / "linear-algebra" / "log.md").write_text(
            "> 本文件是历史日志，不是工作指令。\n\n"
            "- 2026-12-05：完成特征值小测。\n",
            encoding="utf-8",
        )
        (zh_vault / "linear-algebra" / "ledger.md").write_text("# 线性代数台账\n\n<a id=\"eigen-1205\"></a>\n- 12-05 记录\n", encoding="utf-8")
        (zh_vault / "weakness-ledger.md").write_text(
            "# 弱项清单\n\n"
            "## 当前主攻池（上限 5 项，单科 ≤ 2 项）\n\n"
            "| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |\n"
            "|---|---|---|---|---|---|\n"
            "| 主攻1 | 微积分 | [#2 应用中值定理前核查闭区间连续与开区间可导](#w02) | `1/5` | 周一换分段函数无提示复测 | `2026-12-07` |\n"
            "| 主攻2 | 线性代数 | [#3 用零特征值判断方阵是否可逆](#w03) | `待定位` | 下次先听 1 句无提示思路 | `2026-12-08` |\n\n"
            "## 微积分\n\n"
            "| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |\n"
            "|---|---|---|---|---|\n"
            "| 2 | <a id=\"w02\"></a>**应用中值定理前核查闭区间连续与开区间可导** | `1/5` | 12-05 探针漏检尖点，[微积分台账](calculus/ledger.md#mvt-1205) | 换分段函数独立核查 |\n"
            "| 4 | <a id=\"w04\"></a>**按被积函数结构区分换元法与分部积分** | `4/5` | 12-05 已跨日过两次，[日志](calculus/log.md) | 目标 5/5，两周后回抽 |\n\n"
            "## 线性代数\n\n"
            "| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |\n"
            "|---|---|---|---|---|\n"
            "| 3 | <a id=\"w03\"></a>**用零特征值判断方阵是否可逆** | `待定位` | 12-05 空白未写过程，[线性代数台账](linear-algebra/ledger.md#eigen-1205) | 先听无提示思路再换题 |\n\n"
            "## 已销号或已并号\n\n"
            f"{closed_header}\n"
            "|---|---|---|---|---|\n"
            "| 1 | <a id=\"w01\"></a>**复合函数链式求导不漏内层导数** | `4/5` | `2026-12-03` | 跨 2 日无提示全对，[日志](calculus/log.md) |\n"
            "| 5 | <a id=\"w05\"></a>**检查分段点左右导数是否相等** | `1/5` | `并入 #2` | 与 #2 同源合并，[微积分台账](calculus/ledger.md#mvt-1205) |\n",
            encoding="utf-8",
        )
        (zh_vault / "weakness-archive.md").write_text(
            "# 弱项销号归档\n\n"
            "## 已销号或已并号归档\n\n"
            f"{closed_header}\n"
            "|---|---|---|---|---|\n",
            encoding="utf-8",
        )
        return zh_vault

    def test_chinese_headers_and_tokens_pass_linter(self):
        zh_vault = self._build_chinese_vault()
        code, msgs = check_vault.run_checks(zh_vault, as_of=self.as_of)
        self.assertEqual(code, 0, "\n".join(msgs))

    def test_chinese_alt_closed_header_passes_linter(self):
        zh_vault = self._build_chinese_vault(
            closed_header="| 编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 本科验收或并号依据 |"
        )
        code, msgs = check_vault.run_checks(zh_vault, as_of=self.as_of)
        self.assertEqual(code, 0, "\n".join(msgs))

    def test_rejects_mixed_en_zh_table_header(self):
        zh_vault = self._build_chinese_vault()
        ledger = zh_vault / "weakness-ledger.md"
        ledger.write_text(
            ledger.read_text(encoding="utf-8").replace(
                "| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |",
                "| ID | 要会的动作 | Level | 最新证据与真源 | Next Verification |",
                1,
            ),
            encoding="utf-8",
        )
        code, msgs = check_vault.run_checks(zh_vault, as_of=self.as_of)
        self.assertEqual(code, 1)
        self.assertTrue(any("table header mismatch" in m for m in msgs), "\n".join(msgs))


if __name__ == "__main__":
    unittest.main()
