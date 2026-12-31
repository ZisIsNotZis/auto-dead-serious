# 历史资料 · 被取代的 VIBE（2026-08-31 → 2026-12-31）

2026-12-31 VIBE 重整之后，现行文档只有四个：[README.md](../README.md)、[INDEX.md](../INDEX.md)、[AGENTS.md](../AGENTS.md) 与 [FACT.md](../FACT.md)。此前版本里的下列内容**不再是现行知识**，但保留在 Git 历史中供查阅。

## 被取代的内容

| 旧路径 | 曾是什么 | 为什么不再现行 |
|---|---|---|
| `PROJECTS.md` | 项目总索引：按「已验收完成 / 已验收阶段成果 / 未达标阶段成果 / 历史归档 / 上游派生」分类，每项带固定提交与验收证据 | 状态来自 2026-11 至 12 由 Agent（praxis2）执行的验收与结案记录，衡量口径是 Agent 自定 AC 与测试，不是带背景的真实目标；已被 [INDEX.md](../INDEX.md) 的状态与处置取代 |
| `_docs/PROJECTS-DETAIL.md` | 各项目固定版本、可复算证据与限制的详细记录 | 同上；有价值的事实已并入 `FACT.md` |
| `_docs/result/`、`_docs/method/`、`_docs/product/`、`_docs/plan/`、`_scripts/`、`_tests/` | 对 70 个项目的横向评分（`catalogue-redesign/assessments.json` 等，9 个 0–10 序数判断折 4 轴 + gate）、方法学、计划、生成脚本与测试 | 评分是 2026-10 的一次性序数估计（52/70 仍是首轮估计），不是状态也不是当前价值判断；VIBE 不再评分 |
| `_dashboard/` | VIBE Studio：本机只读浏览页（`127.0.0.1:18765`）与本机留言 | VIBE 不是 Web Dashboard 产品；Studio 停用 |
| `HANDOFF.md`、`WORKSPACE.md`、`CONTRIBUTING.md`、`README.zh-CN.md` | 接手入口（独立项目交接列表）、工作区与生命周期、贡献说明、英文 README 的中文版 | 内容已并入新的 README / INDEX / AGENTS；其余为旧身份（总索引 + Studio）而写 |
| `_tools/scope.py`、`_tools/workflows/`、`.githooks/` | 旧索引的 gitlink / 链接检查、policy workflow 文件、pre-commit hook | 旧的防 gitlink 检查与 policy 工作流随总索引与政策线退役 |

## 怎么取回

旧文件全部保留在提交 `2182f32`（2026-12-31 11:25 +0800，`Link independent project handoffs and verify Studio without private fixtures`）及其之前的历史里，不在当前工作树中。例如：

```sh
git show 2182f32:PROJECTS.md | less
git show 2182f32:_docs/result/catalogue-redesign/README.md | less        # 历史横评画廊
git show 2182f32:_docs/result/catalogue-redesign/assessments.json | head
git ls-tree -r --name-only 2182f32 | grep -E '^(_docs|_dashboard|_scripts|_tests)/'
git archive 2182f32 _docs _dashboard | tar -x -C /tmp/vibe-old        # 需要整棵旧目录时
```

调查与恢复阶段的私人材料（`_local/`、私有归档）从未进入 Git，也不属于本仓库的知识资产；VIBE 的有效知识全部在 `INDEX.md` 与 `FACT.md` 里。

## 使用历史资料时

- 旧分类（已验收完成、未达标、PASS / FAIL / REVIEW 一类）与 0–10 分数都**不是**当前状态或当前价值判断；不要用它们覆盖 [INDEX.md](../INDEX.md)。
- 旧 `PROJECTS.md` 里的固定提交、验收命令与证据仍是有用的事实线索，需要核对某个交付版本时可以用。
