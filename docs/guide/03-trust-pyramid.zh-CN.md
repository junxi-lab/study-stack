# 第 3 章：信任金字塔与本地检查脚本速查

在我同时推进多门课的过程中，项目里的规则文档一度写到了上百 KB——但只要对话变长，AI 还是会偶尔把截止日期排到周五休息日、在练习输入框里留下 `placeholder` 提示，或者忘了把已达 `4/5` 的条目移出活跃表。

借鉴 Lauren Tan（[`@poteto`](https://github.com/poteto)）在 `pstack` 中总结的“信任金字塔”（*Encode lessons in structure*），我不再靠把提示词写得更厚来管模型，而是把硬规矩下沉进零依赖的本地 Python 检查脚本。AI 一旦违规，脚本会直接返回非零状态码并打印第几行该怎么改，修好后才能完成收尾。

---

## 1. `tools/` 本地脚本速查

所有脚本仅依赖 Python 标准库。日常跑 `/study-mode` 时由 AI 自动调用；建库、批量登记复测、排当天计划、核对导入溪语记忆卡、导出卡片或打印纸质讲义时，你也可以直接运行：

| 脚本名 | 调用时机 | 用途与常用命令 |
|---|---|---|
| `init_vault.py` | 建库时运行 1 次 | 创建私有学习文件夹（`study.config.json`、`weakness-ledger.md`、各科 `profile.md / ledger.md / log.md / lessons/`），默认不覆盖已有文件。 |
| `check_vault.py` | AI 每次改台账后自动运行 | 校验全库：主攻池上限（总计 ≤5、单科 ≤2）、目标日避开休息日、`4/5` 项及时移出活跃表、`profile.md` 快照不超 14 天，以及可选的 `planning` 窗口规则（主攻/定日/14 天回查、同日证据锚点与 `@lesson` 交接）。<br>`python3 tools/check_vault.py --root ../my-study-vault` |
| `record_lesson.py` 与 `lesson_records.py` | 课后或收尾登记复测时 | 校验并将 `@lesson` JSON 交接数组（含跨日复测与并行的 `track: "correction"` 待交订正）批量写入 `<subject>/log.md` 的同日锚点下；默认只预览，确认后加 `--apply` 落盘。<br>`python3 tools/record_lesson.py --root ../my-study-vault --subject maths --date YYYY-MM-DD --apply` |
| `lesson_plan.py`、`lesson_policy.py` 与 `plan_view.py` | 安排当天任务或续课 | 只读按编号合并 `@lesson` 复测、待交订正、主攻池与（若已开启的）溪语到期记忆卡预算，输出今日队列、顺延日期、待交订正、待回收项与截止冲突。<br>`python3 tools/lesson_plan.py --root ../my-study-vault --minutes 20 [--subject maths] [--offline]` |
| `build_board.py` | AI 收尾时自动运行 | 生成单文件离线进度看板 `board.html`。加 `--finish` 在同一次运行中完成全库校验、排程与看板刷新（默认今日余时为 `0`，支持 `--minutes N`、`--offline` 与自定义看板用的 `--bundle`）。<br>`python3 tools/build_board.py --root ../my-study-vault --finish` |
| `read_vault.py` | AI 查阅记录时自动运行 | 按弱项编号（`--item 2`）、章节标题（`--section`）或讲义纯文本（`--text`）精准读取片段，防止几万字历史撑爆上下文。 |
| `build_lecture.py` | AI 制作讲义时自动运行 | 将 `.src.html` 组装成单文件离线 `.html`，并拦截练习框 `placeholder` 剧透、独立自测区混入预测按钮、内嵌独立题答案、漏写 `.lab-print-pair` 打印双态图，以及讲义日期早于新错卷 `--source-date` 的旧页顶替（`STALE_LESSON_LINK`）。<br>`python3 tools/build_lecture.py --check [--source-date YYYY-MM-DD] lesson.html` |
| `print_lecture.py` | 需要纸质讲义时运行 | 调用本机 Chrome/Chromium 将互动讲义展开排成干净的 A4 PDF，并仅将带练步骤的反馈移到末页。独立题答案另存。<br>`python3 tools/print_lecture.py lesson.html` |
| `figlib.py` 与 `_svg_geom.py` | AI 画几何图时调用 | 用精确几何坐标生成带分步显隐属性（`data-steps`）的 SVG 图，并自动计算文字标签避让位置。 |
| `check_svg.py` | AI 生成含 SVG 页面后自动运行 | 分步检查 SVG 中是否存在文字重叠、压线、超出 `viewBox` 裁切或禁用的 `transform` 属性。<br>`python3 tools/check_svg.py lesson.html` |
| `check_cards.py` | AI 生成记忆卡后自动运行 / 手动导出 | 检查记忆卡是否漏写反面、公式 `$` 是否闭合、题面是否含有“见上图”等依赖上下文的废话，并支持导出为 Anki TSV / CSV / Markdown / 溪语格式。 |
| `card_learning.py` | 可选日常学情核对 / 收尾 | 通过已授权的 MCP / Codex CLI 只读查询溪语近七天复习记录，加 `--finish` 输出紧凑回执（自评不改变掌握等级）。<br>`python3 tools/card_learning.py --root ../my-study-vault [--subject maths] [--finish]` |
| `card_mcp.py` | 按需核对或导入溪语记忆卡 | 只读盘点云端卡片并做全文比对；只有显式传入 `--apply` 才写入，并保留操作回执与回读校验。<br>`python3 tools/card_mcp.py --subject 物理 光学.md` |

---

## 2. 记忆卡检查与多格式导出（Anki / CSV / Markdown / 溪语记忆卡）

```bash
# 1. 检查记忆卡文件（默认自动识别标准格式与溪语记忆卡格式）
python3 tools/check_cards.py check ../my-study-vault/calculus/cards.md

# 2. 按溪语记忆卡严格规则检查记忆卡（兼容 --dialect xiyu）
python3 tools/check_cards.py check --dialect inkbrook ../my-study-vault/maths/cards.md

# 3. 导出为 Anki TSV（也可改为 csv / markdown / inkbrook）
python3 tools/check_cards.py export ../my-study-vault/calculus/cards.md \
  --format anki-tsv -o ../my-study-vault/calculus/cards.tsv
```

开启 `--dialect inkbrook`（或兼容别名 `xiyu`）时，脚本会针对溪语记忆卡常见格式坑做专门拦截：
- 单行双面卡必须带列表前缀（如 `- 正面问题 :: 背面答案`）；
- 多行 `:::` 卡通过第一个空行分隔正反面，内部不单独写 `::` 行；
- 拦截无空格的 `#标签` 行，以及紧贴 `:::` 缺少空行的 `# 标题` 行。

---

## 3. 常见问题

### Q1：学习笔记、讲义、台账表头和看板全用中文可以吗？
可以。日常对话、互动 HTML 讲义（`lang="zh-CN"` 时界面按钮自动显示中文）、离线看板 `board.html`、记忆卡以及 `weakness-ledger.md` / `profile.md` 的二级标题和表格表头都已原生支持中文。

建库时加上 `--language zh-CN`（或在 `study.config.json` 中写 `"language": "zh-CN"`），`init_vault.py` 会直接生成中文标题与中文表头（如 `## 当前主攻池`、`| 顺位 | 科目 | 弱项 | 当前等级 | 下一步与嵌入渠道 | 目标日期 |`、`| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |`、`待定位`、`主攻1`、`并入 #NN`）。`check_vault.py` 和 `build_board.py` 同时识别英文与中文表头；文件名保留标准英文（`weakness-ledger.md`、`profile.md`）以确保跨平台脚本稳定定位。

### Q2：如果发现 AI 在某个新地方反复出错，怎么永久防住？
直接调用 `study-correct` 闭环：
> `/study-mode` 做一次每周维护（`weekly-hygiene`）：AI 最近反复出现【某个问题】，请按 `study-correct` 先写回归单测，再把它加进对应的 Python 检查脚本里。

---

返回：[中文使用指南目录](README.zh-CN.md) · [中文主说明首页](../../README.zh-CN.md)
