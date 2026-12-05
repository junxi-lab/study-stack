# 01 — 5 分钟快速上手

StudyStack 采用**双仓隔离**：公开仓放通用技能与工具，你的个人学习库放在独立私有文件夹或私有 Git 仓里。这样既能随时升级技能，又绝对不会把个人错题、成绩或日志传到公网。

## 第一步：选模式并初始化私有学习库

- **`self`（独立自学者模式）**：适合大学生、职场人、备考党——自己跑探针、自己先写后核对、自己维护弱项表。
- **`companion`（K-12 亲子伴学 / 导师模式）**：适合家长或老师——自动区分给大人看的诊断分析和给孩子看的零剧透讲义，并对拍照作业强制执行高清裁图核验。

一条命令建出干净、过机检的学习库：

```bash
# 自学示例（周日休息 = 6）
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" \
  --rest-weekdays 6

# 亲子伴学示例（周五休息 = 4）
python3 tools/init_vault.py \
  --root ../family-study-vault \
  --mode companion \
  --subjects "maths:Mathematics,physics:Physics" \
  --rest-weekdays 4
```

*（星期编码：`0`=周一，`1`=周二，`2`=周三，`3`=周四，`4`=周五，`5`=周六，`6`=周日。）*

立刻跑一遍体检脚本，看到全 `OK` 即建库成功：

```bash
python3 tools/check_vault.py --root ../my-study-vault
```

## 第二步：接入你正在用的 AI Agent

运行多端构建脚本：

```bash
npm run build:harnesses
```

按你的工具选用 `dist/` 下的对应**完整自包含**目录（均打包 `skills/`、`agents/`、`tools/`、`templates/`）：
- **Claude Code**：安装 `dist/claude-code/` 插件（`.claude-plugin/plugin.json`），输入 `/study-stack:study-mode` 启动。
- **Cursor**：加载 `dist/cursor/` 插件（`.cursor-plugin/plugin.json`），输入 `/study-mode` 启动。
- **Codex / Antigravity / OpenCode**：加载 `dist/universal/`（也可通过 `npx skills add junxi-lab/study-stack` 仅装技能，并配合本地克隆运行 `tools/`）。

## 第三步：开始你的第一轮闭环

在你的学习库目录下，直接像正常说话一样下指令：
1. **开新章**：“启动 `/study-mode`：准备学微积分的中值定理，先出 3 分钟微探针，看看我哪些已经会了。”
2. **卡壳了**：“用 `/study-mode`：我老把外接圆半径和内切圆半径搞混，给我做一页带先猜门禁和边界滑块的单点微课。”
3. **学完收尾**：“用 `/study-mode` 收尾：按我今天的真实作答更新 `weakness-ledger.md` 并跑通 `check_vault.py`。”

下一章：[02 — 反假懂四引擎与 0–5 级实证量表](02-anti-fluency-loop.zh-CN.md)
