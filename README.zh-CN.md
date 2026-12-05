# StudyStack `v0.2.1`（反假懂 AI 学习操作系统）

**一套让 AI 从“陪你聊到以为自己懂了”变成“靠真实证据帮你真学会”的开源学习技能套件。**

> **核心理念**：AI 让“生成讲解”不再是瓶颈，真正的瓶颈是**验证真掌握**。

[English README](README.md) · [中文使用指南](docs/guide/README.zh-CN.md) · [English Guide](docs/guide/README.md) · [交互精讲 v4 演示页](examples/demo-lecture-right-triangle-circles.html) · [版本记录 (CHANGELOG)](CHANGELOG.md)

---

## 为什么做 StudyStack？

市面上大多数 AI 学习提示词容易踩进两个坑：

1. **讲得越丝滑，越容易制造“听懂错觉”**：看懂一段流畅推导让人感觉学会了，一旦合上 AI 隔天独立做题就卡壳（Deslauriers et al., 2019; Bastani et al., 2024）。
2. **连环苏格拉底追问其实在变相“喂路”**：一句接一句的小提示替学习者把辅助线和思路全指了出来，顺着提示做对并不代表自己会选路。

**StudyStack** 吸收了 Lauren Tan (`@poteto`) `pstack` 的单入口技能架构，把多学科真实学习中验证有效的闭环沉淀为一套通用开源工具：

- **单入口路由（`/study-mode`）+ 零上下文膨胀**：叶子技能和 12 条原子教学原则全部设置 `disable-model-invocation: true`，平时不占系统提示词，触发对应场景才按需加载。
- **剧本逐字抄入待办清单**：进入任务后把剧本步骤原字写入待办，任何跳过必须明写 `skip: <理由>`，杜绝 AI 偷工减料漏掉诊断、制卡或验收。
- **反假懂四引擎**：
  1. **新章 3 分钟微探针（`micro-probe`）**：开新章先拆 3–5 个核心积木，每题 ≤45 秒只问第一步选路 + 1 句反例前提；秒过就跳过基础长讲，卡点精准立账。
  2. **首断步三路分流（`diagnose-work`）**：照片看原始高清裁图、红笔独立加总不凑分；找因果链第一处断点，分流为「必背立即制卡 / 偶发滑脱仅观察 / 系统断点合并或立号」，主攻池硬限流（默认全局 ≤5、单科 ≤2）。
  3. **交互单点微课引擎 v4（`micro-lesson`）**：生成零依赖离线单文件 HTML，内置**第 0 步先猜门禁**、**视觉拆条先于代数**、**边界破坏交互滑块实验**（含打印双态静态图）、**易混左右对比**、**半步渐隐过渡**与**零剧透点阵答题区**，支持中英文界面自动切换。
  4. **双轨 0–5 级实证销号（`study-finish`）**：90 秒首断步闪测最多破冰到 `3/5`；升 `4/5` 销号必须跨日无提示独立通过 ≥2 次，且至少 1 次为完整任务或高阶正向连带（FIRe）。
- **信任金字塔机检工具链（`tools/`）**：纯 Python 标准库零依赖脚本（`init_vault.py`、`check_vault.py`、`read_vault.py`、`build_lecture.py`、`print_lecture.py`、`figlib.py`、`check_svg.py`、`check_cards.py`、`build_board.py`），涵盖建库、台账体检、讲义打包防剧透、一键展开 A4 打印 PDF、矢量图自动避让与体检、多格式记忆卡导出（Anki / CSV / Markdown / 溪语）及离线可视化看板（[示例看板](examples/self-learner-vault/board.html)）。
- **通用双模式开箱即用**：同时支持 **独立自学者（`mode: "self"`）** 与 **K-12 亲子伴学/导师（`mode: "companion"`）**。公开技能与个人学习库彻底分离，零隐私外泄风险。

---

## 5 分钟快速体验

### 1. 直接打开交互精讲 Demo
用任意浏览器直接打开 [`examples/demo-lecture-right-triangle-circles.html`](examples/demo-lecture-right-triangle-circles.html)（完全离线，无需服务器）：
- 第 0 步故意选错一个直觉选项，体验针对性误区纠偏与解锁推导；
- 一步步点开视觉拆条，看 `a + b − c = 2r` 如何在写方程之前先“看穿”；
- 拖动 **∠C 角度滑块**偏离 `90°`，亲眼看清角上正方形变形成风筝、公式瞬间失效的边界。

### 2. 初始化你自己的私有学习库
```bash
# 独立自学者（例如：微积分 + Python 系统，周日休息）
python3 tools/init_vault.py --root ../my-study-vault --mode self \
  --subjects "calculus:Calculus,python-systems:Python Systems" --rest-weekdays 6

# K-12 亲子伴学（例如：数学 + 物理，周五休息）
python3 tools/init_vault.py --root ../family-study-vault --mode companion \
  --subjects "maths:Mathematics,physics:Physics" --rest-weekdays 4

# 跑确定性体检脚本
python3 tools/check_vault.py --root ../my-study-vault
```

### 3. 安装到你的 AI Agent 工具
```bash
git clone https://github.com/junxi-lab/study-stack.git
cd study-stack
npm run build:harnesses
```
构建后在 `dist/` 下自动生成三端**完整自包含**适配包（均打包 `skills/`、`agents/`、`tools/`、`templates/`）：
- `dist/universal/`：适用于 Codex、Antigravity、OpenCode（也可通过 `npx skills add junxi-lab/study-stack` 仅装技能，并配合本地克隆运行 `tools/`）。
- `dist/claude-code/`：适用于 Claude Code 插件（`.claude-plugin/plugin.json`，自动命名空间 `/study-stack:study-mode`）。
- `dist/cursor/`：适用于 Cursor 插件（`.cursor-plugin/plugin.json`）。

---

## 本地运行全部测试

```bash
npm test
```

一次性验证 Python 单元测试（`tests/`）、示例学习库体检（`examples/self-learner-vault/`）以及多端产物零漂移检查（`dist/`）。

---

## 隐私与开源协议

- **严格双仓隔离**：个人试卷照片、成绩单、姓名和学习日志务必保存在你自己的私有学习库目录，切勿提交到公开技能仓。
- **许可证**：[MIT](LICENSE)。
