# VIBE · auto-dead-serious

VIBE 是作者个人研发项目组合（112 个项目对象）的**知识与状态层**：有哪些项目、每个项目究竟是什么、为什么存在、实际做到了哪里、现在处于什么状态、为什么停在这里或为什么值得再做。

它不是 Web 仪表盘，不是自动研发系统，不是 Agent 调度器，不是评分或验收系统，也不是一个不断生成 TODO 的项目管理工具。它的价值来自准确的知识、真实的状态和合理的研发决策依据。

| 文件 | 回答什么 | 是否公开 |
|---|---|---|
| [INDEX.md](INDEX.md) | 每个项目的一句话定义、当前状态、处置与停因（**入口**） | 公开（Git 跟踪） |
| `FACT.md` | 每个项目带背景的真实意图、实际做了什么、成果、证据与不确定 | **仅本机**（Git 忽略，不发布；私有归档副本见下） |
| [AGENTS.md](AGENTS.md) | 维护 VIBE 的工作规则与研发哲学 | 公开 |
| [_archive/README.md](_archive/README.md) | 已被取代的旧文档（项目总索引、横向评分、Studio）在哪、为什么不再现行 | 公开（仅说明） |

## 怎么用

1. 想知道「现在该不该管某个项目」→ 看 [INDEX.md](INDEX.md)：状态 + 处置一栏足够。
2. 想知道「这个项目到底是什么、原来想做什么、实际做了什么」→ 看本机 `FACT.md` 对应锚点（INDEX 里点名即链接）。
3. 想改状态 → 只改 `INDEX.md` 中该项目的状态栏，然后跑 `python3 -B _tools/check_index.py --fix`（「按状态看」计数表由项目行自动重算）；想改事实 → 先改 `FACT.md`，再改 `INDEX.md` 的摘要。
4. 规则与哲学 → [AGENTS.md](AGENTS.md)。

目前没有 `Active` 研发项目：VIBE 自身按需维护（`Utility / On Demand`），其余 111 个项目的 `Revisit` / `Pending Development` / `On Hold` 都表示现在不自动开工，接管顺序由作者逐个决定。

## 工作区

VIBE 与各项目仓库各自独立管理版本、依赖、测试与发布。VIBE 不嵌入、不启动、不调度其他项目。

```text
/mnt/d/vibe/auto-dead-serious/ # VIBE（本仓库；含 Git 忽略的 FACT.md 与 _local/）
~/onlybrains, ~/dojo, ...     # 2026-12-31 从 ~/chk 迁来、有后续研发价值的项目（见 INDEX「工作区」节）
/mnt/d/vibe/<project>/        # 既有的其他工作副本（squish、ergon、pelican-lab …），未迁移
~/vibe-private/               # FACT.md 的私有归档（本地 Git，无 remote；另一份在 _local/vibe-private/）
```

```sh
git clone https://github.com/ZisIsNotZis/auto-dead-serious.git
python3 -B _tools/check_index.py          # 覆盖、状态计数自检（--fix：按项目行重算「按状态看」表）
```

其余项目没有本地副本，需要时从各自远端重新 clone。`~/chk`（早期的调查与临时克隆工作区）已在 2026-12-31 整理后删除。

## 私有与公开边界

- `FACT.md` 是**本机私有**文档（含私人项目、历史会话、个人资料与机器细节），被 `.gitignore` 忽略，**不提交、不推送**。克隆公开仓库不会得到它；INDEX 中指向 `FACT.md#…` 的链接只有在本机存在该文件时可点。
- `FACT.md` 不只是一个被忽略的文件：本机私有归档 `~/vibe-private/` 保存它的可恢复副本（本地 Git 仓库，无 remote），另有第二份副本在 VIBE 仓库的 `_local/vibe-private/`（被忽略）。恢复方法与来源清单见该目录的 `README.md`。
- `INDEX.md` 只写可公开的一句话定义、状态与处置；私人项目（H 组）在公开视图里只有名称与中性描述，没有内容。
- 不把内部地址、凭据、公司信息、个人资料或机器专属路径写进任何被跟踪的文件。
- 公开推送需要作者明确授权；本地提交不等于授权发布。

## 许可

本仓库原创材料为 AGPL-3.0-only（[LICENSE](LICENSE)）。各项目保留自己的许可。
