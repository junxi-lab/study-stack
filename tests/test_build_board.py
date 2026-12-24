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

    def test_lesson_metadata_does_not_count_as_another_session_or_publish_evidence(self):
        vault = self.tmp / "vault"
        shutil.copytree(REPO_ROOT / "examples" / "self-learner-vault", vault)
        (vault / "calculus" / "log.md").write_text(
            '- 2026-12-05: @lesson {"block":"chain rule","event":"untested","minutes":10,"evidence":"private key"}\n'
            '- 2026-12-04: First attempt.\n', encoding="utf-8")
        data = build_board.parse_vault_data(vault, date(2026, 12, 5))
        self.assertNotIn("private key", build_board.render_board_html(data))
        subject = next(s["name"] for s in data["config"]["subjects"] if s["slug"] == "calculus")
        self.assertEqual(data["subject_last_active"][subject], date(2026, 12, 4))

    def test_log_anchor_before_date_counts_as_latest_activity(self):
        vault = self.tmp / "vault"
        shutil.copytree(REPO_ROOT / "examples" / "self-learner-vault", vault)
        (vault / "calculus" / "log.md").write_text(
            '- 2026-12-04: Earlier entry.\n'
            '- <a id="probe"></a>2026-12-05：复测。\n'
            "-  <a id='extra'></a> **2026-12-03**: Earlier probe.\n"
            '- 2026-12-02：<a id="after"></a>首答。\n'
            '- <a id="2026-12-07"></a> See 2026-12-06.\n'
            '- <a id="invalid"></a>2026-02-30: Invalid.\n',
            encoding="utf-8",
        )
        data = build_board.parse_vault_data(vault, as_of=date(2026, 12, 5))
        subject = next(s["name"] for s in data["config"]["subjects"] if s["slug"] == "calculus")
        self.assertEqual(data["subject_last_active"][subject], date(2026, 12, 5))
        events = [(e.day, e.summary) for e in data["events"] if e.subject == subject]
        self.assertEqual(events, [
            (date(2026, 12, 5), "复测。"),
            (date(2026, 12, 4), "Earlier entry."),
            (date(2026, 12, 3), "Earlier probe."),
            (date(2026, 12, 2), "首答。"),
        ])

    def test_builds_chinese_board_from_chinese_headers_vault(self):
        vault = self.tmp / "zh-vault"
        (vault / "calculus").mkdir(parents=True, exist_ok=True)
        (vault / "study.config.json").write_text(
            '{\n'
            '  "schema_version": 1,\n'
            '  "mode": "self",\n'
            '  "language": "zh-CN",\n'
            '  "learner": {"name": "林同学", "goal": "微积分系统自学"},\n'
            '  "rhythm": {"daily_budget_minutes": 75, "stop_time": "22:00", "rest_weekdays": [6]},\n'
            '  "limits": {"weakness_max_chars": 15000, "focus_pool_max": 5, "focus_per_subject_max": 2},\n'
            '  "subjects": [{"slug": "calculus", "name": "微积分", "profile_max_chars": 12000}]\n'
            '}\n',
            encoding="utf-8",
        )
        (vault / "calculus" / "log.md").write_text(
            "> 只追加的原始学习证据日志。\n\n- 2026-12-05：完成了中值定理微探针。\n",
            encoding="utf-8",
        )
        (vault / "weakness-ledger.md").write_text(
            "# 弱项清单\n\n"
            "## 当前主攻池（上限 5 项，单科 ≤ 2 项）\n\n"
            "| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |\n"
            "|---|---|---|---|---|---|\n"
            "| 主攻1 | 微积分 | [#2 应用中值定理前核查连续与可导](#w02) | `1/5` | 周一换分段函数复测 | `2026-12-07` |\n\n"
            "## 微积分\n\n"
            "| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |\n"
            "|---|---|---|---|---|\n"
            "| 2 | <a id=\"w02\"></a>**应用中值定理前核查连续与可导** | `1/5` | 12-05 探针漏检尖点，[日志](calculus/log.md) | 换分段函数核查 |\n"
            "| 3 | <a id=\"w03\"></a>**按结构选择换元法或分部积分** | `待定位` | 12-05 空白，[日志](calculus/log.md) | 先听思路 |\n\n"
            "## 已销号或已并号\n\n"
            "| 编号 | 动作 | 当时等级 | 销号日期或并入的编号 | 验收或并号依据 |\n"
            "|---|---|---|---|---|\n"
            "| 1 | <a id=\"w01\"></a>**复合函数链式求导不漏内层导数** | `4/5` | `2026-12-03` | 跨日独立过两次，[日志](calculus/log.md) |\n"
            "| 4 | <a id=\"w04\"></a>**检查分段点左右导数是否相等** | `1/5` | `并入 #2` | 与 #2 同源，[日志](calculus/log.md) |\n",
            encoding="utf-8",
        )
        out = self.tmp / "board-zh.html"
        built = build_board.build_board(vault, out, as_of=date(2026, 12, 5))
        html_text = built.read_text(encoding="utf-8")
        self.assertIn('<html lang="zh-CN">', html_text)
        self.assertIn("自学模式", html_text)
        self.assertIn("1 / 5", html_text)
        self.assertIn("应用中值定理前核查连续与可导", html_text)
        self.assertIn("待定位: <b>1</b>", html_text)
        self.assertIn("休息：周日", html_text)
        self.assertIn("切换浅色 / 深色", html_text)
        self.assertIn("<th>销号 / 并号</th>", html_text)
        self.assertIn('<span class="ev-txt">完成了中值定理微探针。</span>', html_text)
        # Only #1 graduated (4/5); #4 was merged (并入 #2) and must not inflate graduated_count
        self.assertIn("<b>已销号 (4/5+)</b><div class=\"num\">1</div>", html_text)


if __name__ == "__main__":
    unittest.main()
