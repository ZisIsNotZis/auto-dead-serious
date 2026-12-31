# VIBE · auto-dead-serious

VIBE 是作者个人研发项目组合（112 个项目对象）的**知识与状态层**：有哪些项目、每个项目究竟是什么、为什么存在、实际做到了哪里、现在处于什么状态、为什么停在这里或为什么值得再做。

它不是 Web 仪表盘，不是自动研发系统，不是 Agent 调度器，不是评分或验收系统，也不是一个不断生成 TODO 的项目管理工具。它的价值来自准确的知识、真实的状态和合理的研发决策依据。

| 文件 | 回答什么 | 是否公开 |
|---|---|---|
| [INDEX.md](INDEX.md) | 每个项目的一句话定义、当前状态、处置与停因（**入口**） | 公开（Git 跟踪） |
| [FACT.md](FACT.md) | 每个项目带背景的真实意图、实际做了什么、成果、证据与不确定 | 公开（Git 跟踪） |
| [AGENTS.md](AGENTS.md) | 维护 VIBE 的工作规则与研发哲学 | 公开 |
| [_archive/README.md](_archive/README.md) | 已被取代的旧文档（项目总索引、横向评分、Studio）在哪、为什么不再现行 | 公开（仅说明） |

## 怎么用

1. 想知道「现在该不该管某个项目」→ 看 [INDEX.md](INDEX.md)：状态 + 处置一栏足够。
2. 想知道「这个项目到底是什么、原来想做什么、实际做了什么」→ 看 [FACT.md](FACT.md) 对应锚点（INDEX 里点名即链接）。
3. 想改状态 → 只改 `INDEX.md` 中该项目的状态栏，然后跑 `python3 -B _tools/check_index.py --fix`（「按状态看」计数表由项目行自动重算）；想改事实 → 先改 `FACT.md`，再改 `INDEX.md` 的摘要。
4. 规则与哲学 → [AGENTS.md](AGENTS.md)。

目前没有 `Active` 研发项目：VIBE 自身按需维护（`Utility / On Demand`），其余 111 个项目的 `Revisit` / `Pending Development` / `On Hold` 都表示现在不自动开工，接管顺序由作者逐个决定。

## 工作区

VIBE 与各项目仓库各自独立管理版本、依赖、测试与发布。VIBE 不嵌入、不启动、不调度其他项目。

VIBE 仓库自身只需 GitHub 上的这份克隆；它包含全部有效的组合知识：

```text
INDEX.md    # 112 个项目的定义、状态与处置
FACT.md     # 112 条项目事实（意图 / 实现 / 关系与证据）
AGENTS.md   # 维护规则与研发哲学
_tools/     # check_index.py：索引与 FACT 锚点、状态计数自检
_archive/   # 已退役的旧文档说明（总索引、横评、Studio）
```

```sh
git clone https://github.com/ZisIsNotZis/auto-dead-serious.git
python3 -B _tools/check_index.py          # 覆盖、状态计数自检（--fix：按项目行重算「按状态看」表）
```

各项目在自己的远端仓库里独立演进，需要时从各自远端 clone；VIBE 不保存它们的代码，也不记录本机路径。

## 私有与公开边界

- 被跟踪的文件（含 `FACT.md`）**只写可公开的内容**：个人研发项目的名称、中性描述、研究构想、技术设计、成果与状态。
- 私人项目（`personalMemory`、`resume_private`、`colleague_private`、`my`）在 INDEX 与 FACT 里只有名称与中性描述，具体内容由各自的私有仓库负责。
- 不写私人生活、私人通信、他人信息、公司内部资料与非公开业务信息、凭据、内部地址、机器专属路径或私有会话原文。
- 不保留本地独有的知识归档：VIBE 的有效知识都在本仓库里，克隆即可恢复。
- 公开推送需要作者明确授权；本地提交不等于授权发布。

## 许可

本仓库原创材料为 AGPL-3.0-only（[LICENSE](LICENSE)）。各项目保留自己的许可。
