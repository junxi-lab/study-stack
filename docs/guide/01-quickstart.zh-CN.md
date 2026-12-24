# 第 1 章：5 分钟安装与私有学习库结构

StudyStack 的工具仓库与个人学习文件夹需要分开放置，建议在工作目录下并排建立两个文件夹：

```text
工作目录/
├── study-stack/          # 公开工具仓（技能、网页模板和 Python 脚本，可随时 git pull 更新）
└── my-study-vault/       # 私有学习文件夹（个人配置、弱项表、讲义和作业照片）
```

分开放置既能避免把个人成绩或作业照片误提交到公开仓库，更新 `study-stack` 时也不会改动个人学习记录。

---

## 第 1 步：下载并生成各端适配包

确认本机已安装 `python3`（3.10+）和 `node`（18+），在终端执行：

```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```

终端输出 `OK  generated StudyStack ...` 和 `OK  packed ...` 后，`dist/` 下的四个自包含适配目录（`universal`、`claude-code`、`cursor`、`workbuddy`）以及 `dist/study-stack-workbuddy.zip` 即同步构建完成。

---

## 第 2 步：创建私有学习文件夹

初始化前先选择模式：
- **`--mode self`（自学）**：像我平时自己学功课，或者大学生、工程师备考进修，选这个模式；AI 直接与学习者本人对话和出题。
- **`--mode companion`（伴学 / 辅导）**：如果有家长帮忙拍卷子、打印练习单，或者老师辅导学生，选这个模式；AI 会把给大人看的错因台账与给学生做的无剧透讲义/练习卷分开，批改作业照片时核对原图细节并独立加总红笔分数。

在 `study-stack` 目录下执行建库命令（也可以进去后让 `setup-study` 技能引导创建）：

```bash
# 例 1：自学微积分和 Python，每周日休息（6 = 周日），生成中文表头与中文看板
python3 tools/init_vault.py \
  --root ../my-study-vault \
  --mode self \
  --language zh-CN \
  --subjects "calculus:微积分,python-systems:Python系统" \
  --rest-weekdays 6

# 例 2：家长伴学数学和物理，每周五晚上休息（4 = 周五），生成中文表头与中文看板
python3 tools/init_vault.py \
  --root ../family-study-vault \
  --mode companion \
  --language zh-CN \
  --subjects "maths:数学,physics:物理" \
  --rest-weekdays 4
```

*（星期编码：`0`=周一，`1`=周二，`2`=周三，`3`=周四，`4`=周五，`5`=周六，`6`=周日。多个休息日用逗号分隔，例如 `--rest-weekdays "5,6"`。）*

生成的私有学习文件夹结构如下：

```text
my-study-vault/
├── study.config.json       # 学习配置（模式、每日时长、最晚收工时间、休息日、科目列表、主攻池上限）
├── weakness-ledger.md      # 全科弱项总表（当前主攻池 + 各科活跃弱项 + 已销号或已并号表）
├── weakness-archive.md     # 历史归档表（弱项总表接近字数上限时，将旧的已销号项移入此处）
├── calculus/
│   ├── profile.md          # 单科画像（目标、近期学情快照、当前待办）
│   ├── ledger.md           # 单科工作台账（本章探底记录、待排复测队列）
│   ├── log.md              # 单科原始日志（只追加不改写，按日期记录每次作答与批改证据）
│   └── lessons/            # 存放生成的单文件离线互动讲义 (.html)
└── python-systems/
    ├── profile.md
    ├── ledger.md
    ├── log.md
    └── lessons/
```

运行校验脚本确认新建目录合规（输出 `OK` 即可）：

```bash
python3 tools/check_vault.py --root ../my-study-vault
```

---

## 第 3 步：加载到 AI 工具

按你使用的工具选择对应加载方式：

### 方式 A：Claude Code
进入私有学习文件夹，启动时通过 `--plugin-dir` 指定 `dist/claude-code`：

```bash
cd ../my-study-vault
claude --plugin-dir ../study-stack/dist/claude-code
```

Claude Code 会自动为插件加上命名空间，在聊天框输入 **`/study-stack:study-mode`** 调用。

### 方式 B：Cursor
将 `study-stack/dist/cursor` 作为本地插件加载（内含 `.cursor-plugin/plugin.json`、技能、脚本和模板），在 `my-study-vault` 工作区打开聊天框，输入 **`/study-mode`** 调用。

### 方式 C：Codex / Antigravity / OpenCode
将 `dist/universal/skills/` 软链接到学习文件夹下的 `.agents/skills/`（或你的全局技能目录）：

```bash
mkdir -p ../my-study-vault/.agents
ln -s "$(pwd)/dist/universal/skills" ../my-study-vault/.agents/skills
```

用 Codex 或 Antigravity 打开 `my-study-vault`，聊天开头输入 **`/study-mode`** 即可。

### 方式 D：腾讯 WorkBuddy / CodeBuddy（单包自包含技能）
WorkBuddy 桌面端最适合导入标准单技能包（`SKILL.md` + `scripts/` + `references/` + `assets/`）：所有剧本、子技能、模板和零依赖 Python 脚本都收在同一个 `study-stack/` 技能文件夹里，平时只占 1 个入口技能的上下文，也不依赖外部仓库路径。

1. **界面一键上传 ZIP（最适合发给不懂命令行的同学或家长直接导入）**：
   第 1 步执行 `npm run build:harnesses` 时已经同步生成了 `dist/study-stack-workbuddy.zip`（也可以单独运行 `npm run pack:workbuddy` 重新打包）。把这个 `.zip` 直接交给使用方，对方无需碰命令行，在 WorkBuddy 左侧打开“技能 / 专家·技能·连接器”管理页，点“添加技能 / 上传本地技能”选中导入即可。如果某个客户端版本要求 ZIP 根目录直接放 `SKILL.md`（不套外层 `study-stack/` 文件夹），可加 `--flat` 参数打包：`python3 scripts/pack_workbuddy.py --flat`。
2. **本地技能目录安装**：
   将 `dist/workbuddy/study-stack/` 直接复制或软链接到 WorkBuddy / CodeBuddy 的全局或项目技能目录（如 `~/.workbuddy/skills/study-stack`、`~/.codebuddy/skills/study-stack` 或 `<my-study-vault>/.codebuddy/skills/study-stack`）。

在 WorkBuddy 中打开你的 `my-study-vault` 文件夹，直接用自然语言调用 **`study-stack`** 技能即可（例如：“用 study-stack 技能帮我批改这张数学作业照片”或“用 study-stack 给圆与切线长出 3 分钟探底题”）。所有校验脚本（`<skill-dir>/scripts/*.py`）与讲义模板（`assets/templates/`）都会自动从技能包内部定位运行。

在多技能客户端（Claude Code、Cursor、Codex、Antigravity）中，日常只有总入口 `study-mode` 会出现在斜杠菜单中，其余 10 个子技能与 12 条原则按需读取，脚本从 `dist/<对应端>/tools/` 或本地 `study-stack/tools/` 调用；在 WorkBuddy 中则只注册 `study-stack` 这 1 个单包技能，按需从包内 `references/` 与 `<skill-dir>/scripts/` 加载。

---

## 第 4 步：跑通第一次真实对话

在 `my-study-vault` 目录中发任意一条任务试试*（在 WorkBuddy 中，把开头的 `/study-mode` 换成自然语言“用 study-stack 技能……”即可）*：

1. **开新课探底（触发 `new-topic` 剧本 → `micro-probe`）**
   > `/study-mode` 我今天准备开始学拉格朗日中值定理，先出 3 分钟探底题，看看哪些基础不用重讲。
2. **卡点精讲（触发 `explain-concept` 剧本 → `micro-lesson` + `review-material`）**
   > `/study-mode` 我分不清直角三角形的外接圆半径和内切圆半径，做一页带第 0 步预测和角度滑块的互动讲义。
3. **收尾记账（触发 `finish-session` 剧本 → `study-finish`）**
   > `/study-mode` 按我今天无提示独立做对的结果更新 `weakness-ledger.md`，运行检查脚本并生成 `board.html` 看板。

发出消息后，AI 会按以下顺序执行：
1. 将匹配剧本的编号步骤逐字抄入任务清单；若某一步不适用，必须标明 `skip: 原因`，不能悄无声息漏掉步骤。
2. 生成 `.html` 互动讲义或 `.md` 记忆卡，调用 `build_lecture.py`、`check_svg.py`、`check_cards.py` 检查并做独立审稿。
3. 收尾时更新弱项表，运行 `check_vault.py` 和 `build_board.py`，最后分别列出：等级变动、已交付材料、待隔天验证项和下次头号任务。

下一章：[第 2 章：从一晚真实学习看 Skills 如何配合](02-anti-fluency-loop.zh-CN.md)
