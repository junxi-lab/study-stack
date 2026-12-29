# StudyStack 中文使用指南

这套指南配合主说明页，把 **StudyStack** 从安装建库、11 个技能与 12 条原则的日常配合，到本地 Python 检查脚本的用法讲清楚。无论你是像我一样自己用大模型学多门课，还是有家长或老师配合拍卷、打印做伴学，按这三章走就能顺畅跑起来。

[English Guide Index (README.md)](README.md) · [返回中文主说明 (../../README.zh-CN.md)](../../README.zh-CN.md)

## 目录

1. **[第 1 章：5 分钟安装与私有学习库结构](01-quickstart.zh-CN.md)**
   - 公开技能仓与个人学习文件夹如何分开放置；
   - `init_vault.py` 生成的每个文件（`study.config.json`、`weakness-ledger.md`、`profile.md`、`ledger.md`、`log.md`、`lessons/`）各管什么；
   - Claude Code、Cursor、Codex、Antigravity 与腾讯 WorkBuddy 的具体加载命令与第一次对话示例。
2. **[第 2 章：从一晚真实学习看 Skills 如何配合（附 0–5 分量表与 12 条原则）](02-anti-fluency-loop.zh-CN.md)**
   - 按“开新章探底 → 拍作业找第一处错步 → 单页互动微课 → 90 秒闪测破冰与跨日完整题销号”串联全流程；
   - `0/5` 到 `5/5` 各档分数的判定依据与真实案例；
   - 12 条教学与证据原则（`principle-*`）速查表。
3. **[第 3 章：信任金字塔与本地检查脚本速查](03-trust-pyramid.zh-CN.md)**
   - 为什么我们在踩过“100KB 提示词照样忘规矩”的坑后，把约束写进零依赖 Python 检查脚本；
   - `tools/` 全部本地脚本的用途与常用命令（含 `@lesson` 批量复测登记、`--finish` 一体化收尾与看板刷新、溪语记忆卡 MCP 核对与学情分析、多格式记忆卡导出、A4 PDF 打印）；
   - 中文学习记录与溪语记忆卡使用问答。
