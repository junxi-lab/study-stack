# StudyStack `v0.3.2`

**帮助学生和自学者高效利用大模型学习的开源技能套件（适用于 Claude Code、Cursor、Codex、Antigravity、腾讯 WorkBuddy）。**

[English README](README.md) · [中文使用指南（3 章）](docs/guide/README.zh-CN.md) · [English Guide](docs/guide/README.md) · [点开试玩：互动讲义样板](examples/demo-lecture-right-triangle-circles.html) · [点开试玩：学习看板样板](examples/self-learner-vault/board.html) · [版本记录](CHANGELOG.md)

**v0.3.2** 补上了批改作业后最容易漏掉的两步：每道错题当场写清错在哪、下一步怎么改（空白题也给起笔思路，不猜学生忘了哪个公式），每次最多挑 1 道最紧迫的题做互动精讲；需要回传订正稿的错题会挂进看板的“待交订正”队列（`track: "correction"`），和隔天换题复测分开记账、互不顶替。旧库和旧日志无需改动即可继续使用。[查看更新记录](CHANGELOG.md) · [查看批改与复测流程](docs/guide/02-anti-fluency-loop.zh-CN.md)

---

## 为什么做这个项目？

你好，我叫**峻溪（Junxi）**，今年 14 岁，是一名中学生，平时同时学多门校内课和国际课程。

过去几个月，我每天都在用大模型辅助学习。刚开始我以为有了推理能力这么强的 AI，哪题不会直接问它，效率肯定马上起飞。但真用起来以后，我接连踩到了好几个大坑：

1. **一听就懂，一做就废（流利度错觉）**：大模型的解析写得太顺了，我看着屏幕连连点头觉得全懂了，结果合上电脑隔天做新题还是下不去笔。后来查论文才知道，认知科学早就测过这个坑：流畅的讲解会抬高主观“听懂感”，撤掉工具后的独立成绩反而掉下来（Deslauriers et al., 2019, *PNAS*；Bastani et al., 2025, *PNAS* 在近千名高中生中的对照实验发现，平时直接用无限制 GPT-4 做题的学生，正式考试撤掉 AI 后成绩反而比不用 AI 的对照组低 17%）。
2. **“苏格拉底式连环提问”其实在变相喂答案**：为了不直接看答案，我装过启发式追问的提示词，但很快发现必须删掉——遇到不会的几何题，AI 一句接一句问我“试试把圆心 O 和切点 D 连起来是什么角？”，表面上没给答案，其实把整道题最难的“第一步怎么选路”替我走完了。顺着提示做出来，上了考场面对空白图照样蒙。
3. **拍照批改爱脑补，错题越攒越多根本学不过来**：把作业照片直接丢进聊天框，AI 常看错正负号，甚至为了凑上卷头总分自己编扣分项；一道大题第 2 步算错连累后面 5 步，它把每一步都当成新毛病长篇大论。没几天弱项就攒了三四十条，看着就喘不过气。
4. **已经会的内容反复讲，画图翻车、练习框泄底**：开新课一上来就是二三十分钟铺垫，里面一半是我早就会的基础，白白挤占晚上的时间；AI 手写的几何 SVG 图经常文字压线、出界；生成的自测题输入框里还带着 `placeholder` 提示。
5. **当晚改对了就以为真会了**：刚看完讲解马上做一道差不多的题，靠短时记忆做对就放过去了，过了两周月考原样再错。
6. **提示词写到 100 多 KB，聊长了 AI 照样忘规矩**：每次踩坑我就往规则文档里补几条警告，越写越厚，结果对话一长，AI 还是会漏做记忆卡、把任务排到周五休息日，或者忘了把已经学会的弱项移走。

为了把这些问题彻底解决，我和爸爸一起打磨底层工程与校验脚本，一边结合最新的学习科学实证研究（Koedinger et al., 2023 *PNAS* 关于每个微技能约需 7 次有效提取；Kestin et al., 2025 *Nature Scientific Reports* 哈佛物理课微步 AI 导师实验；样例教学、动态几何边界实验、误区先验预测与隐式间隔复习 FIRe），一边借鉴 Lauren Tan（[`@poteto`](https://github.com/poteto)）在 `pstack` 与 `brainmaxxing` 里的 Agent 工程思路，在自己每天晚上的学习里一轮轮改流程：

- 开新章先做 **3 分钟看图选路探底**，已经会的基础直接跳过不讲；
- 批改只抓推理链上**第一处出错的步骤**，同时主攻的弱项**硬锁在 5 个以内（单科最多 2 个）**，攻破一个再补下一个；
- 遇到卡壳的题不搞连环暗示，直接生成**一页离线互动讲义**（先在干净原图上猜一步 → 用比例色条看懂关系再写方程 → 亲手拖滑块看条件破坏后公式怎么失效 → 在空白点阵区独立做变式题）；
- **90 秒闪测**只用来隔天快速破冰，真正销号必须**跨不同日期、无提示完整做对**；
- 把 AI 容易忘的规矩写进**零依赖的本地 Python 检查脚本**，违规直接报错打回。

用了这套流程以后，我花在重复听讲和无效刷题上的时间少了很多，学习效率一直在往上走。**StudyStack** 就是从我每天在用的这个项目里提炼出来的通用开源版本——不管你是像我一样自己用大模型学功课、啃硬课的学生和自学者（`self` 模式），还是帮家里孩子拍卷子、打练习单的家长或老师（`companion` 模式），都可以直接装进自己的 AI 工具里用。

---

## 免安装体验：先点开看两件核心产出

克隆或下载仓库后，直接用浏览器双击打开下面两个本地文件（单文件离线运行，不用联网或起服务器）：

1. **[单点互动讲义样板：`examples/demo-lecture-right-triangle-circles.html`](examples/demo-lecture-right-triangle-circles.html)**
   - 在第 0 步故意选一个错的直觉选项，看看它怎么点破误区再解锁第 1 步推导；
   - 点开步骤条，看切线等长关系怎么排成对齐色条，先看懂图形再列代数式；
   - 拖动 **∠C 角度滑块**偏离 `90°`，亲眼看直角处的正方形变形成风筝形、公式 `(a + b − c) / 2` 当场失效。
2. **[离线学习看板样板：`examples/self-learner-vault/board.html`](examples/self-learner-vault/board.html)**
   - 一页看清当前主攻池（上限 5 项）、目标日倒计时、各科 `0–5` 掌握度分布和近期学习记录。

---

## 5 分钟快速上手

> 环境要求：电脑装有 `python3`（3.10+）和 `node`（18+），不需要装任何第三方依赖包。

### 1. 下载并生成多端适配包

```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```

### 2. 在仓库外建一个你自己的私有学习文件夹

把个人学习库建在 `study-stack` 目录外面，既不会泄露自己的成绩和笔记，以后 `git pull` 更新技能也不会碰乱你的记录：

```bash
# 模式 A：自己学（比如微积分 + Python 系统，每周日休息：6 = 周日）
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --subjects "calculus:微积分,python-systems:Python系统" \
  --rest-weekdays 6

# 模式 B：家长伴学 / 老师辅导（比如数学 + 物理，每周五休息：4 = 周五）
python3 tools/init_vault.py \
  --root ../family-study-vault \
  --mode companion \
  --subjects "maths:数学,physics:物理" \
  --rest-weekdays 4
```

### 3. 加载到你的 AI 工具并启动

- **Claude Code**：进入学习文件夹运行 `claude --plugin-dir ../study-stack/dist/claude-code`，聊天输入 **`/study-stack:study-mode`**。
- **Cursor**：加载本地插件 `study-stack/dist/cursor`，打开学习文件夹，聊天输入 **`/study-mode`**。
- **Codex / Antigravity / OpenCode**：执行 `mkdir -p ../my-study-vault/.agents && ln -s "$(pwd)/dist/universal/skills" ../my-study-vault/.agents/skills`，打开学习文件夹，聊天输入 **`/study-mode`**。
- **腾讯 WorkBuddy / CodeBuddy**：`npm run build:harnesses`（或 `npm run pack:workbuddy`）会自动生成单包技能压缩包 `dist/study-stack-workbuddy.zip`，直接在 WorkBuddy 技能管理页点击“上传本地技能”导入（或将 `dist/workbuddy/study-stack/` 复制/软链接到 `~/.workbuddy/skills/` 或 `~/.codebuddy/skills/`）。打开学习文件夹后直接用自然语言调用 **`study-stack`** 技能即可。

详细目录结构说明见 **[第 1 章：5 分钟安装与私有学习库结构](docs/guide/01-quickstart.zh-CN.md)**。

---

## 全套 Skills 详解：每个技能管什么、具体怎么用？

借鉴 `@poteto` 的 `pstack` 架构，StudyStack 平时只让总入口 **`/study-mode`** 常驻上下文（省流量、不把提示词塞爆），其余 10 个专项技能默认静默（`disable-model-invocation: true`），命中任务时才按需加载。

平时你只要在学习文件夹里对 AI 说 **`/study-mode + 你想做的事`**（Claude Code 里写 `/study-stack:study-mode`）：

### 1. 总调度与建库

#### `study-mode` — 总入口与剧本路由
- **功能**：识别你当前要做的事，从 9 套标准剧本（Playbooks）里选定唯一路径，把剧本步骤原字抄进 AI 的待办列表（跳过任何一步都必须注明 `skip: 原因`，防止偷工减料），并在收尾时强制跑通本地检查脚本。如果只是随口查个词或问个小概念，它会自动让路直接回答。
- **怎么用**：所有学习任务都用 `/study-mode` 开头，后面直接说人话就行。

#### `setup-study` — 学习库配置向导
- **功能**：第一次使用或想改科目、改休息日时，问不超过 5 个问题生成 `study.config.json`，调用 `init_vault.py` 建好 `weakness-ledger.md`（弱项总表）、`weakness-archive.md`（历史归档）以及每门课的 `profile.md`、`ledger.md`、`log.md`、`lessons/`，并跑通 `check_vault.py`。
- **怎么用**：
  > `/study-mode` 帮我初始化学习库：自学模式，科目是数学、物理、英语，每天预算 75 分钟，22:00 收工，周五休息，记忆卡用溪语记忆卡格式。

---

### 2. 日常学习核心技能

#### `micro-probe` — 新章 3 分钟看图选路探底
- **功能**：开新课前不做半小时摸底卷，也不从零听长课。把新章拆成 3–5 个核心积木，每题给干净原图、限时 ≤45 秒，只问**第一步选什么关系 + 改哪个条件公式会失效**（如果涉及全英文学科如 IGCSE/AP，先出术语卡过完词义再测；双轨重叠科目按 `A 已覆盖 / B 补差集 / C 全新` 分级）。探底秒过的部分直接跳过基础课，只给卡住的地方排微课。课程覆盖不能作为免讲依据。
- **怎么用**：
  > `/study-mode` 下周学校要讲《圆与切线长定理》，先给我出 3 分钟探底题，看看哪些基础我已经会了。

#### `new-lesson` — 从零学新课与跨日续课

先摸底，再按缺口示范、让学生补完例题，最后合书讲清条件。下一次学习时先回忆，再打乱题型独立作答。现场上课会等学生回答。家长备课可以分开拿到学生任务和核对要点。

> `/study-mode` 从零教我力矩。今天有 20 分钟，明天休息。下次从上次停下的地方继续。

> `/study-mode` 今天还有 20 分钟，按到期复测和主攻池安排，先别出题。

#### `diagnose-work` — 高清读图核验与“首断步”三路分流
- **功能**：批改做完的练习或手写试卷照片。对照片强制核对原始高清裁图、逐题抄录可见笔迹、红笔扣分独立加总（不凑卷头分，看不清的字标 `待核` 不瞎判错）。顺着推理链找**第一处出错步骤（First Break）**（后面受前步错数牵连的步骤标“受阻未测”不重复记账），分三路处理：
  1. 漏记定义、公式适用条件或生词 → 当场调用 `memory-cards` 做卡；
  2. 平时稳对、只在题末偶发抄丢负号 → 记进 `log.md` 留观，不开弱项号；
  3. 概念混淆或不会选路 → 合并或新增到 `weakness-ledger.md`，把当前主攻池锁在上限内（默认全局 ≤5、单科 ≤2）。每道扣分错题仍会当场给出简明可订正讲解（每次最多 1 题的上限只管完整互动讲义），实质错题和空白题同时挂入看板“待交订正”队列（`track: "correction"`），不替代隔天换题复测。同时扫描同卷独立做对的综合大题，给高阶连带通过记次（FIRe）。
- **怎么用**：
  > `/study-mode` 批改这张物理周测照片 `physics/2026-12-06-quiz.jpg`，找第一处错步并更新弱项表和记忆卡。

#### `micro-lesson` — 5–10 分钟单点离线互动讲义（`lecture-v4`）
- **功能**：遇到不会做的题或诊断出卡点时，不用连环追问套话，直接生成单文件离线 HTML 讲义（双击即用，支持浅/深色和中英文界面）：
  1. **第 0 步先猜门禁**：干净原图配 2–3 个直觉选项，选完看误区纠偏才解锁第 1 步；
  2. **视觉拆条先于代数**：用按比例对齐的色条先把数量关系看明白，再写方程；
  3. **边界破坏滑块实验**：亲手拖动条件滑块观察结论何时失效（内置打印用双态静态图）；
  4. **半步填空 + 1–2 道零剧透变式题**：空白点阵作答区、独立题另附教师答案，经 `build_lecture.py` 自动防剧透检查。
- **怎么用**：
  > `/study-mode` 我总是分不清直角三角形外接圆半径和内切圆半径怎么求，给我做一页互动讲义。

#### `drill-and-verify` — 90 秒破冰闪测、15 分钟口袋纸与完整终审卷
- **功能**：把“快速破冰”和“完整终审”分开出题：① **90 秒首断步闪测**（3 题共 5 分钟，只画辅助线、写核心关系式，省掉末步算术，帮选路类弱项从 `1/5` 破冰到 `3/5`）；② **15 分钟半页口袋纸**（适合白天在校碎片时间做，带“未翻书/未问人/未打断”自报框，没做完顺延不追债）；③ **完整终审卷**（用于冲 `4/5` 销号，以及计算化简、有效数字、证明顺序等禁入闪测的弱项）。支持调用 `print_lecture.py` 转成题答分离的 A4 PDF。
- **怎么用**：
  > `/study-mode` 从我当前主攻池里挑适合破冰的几何弱项，出一份明天用的 5 分钟（3 道 90 秒）首步闪测单。

---

### 3. 记忆巩固与独立审稿

#### `memory-cards` — 原子记忆卡生成与多格式转换
- **功能**：坚持“先学懂再背卡、一卡一考点、题面脱离上下文也能看懂、公式必带适用条件”，写完自动跑 `check_cards.py` 检查未闭合 `:::`、未配对 `$`、过长答案或“见上图”这类废话，支持导出为 **Anki TSV**、**CSV**、**Markdown** 或 **溪语记忆卡（`inkbrook`，兼容 `xiyu`）**。
- **怎么用**：
  > `/study-mode` 把今天学的电磁感应方向判别条件做成记忆卡，检查后导出成 Anki TSV。

**溪语记忆卡 MCP 管理** · 可以直接说「查一下物理哪些卡还没导入」，再指定「只导入光学这批」。[管理流程](skills/study-mode/playbooks/card-management.md)支持宿主原生 MCP 或已授权的 Codex CLI。已配置的服务可用 `codex mcp login junjingxiyu` 登录。运行 `python3 tools/card_mcp.py --subject 物理 光学.md` 只读核对，只有加上 `--apply` 才会写入。可用 `--server` 指定其他兼容连接。

**日常学情** · 在学习库 `study.config.json` 的 `flashcards` 内加入 `"learning": {"enabled": true, "server": "junjingxiyu", "minutes_per_subject": 5, "subjects": {"maths": "数学"}}`。学科目录名对应云端学科名或 ID，未配置时按本地学科全名匹配。命令行使用已授权学习读取的 Codex CLI。

运行 `python3 tools/card_learning.py --root 学习库路径` 核对近七天，加 `--finish` 获取收尾摘要。`lesson_plan.py` 为今天及以前到期的在复习卡按科预留时间，和其他任务共用预算。分钟数设为 0 只分析，传 `--offline` 跳过联网。仅有分组数据、查询历史日期、同步异常或读取不完整时不自动排卡。自评不能改变掌握等级。

#### `review-material` — 机检 + 真实渲染截图 + 独立只读审稿
- **功能**：不让 AI 自己写完自己夸，也不允许拿同弱项号下的旧例题页顶替新错卷或复发主入口。先跑通 `build_lecture.py --check [--source-date YYYY-MM-DD]`（拦截剧透与旧页顶替 `STALE_LESSON_LINK`）、`check_svg.py`、`check_cards.py`，再截取桌面浅/深色（`1280px`）与手机端（`390px`）真实渲染画面（PDF 则逐页转图核对），最后派独立只读代理 `agents/study-reviewer.md` 核查**原题与子卡点对齐**、可读性、学科准确度、有无泄底和图文一致，分别给出成品判定（`SHIP / REVISE / REWRITE`）与任务完整度判定。
- **怎么用**：制作讲义和练习卷的剧本会自动调用；也可以单独跑：
  > `/study-mode` 按 `review-material` 对 `maths/lessons/tangent-radius.html` 做完整截图和独立审稿。

---

### 4. 收尾销号与系统进化

#### `study-finish` — 0–5 级实证销号与离线看板刷新
- **功能**：每次学完收尾时，严格按无提示实测结果更新 `weakness-ledger.md` 的 `0–5` 等级（听完课当天做对封顶 `2/5`；隔天闪测做对记 `3/5`；跨 2 个不同日期无提示过 ≥2 次且至少 1 次是完整题才升 `4/5` 并移进已销号表；14 天后回抽稳对升 `5/5`）。接着自动跑 `check_vault.py` 体检、用 `build_board.py` 刷新离线 `board.html` 看板，给出清楚的四段式收尾回执。
- **怎么用**：
  > `/study-mode` 今天学完了：数学 #2 完整变式题我独立全做对了，物理 #5 还差边界条件没答上来。帮我收尾记账并刷新看板。

#### 复测和收尾

在 `study.config.json` 中加入 `"planning":{"start":"2026-12-27","require_handoff_from":"2026-12-27"}`，日期换成自己的启用日。前者开始核对主攻、定日验收和归档满 14 天回查，后者要求每条新日志有同日证据锚点和对应的 `@lesson`。切换前先补登仍然开放的复测，并为旧课程记录补齐编号和证据。

1. 按[收尾技能](skills/study-finish/SKILL.md)准备 JSON 数组，送给 `python3 tools/record_lesson.py --root VAULT --subject SLUG --date YYYY-MM-DD` 的标准输入。检查预览，确认后加 `--apply`。
2. `python3 tools/lesson_plan.py --root VAULT` 按编号合并，显示今天、顺延、待回收及冲突。排程不修改等级。
3. `python3 tools/build_board.py --root VAULT --finish` 校验后输出同一份计划与看板，默认今日余时为零。加 `--minutes N` 指定余时，`--offline` 只读本地。集成其他看板时加 `--bundle` 取得计划、日程片段和完整 HTML，不写文件。

#### `study-correct` — 信任金字塔自纠与台账定期清理
- **功能**：参考 `@poteto` 的 `/correct` 和 `brainmaxxing` 的 `/ruminate` + `/meditate`。每次发现 AI 又犯老毛病（比如排期踩休息日、卡片格式写错），按“数据结构 → Python 检查脚本 → 回归单测 → 网页模板 → 最后才是文字规则”的顺序把漏洞堵死；每周/每月定期扫描 `log.md` 里卡在 `1/5` 超过两周的隐性盲区、归档旧销号项、清理过期快照。
- **怎么用**：
  > `/study-mode` 做一次每周维护：归档已销号条目、清理过期快照，再查查最近两周日志里有没有反复卡住的地方。

---

## 9 套自动剧本（Playbooks）与本地工具（Tools）

输入 `/study-mode` 后，总入口会自动匹配下面 9 套剧本之一，并调用 `tools/` 里的零依赖 Python 脚本把关：

| 你的场景 | 自动匹配的剧本 (`skills/study-mode/playbooks/`) | 串联的核心技能与检查脚本 |
|---|---|---|
| 查询或导入溪语记忆卡 | `card-management.md` | `memory-cards` → `card_mcp.py` |
| 开新章节或新模块 | `new-topic.md` | `new-lesson` → `micro-probe` → `micro-lesson` → `drill-and-verify` |
| 批改作业、试卷照片或错题 | `diagnose-work.md` | `diagnose-work` → `memory-cards` → `micro-lesson` → `study-finish` |
| 某道题卡住或概念混淆 | `explain-concept.md` | `micro-lesson` → `review-material`（`check_svg.py` + 独立审稿） |
| 出 90 秒闪测或周日批量口袋纸 | `flash-and-pocket.md` | `drill-and-verify` → `review-material` → `print_lecture.py` |
| 对 `3/5` 临门项做 `4/5` 终审 | `mastery-graduation.md` | `drill-and-verify` → `diagnose-work` → `study-finish` |
| 结束当天学习、更新台账与看板 | `finish-session.md` | `study-finish` → `check_vault.py` → `build_board.py` |
| 每周复盘、归档与加固脚本规则 | `weekly-hygiene.md` | `study-finish` → `study-correct` → `npm test` |
| 为新学科编写图元与适配包 | `author-subject-pack.md` | `micro-lesson`（`figlib.py`）→ `memory-cards` → `review-material` |

脚本命令速查与常见问题见 **[第 3 章：信任金字塔与本地检查脚本速查](docs/guide/03-trust-pyramid.zh-CN.md)**。

---

## 语言支持、隐私边界与自检

- **中英双语支持**：日常对话、互动 HTML 讲义（`lang="zh-CN"` / `lang="en"` 自动切换按钮语言）、离线看板 `board.html`、记忆卡（Anki TSV / CSV / Markdown / 溪语记忆卡 `::` 与 `:::`）及台账表头均原生支持中英双语。`init_vault.py --language zh-CN`（或在 `study.config.json` 中设 `"language": "zh-CN"`）会直接生成中文二级标题与中文表头（如 `## 当前主攻池`、`| 编号 | 要会的动作 | 当前等级 | 最新证据与真源 | 下次怎么验 |`、`待定位`、`主攻1`、`并入 #NN`）；`check_vault.py` 与 `build_board.py` 同时兼容英文与中文表头。台账文件名保留标准英文（如 `weakness-ledger.md`、`profile.md`）以便跨平台脚本零配置定位。
- **个人数据隔离**：请把自己的试卷照片、分数和日常记录放在 `study-stack` 之外的私有学习文件夹或私有仓库中，不要提交到公开仓库。
- **本地运行全套测试**：执行 `npm test`（含 Python 单元测试、样板库校验与覆盖 `universal` / `claude-code` / `cursor` / `workbuddy` 四端打包文件的链接检查）。
- **致谢与开源协议**：技能路由与脚本校验架构深受 Lauren Tan（[`@poteto`](https://github.com/poteto)）的 `pstack` 与 `brainmaxxing` 启发。采用 [MIT](LICENSE) 协议开源。
