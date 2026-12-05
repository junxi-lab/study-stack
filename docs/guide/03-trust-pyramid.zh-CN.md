# 03 — 信任金字塔：为什么机检比长规则更管用

借鉴 `@poteto`（Lauren Tan）在 `pstack` 中总结的工程铁律：**AI 反复犯同一个错，不要往提示词里再贴十行加粗警告，而要把约束压进结构与确定性脚本里。**

## 四层防护（越往下越硬、越靠得住）

1. **第一层：单一真源结构（`study.config.json`、`weakness-ledger.md`）**
   - 科目、时间预算、休息日、主攻池上限全放在一份配置文件里，改一处全盘生效。
   - 详细流水只追加进 `<subject>/log.md`，弱项总表严格控字数、控行长。
2. **第二层：报错自带改法的确定性检查（`tools/check_vault.py`、`tools/build_lecture.py`）**
   - AI 把主攻截止日排到了你设定的休息日？`check_vault.py` 直接报错退回并提示怎么改。
   - AI 忘了把 `4/5` 已销号弱项移出活跃表，或者主攻池超了上限？立刻拦截。
   - AI 做讲义时不小心在练习输入框里写了 `placeholder="提示：用勾股定理"`，或者把第 0 步猜选项误放进了独立自测区？`build_lecture.py` 直接拒绝构建。
3. **第三层：自动化单元测试（`tests/`）**
   - 以后每次在真实学习里抓到 AI 新坑，先补 1 个失败单测，再加进校验脚本，保证永远不再复发。
4. **第四层：精简技能文本（`skills/` —— 排在最后）**
   - 平时只有总路由 `/study-mode` 常驻上下文，叶子技能和原则全部按需加载，既省 token 又提高遵循度。

## 上下文瘦身小技巧

查看长台账或 HTML 讲义正文时，用 `tools/read_vault.py` 精准切片，不把整本历史灌进上下文：

```bash
python3 tools/read_vault.py examples/self-learner-vault/weakness-ledger.md --item 2
python3 tools/read_vault.py examples/demo-lecture-right-triangle-circles.html --text
```
