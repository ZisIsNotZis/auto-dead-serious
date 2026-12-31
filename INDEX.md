# VIBE 项目索引

112 个项目对象的状态与处置。**这里回答「现在怎么样、要不要继续」**；每个项目「是什么、为什么存在、实际做了什么、证据在哪」在本地 `FACT.md` 的对应锚点（点名即链接）。

- 目前没有 `Active` 研发项目：`auto-dead-serious`（VIBE 本身）按需维护，其余 111 个都处于某种停止状态，**本表不启动任何研发**。
- `Revisit` 与 `Pending Development` 只表示「值得再做的方向 / 有可自主完成的必要工作」，不表示现在就开工；接管顺序由你逐个决定。
- `On Hold` 不等于有客观阻塞：处置栏开头用【待用户调度】【等新假设】【等训练资源】【等算力资源】【等前置项目】【等实际需求】写明各自缺的是什么。
- 最后整理 2026-12-31。完整事实：`FACT.md`（本机，Git 忽略）。旧总索引、横向评分与 Studio：`_archive/README.md`。

## 状态词

| 状态 | 含义 |
|---|---|
| **Active** | 当前明确正在推进（当前没有） |
| **Revisit** | 值得重新接管或审视方向（不是现在开工） |
| **Pending Development** | 存在明确、有价值、可以自主完成的后续工作（不是现在开工） |
| **Ready for Human** | 已达合理体验条件，剩余价值主要来自真人试玩 / 试用 / 阅读 |
| **Fair Enough** | 已有足够成果，当前无需继续 |
| **On Hold** | 有研究价值，当前尚未启动；处置栏用【】标明在等什么：待用户调度 / 等新假设 / 等训练或算力资源 / 等前置项目 / 等实际需求 |
| **Research Concluded** | 当前研究阶段已合理结束（含负结果）；有新机制再开 |
| **Utility / On Demand** | 实用工具或稳定的知识/基础设施，仅在实际需要时按需维护 |
| **Historical** | 历史实验、前身，或已被继承 |
| **Casual** | 娱乐、一次性实验或低重要性项目 |
| **Private / Reference** | 私人资料、想法集合或参考资产 |

## 按状态看

| 状态 | 数量 | 项目 |
|---|---:|---|
| Active | 0 | — |
| Revisit | 14 | squish、onlybrains、dojo、pelican-lab、praxis2、ergon、backseat、helpagent、autofe、superindividual、flashdb、tiny-llm-eval-factors、auto_maintain_bench、socraticMirror |
| Pending Development | 3 | semanticZoom、monopoly12、hypermaker |
| Ready for Human | 8 | justShutItDown、saturationPoint、iron-meridian、monoploy11、murderMysteryGame、suzhou-drive、petfleet、TokenQR |
| Fair Enough | 15 | aps、interior-design、mycar、cross、fat_kakeya_needle、deepinfers、qwen4-decision-readout、cov7segDsp、menuMatrix、pingpong2、goSeamCarve、agent.sh、expyssion、danmaku、lmchk |
| On Hold | 22 | agentic-animation、learn_draw、noosphere、approvedByGod、agentworld、dimentionalTypography、nomos、pathlm、vibeos、sys_gal、gentimebranch、safeagent、llm-capability-atlas、wafer-thermal-calibration、sys_gal_rt、usvg、ydkgen、greenlet_fiber、timetable、tutor_private、resume_improve_loop、resume_img_gen |
| Research Concluded | 2 | monoshot、gemmNn |
| Utility / On Demand | 18 | qwen4、agent.js、lmlayer、raid_calc、iba.py、asyncs7.py、dinov23.cpp.py、dinoseg、pushbus、hfget、pi-keys、litellmgen、ygoskill、ydkskill、ygocli、ygopromcp、ygoimgen.sh、auto-dead-serious |
| Historical | 14 | ygoDocGen、ygodoc.py、cppChan、cppBorrow、cppTest、myminio、myminio2、retnet、seq_autoenc、dino.py、agent-policy、agent.my、nn、jpi.fe |
| Casual | 11 | bikeOnPelican、pelican_bike、huaqiang_game、huaqiang_video、horse_video、gu、dcg、npchallenge、lm_paper_test、send_teams、mux |
| Private / Reference | 5 | personalMemory、resume_private、colleague_private、my、ideas |

合计 112（上表由 `_tools/check_index.py --fix` 从各项目行生成）。**有可自主完成的必要工作**的是 Pending Development；**等待真人体验**的是 Ready for Human；On Hold 与 Research Concluded 是有研究价值但当前不推进的；其余是已足够、按需维护、历史、娱乐与私人项目。

---

## A · 值得重新接管（14）— 状态 Revisit

这些项目有较高研究或产品价值，当前实现存在明显目标漂移、范围收窄、核心能力缺失或过早结案。**只记录，不修改、不生成计划。**

| 项目 | 是什么 | 现在 | 状态 | 处置 / 方向 |
|---|---|---|---|---|
| [Squish](FACT.md#squish) | 把冻结的离散神经网络精确编译成组合逻辑电路，在逐位等价（含模型原有错误）下求最小 Boolean DAG | 16 token 主结果 933 门（已证下界 39）；8 token 18 门；带离线图谱与三条复验命令 | Revisit | 已有重要成果但研究覆盖范围不足；恢复精确等价电路与全局优化空间的继续探索 |
| [OnlyBrains](FACT.md#onlybrains) | 拿掉一切外部执行、观测与反馈，只留记忆与交流，测模型仅凭内生认知能走多远 | 公开仓有 10 篇 findings、9 份冻结协议、1,608 条可离线回放请求；README/AGENTS/DASHBOARD 的「分工是否有帮助」窄化自述已改正（SSOT 对齐 12-31） | Revisit | 恢复无外部执行工具下的纯认知边界研究；文档已对齐，研究本身待续 |
| [Dojo](FACT.md#dojo) | 把人的隐性经验抽出来、蒸馏成可检验的知识，并在网络中跨个体积累、传播、融合、形成理论 | master 可检：46 模块约 1.9 万行、1,422 个测试；道图 13 条道、落地 3 条（弱观察）、晋升 0；AGENTS/README/product 已恢复跨个体目标（SSOT 对齐 12-31） | Revisit | 恢复跨个体知识积累、蒸馏、传播、融合与理论形成的研究愿景（master 仍是单人 CLI POC） |
| [Pelican Lab](FACT.md#pelican-lab) | 极短、与任务无关的提示前缀能多大程度改变本地 Qwen 的工作行为（认知行为控制） | 9 份报告 + 7 份预注册 + 3 个离线图册；第十轮筛查完成、第十一轮预注册；AGENTS/HANDOFF 已恢复通用主问题（鹈鹕题为固定探针，SSOT 对齐 12-31） | Revisit | 继续「极短、泛化的认知行为控制」 |
| [Praxis2](FACT.md#praxis2) | 自写的本地 Agent Harness（目录＝一个同伴 + 一份连续上下文），同时是研究装置 | main 0.1.2：11.2k 行 + web 工作台 + 405 个测试；research 四组件可离线 verify 但无 run 结果；原机现场已不存在；AGENTS/README/HANDOFF 已补回研究目标（SSOT 对齐 12-31） | Revisit | 重新审视 Harness 对中小模型开放性研发能力的真实增强，而不是继续堆管理设施 |
| [Ergon](FACT.md#ergon) | 让非开发岗位的普通人用自然语言 + 原始资料，在 harness 里长出可每天办业务的 Web 工作台；并研究人机信任的建立 | 9.3k+ 行 harness、38 个 benchmark 场景、本机大量实验与 396 个 workspace；公开 main 不含实验证据与私有轨迹；AGENTS 目标已恢复完整愿景（SSOT 对齐 12-31） | Revisit | 恢复「低阻力介入、渐进式人机协作与信任建立」的完整产品愿景 |
| [Backseat](FACT.md#backseat) | 「坐在你人生的后座」的本地优先旁观型 AI 伴侣：持续观察、分层记忆、适时开口 | 47 个模块两套并存（旧弹幕路径 + 新 app/ocr/tray）；r21 轻量包约 36 MB 未签名未公开；HEAD 只剩 CSV/OCR 一类工具；AGENTS/README 已补回后座愿景（SSOT 对齐 12-31） | Revisit | 恢复端侧主动观察、理解用户处境、适时提供帮助的核心构想 |
| [HelpAgent](FACT.md#helpagent) | 控制权反转的编程 Harness：SWE 流程写成程序，小模型只作被调用的自然语言认知节点 | harness 约 1.9 万行 Python + 35 题语料 + projection；AGENTS/README/2_GOAL 已恢复控制权反转目标，预印本只是阶段交付（SSOT 对齐 12-31） | Revisit | 恢复控制权反转、程序组织认知过程与小模型 SWE 增强研究（语言只是介质） |
| [AutoFE](FACT.md#autofe) | 业务语义与呈现彻底解耦，由通用引擎按用户、产品形态、状态与上下文形成适当的前端表达 | 资产分散四处（master 引擎、semantic-kernel 分支、archive 分支、未入库的 12 月工作）；成本/泛化主张未证；已新建 AGENTS.md 并恢复解耦目标（SSOT 对齐 12-31） | Revisit | 恢复「语义—呈现解耦 + 面向不同用户和状态的自适应表达」；确定性路线只是阶段选择 |
| [Superindividual](FACT.md#superindividual) | 一个持续思考的 AI 个体同时与许多互不相识的人对话，研究统一身份内的规模化认知与组织 | 公开快照 25 模块 + 测试；32 KB 的 DESIGN.md 是唯一规范；本机工作树未提交、push 已禁用 | Revisit | 恢复「统一智能身份内部的规模化认知与组织」研究 |
| [FlashDB](FACT.md#flashdb) | 单机数据库研究：物理布局（页大小、合并阈值、派生索引）从真实访问模式与数据分布里在线学 | engine 1.94 万行 Rust + harness 1.48 万行 Python；相对 declared +41–51%，相对条款要求的 static-derived 打平；README/AGENTS 已如实标注（SSOT 对齐 12-31） | Revisit | 恢复由真实访问模式与数据分布驱动的数据库物理结构演化研究 |
| [Tiny-LLM-Eval-Factors](FACT.md#tiny-llm-eval-factors) | 三族因素（模型本身 / 量化 / 运行时参数）对真实 agentic 基准端到端分数的受控测量 | 1,516 文件；experiments.sqlite 3,379 行 / 212 模型 / 163 run_tag，约 76% 为代码类任务；README/STATUS/AGENTS 已恢复完整目标（SSOT 对齐 12-31） | Revisit | 恢复完整因素空间及其对真实端到端 Agent 能力的影响研究 |
| [Auto_maintain_bench](FACT.md#auto_maintain_bench) | 面向真实 Linux 运维的两件事：可工作的运维 Agent Harness，以及对应的 Benchmark | harness 约 2.6k 行、172 个 scenarios；README/STATUS/AGENTS 已恢复双重目标，公开线 vs 本地线未合并（SSOT 对齐 12-31） | Revisit | 保留运维 Agent Harness 与 Benchmark 双重目标，不以 Benchmark 取代 Agent |
| [SocraticMirror](FACT.md#socraticMirror) | 低压力、非考试的对话 + 推理地图，帮人从自己的处境认识知识结构与认知盲区 | 本地 master 与 origin 分叉、12 月全部工作未提交（41 改 + 91 新）；SKILL.md + engine 交付 | Revisit | 恢复「帮人认识自身知识结构与认知盲区」的完整体验 |

## B · 方向总体有价值，保留后续研究空间（16）

不是全部必须立即继续；各自按成果、剩余问题、研究价值、资源与边际收益停在不同状态。

| 项目 | 是什么 | 现在 | 状态 | 处置 / 停因 |
|---|---|---|---|---|
| [Agentic-animation](FACT.md#agentic-animation) | 让小模型自己写出并演出中文沙雕动画的可复用能力（不是动画工具链本身） | 工具链齐（episode.yml、物理马达、skills）；有 4 部成片（约 54 s 等）；AGENTS 自述「独立制作能力未通过」 | On Hold | 【等新假设与资源】核心目标是商业级沙雕动画的自主创作；方向保留，等新能力假设与资源 |
| [Learn_draw](FACT.md#learn_draw) | 研究弱 VLM 能否真正学会画画：把绘画写成可复现的程序化技能 | 工具链齐全 + 离线画册；没有训练权重，整体未通过 | On Hold | 【等新假设与资源】核心是中小模型获得艺术创作能力，不以绘图设施建设代替学习研究 |
| [Noosphere](FACT.md#noosphere) | 一群同模型、无工具、无任务的 AI 在群里能否自发形成关系、文化与可积累的知识 | 九组 Agora 全部跑完（74,919 条公开消息，约 3.17e9 tokens）；「长期有组织积累」未证实、896 维终验未完成 | On Hold | 【等新假设】已有丰富实验资产，值得进一步理解群体认知动力学 |
| [ApprovedByGod](FACT.md#approvedByGod) | 极简事件驱动的裁决式世界模拟：六个本地小模型提案，裁判单字母裁定 + 必要时 Design | 可运行 src/sim + 118 个测试 + 63 个运行目录；HANDOFF 写明实验已停 | On Hold | 【等新假设】保留目标驱动的 Agent 世界演化，以及裁判 Harness 的成本与质量研究 |
| [AgentWorld](FACT.md#agentworld) | 事件驱动文明模拟器：廉价确定性脚本撑日常，模型只花在可能改变文明级结果的决策点 | 三分支状态易混（feature / master / 12-31 archive）；12 月村落代码与私有回放包未发布 | On Hold | 【等新假设】原始机制（运行时演化、遗传）未实现；有价值，未来有条件再继续 |
| [DimentionalTypography](FACT.md#dimentionalTypography) | 把文字与几何对象当作可做数学运算的几何对象：笛卡尔积升维再降维 | 82 文件、20 模块 3,615 行；ERRATA 与 GENERALIZATION 等数学文档 | On Hold | 【等新假设】已有数学与几何成果，核心问题仍具探索价值 |
| [Monoshot](FACT.md#monoshot) | 一次独立模型推理能完成多少真实工作，以及为此从零造的最小 Agent Harness | harness 约 2.7k 行 + 7 个 suites；核心问题未答（泛化增益为 0）；Wave 21–24 的 SSOT 未统一 | Research Concluded | 已有大量成果；不重复相同实验，有新机制或新假设再推进 |
| [GemmNn](FACT.md#gemmNn) | 把连接算子与聚合算子定义在 [0,1] 上的有界代数神经网络研究 | 代码 + 62 个实验脚本 + 11 篇 theory + 11 篇报告；入口 advantage_verdict | Research Concluded | 已有有价值的数学结果与负结果；有新的代数结构或研究假设时再继续 |
| [Nomos](FACT.md#nomos) | 把用户 264 叶的个人操作法（AGENTS.yaml）用真实处境 SFT 压进 Qwen3.5-2B 的 4-bit 权重 | 研究暂停；正式版权重缺失不可恢复；文档、证据与纯 CPU 复算脚本都在 | On Hold | 【等训练资源】有价值的 Policy 内化研究，受训练资源与实验条件限制 |
| [PathLM](FACT.md#pathlm) | 把 decoder-only LM 重解成同空间潜变量序列模型 + 弹性算力路径（46 项研究） | 19 完成 / 8 否证 / 9 进行中 / 10 未开始；旗舰 early exit 被否证；10 项被 GPU 门住 | On Hold | 【等训练资源】保留架构研究、理论积累与负结果，有合理训练资源时再继续 |
| [VibeOS](FACT.md#vibeos) | 生成式 / 想象中的浏览器桌面操作系统：用户要的东西还不存在，就当场生成 | server 约 25 个 TS 文件 + web 2174 行 + world 40 个 HTML / 39 个应用；版本 0.1.0、无 tag | On Hold | 【待用户调度】有研究与产品价值的构想；生成可靠性与对照实验未做，当前停 |
| [Sys_gal](FACT.md#sys_gal) | 可复现的中文叙事模拟实验室：显式规则的客观世界 + 只看得到自己那份信息的自主角色 | 989 个测试、69 份运行轨迹；主线仍写「十二日未证明」 | On Hold | 【待用户调度】保留自主角色、客观世界与因果一致故事涌现的研究目标 |
| [Qwen4](FACT.md#qwen4) | 为真实 Coding / Agent 负载的本地 MoE 大模型找一套优雅、普适、自适应的推理服务配置 | 生产配置已部署（NVFP4、262k 上下文、cache 与调度参数钉死）；HEAD 干净已推送 | Utility / On Demand | 已有实际部署研究成果，按真实本地推理需求持续推进 |
| [Gentimebranch](FACT.md#gentimebranch) | 生成期间让同一模型分叉出多条短续写，由 Harness 选用或验证 | 111 文件单 commit；study/ 约 60 个 py + SSOT / WAVEFRONT 等研究文档；results 只剩 4 个文件 | On Hold | 【待用户调度】保留生成期间子推理与分支机制的研究价值 |
| [SafeAgent](FACT.md#safeagent) | 安全使用可能怀有恶意的 Agent：风险倡议 + 可运行的证明携带策略层 | Lean 221 行（无 sorry）+ 引擎 682 行 + 668 KB 倡议 PDF；只支持受限 Python 片段，生产未做 | On Hold | 【待用户调度】保留恶意 Agent 的可约束使用、追踪与递归证明研究 |
| [LLM Capability Atlas](FACT.md#llm-capability-atlas) | 把公开 benchmark 成绩拟合到统一潜变量量表，比较没有共同基准的模型 | 8 commit、REPORT §1–7、350 个模型矩阵；数据停在 12-04，周更从未跑 | On Hold | 【待用户调度】保留跨 benchmark 模型能力比较与潜变量分析研究 |

## C · 产品、游戏、创作与设计（16）

最终价值通常要人类实际体验、使用、阅读或评价才能确定。已达合理条件的记为 **Ready for Human**；仍有明确必要且可自主完成工作的记为 **Pending Development**；工具与设计成果按性质归入 **Utility / On Demand** 或 **Fair Enough**。**不催促体验，也不因尚未体验而制造新研发需求。**

| 项目 | 是什么 | 现在 | 状态 | 处置 / 停因 |
|---|---|---|---|---|
| [SemanticZoom](FACT.md#semanticZoom) | 本地优先、无后端的文档阅读器，用本地小模型把信息密度像地图 LOD 一样连续缩放 | v1.0.0 已发布（81 文件、约 5,229 行、38 个单测）；GPU 首视口 1.9–2.4 s；CPU 未达自设 300/800 ms 目标；v12 未合并、v13 修复未落地 | Pending Development | 必要收尾：合并 v12/v13、补 CPU 延迟与语义保真测量；之后即 Ready for Human |
| [JustShutItDown](FACT.md#justShutItDown) | 第一人称三维街边奶茶店「荒诞喜剧」体验模拟 | Pages + v0.0.393 离线 ZIP；287 模块 6.9 万行；四轮赌约、实体员工、批量设备齐 | Ready for Human | 已达合理可玩状态，不再加奶茶店功能；零真人试玩，剩余价值在试玩 |
| [SaturationPoint](FACT.md#saturationPoint) | 15 卷 644 章、约 235 万字的中文硬核科幻小说《饱和点》（新增物理「I 物质 / IU」） | EPUB + 自包含阅读页 + 校验 CI；644 章 / 235 万字完本 | Ready for Human | 作品完本；文学质量最终依赖阅读 |
| [Iron Meridian](FACT.md#iron-meridian) | 设计文档、配置与可玩实现压成同一份 YAML 的浏览器 RTS | 30 Hz sim + AI + campaign + 确定性可干预回放；24 张 SVG | Ready for Human | 达合理 RTS 体验条件；手感、难度与「机制是否新颖」待实际试玩判断 |
| [Monoploy11](FACT.md#monoploy11) | 大富翁 11 复刻 → 自创 12 张签名机制地图 → 16 天小切片《街角生意》 | 切片达短局发布标准（90 组对照中 40 组改变补给后胜负不同）；Pages 可玩 | Ready for Human | 保留创新游戏设计，达合理可玩状态；真人重玩意愿待证 |
| [Monopoly12](FACT.md#monopoly12) | 只押一条公理「任何两个实体不能处于同一格」，推出棋盘世界与玩法 | 文档层 708 文件 / 2 万行、检查全绿；可玩原型只有一张 7×7 `old-flat` 盘（60 天） | Pending Development | 必要工作：公理在可玩产物里未落全（200 种子中 76% 出现共格）、决策稀缺、多盘被冻结常量挡住；补完再交试玩 |
| [MurderMysteryGame](FACT.md#murderMysteryGame) | 让 AI 写剧本杀，也是关于「公平误导」的设计研究 | 三部均可离线打开打印；proof-seven 自称文本定稿、检查全过；0 次真人整桌试玩 | Ready for Human | 达合理推理游戏体验条件；乐趣与人味待真人开桌 |
| [HyperMaker](FACT.md#hypermaker) | local-first 的节点画布内容创作编排器（连线卡片，Agent 编排素材成片） | server 约 4.8k 行 + 82 个测试文件；12-29 复核本机缺 Chromium / espeak，画布未起；自称 still being developed | Pending Development | 必要工作：做到本机可启动、可进行基本创作的体验条件；之后即 Ready for Human |
| [Suzhou Drive](FACT.md#suzhou-drive) | 用签进仓库的苏州中心城区 OSM 抽取，在浏览器离线渲染街道级三维环境 | 单一 Vite + Three.js SPA；40 条单测 + 27 条 Playwright；`.scratch/` 14 张票仍挂 ready-for-human | Ready for Human | 达合理街景驾驶 Demo 体验；注意一处被永久跳过的用例是测试接口缺口，不是数据缺失 |
| [Petfleet](FACT.md#petfleet) | 本地 Qt 守护 + WebSocket 的 Agent 舰队桌面可视化 | petfleet.py 2,903 行 + 8 套检查脚本；12 月 4 个 commit 未 push 且本机无副本 | Ready for Human | 达合理可视化使用条件；只实测 Linux/X11 |
| [TokenQR](FACT.md#TokenQR) | 把 AI provider token 当水电：用一次性二维码授权、他人代付的 POC | tokenqr.html 全链路 + reverse + relay 可跑；gateway 未进入验证范围且有缺陷 | Ready for Human | 达合理概念验证与使用流程；不再扩 |
| [Agent.js](FACT.md#agent.js) | 跑在浏览器标签页里的 coding agent harness（OPFS 工作区，没有 shell） | src 约 3.9k 行、196 项检查（README 与上轮审计）；真实模型调用 0 次 | Utility / On Demand | 达合理浏览器 Agent 条件后，按实际需求维护 |
| [Lmlayer](FACT.md#lmlayer) | 应用级 LLM 层：以 OpenAI 协议为边界的代理，补齐配额、安全、RAG、工具 | 4 个具名端点 + 通配透传；单应用私有部署已发布 | Utility / On Demand | 达合理编排层能力后，按实际使用需求维护 |
| [APS](FACT.md#aps) | 通用生产排程引擎：扁平实体 + 统一变换规则 + 订单 → 有限约束 → 可替换求解器 | 5 个求解器 + 10 个场景模板 + API；CP-SAT 只强制聚合平衡，10 个场景里 9 个无法通过 API 排程 | Fair Enough | 已达合理研究/原型状态；不假定有实际 APS 使用场景，不转工程产品 |
| [Interior-design](FACT.md#interior-design) | 真实尺度 140 ㎡ 虚构住宅 + 433 件真实物品库 + 可走进去的家装空间研究 | 两个可离线单文件 Demo：楼栋漫游与可拆改翻新 | Fair Enough | 保留空间设计理念与成果，等待实际设计需求，不转工程 |
| [Mycar](FACT.md#mycar) | 「外面小、里面大」的分时可变座舱小房车整车设计实验 | 蓝图 v27 + 0.5 m 级实测证据 + 多条 verify 门禁；一切实体验证未做 | Fair Enough | 保留汽车空间设计构想与成果，不强行转化为工程产品 |

## D · 已有足够阶段性成果，合理停止或按需维护（20）

默认不进入持续研发队列。

| 项目 | 是什么 | 现在 | 状态 | 处置 / 停因 |
|---|---|---|---|---|
| [Cross](FACT.md#cross) | 从第一性原理重推平面四臂交叉口的拓扑：最大可行运动集合、无限同构城市、Pareto | 单 commit 仓库：atlas.html 2.9 MB + research 201 文件 82 MB（Phase 1–4.2） | Fair Enough | 保留交通拓扑、连接关系、数学结果与可视化成果，阶段性结束 |
| [Fat_kakeya_needle](FACT.md#fat_kakeya_needle) | 「胖挂谷针」问题（1×ε 矩形扫过面积下确界 f(ε)）的数值与证明 | 56 个 py / 17 个测试文件 / 17 份文档；325 个 JSON 结果刻意保留负结果 | Fair Enough | 保留数学构造与成果；有新的数学思路再继续 |
| [Deepinfers](FACT.md#deepinfers) | 单日设计冲刺：用异构闲散算力跑自家模型集群的架构与理论设计 | 122 文件、约 3,758 行 Python、六代模型各 11 篇 PHASE 文档 | Fair Enough | 架构与理论设计实验，不要求实际实现 |
| [Qwen4-decision-readout](FACT.md#qwen4-decision-readout) | 把 Qwen4 当 Decision Model：只 prefill、只输出一个 token 的读出方式研究 | 公开仓 = 65 KB 报告页 + 4 张截图 + 可发布性 CI | Fair Enough | 保留决策模型研究成果，有真实需求再推进 |
| [Cov7segDsp](FACT.md#cov7segDsp) | 七段数码管被遮一侧「6 变 8」的组合数学 + 离线分段显示设计器 | foundation 约 3k 行、13 篇文档、三个 HTML 入口；144 情景全 exact | Fair Enough | 保留七段数码管相关研究成果 |
| [MenuMatrix](FACT.md#menuMatrix) | 以 5×5 中文菜单方阵谜题为载体的多语义目标组合思考实验 | 单 commit、13 节长文、无代码 | Fair Enough | 保留组合理论文章，不要求解开原始菜单谜题 |
| [Pingpong2](FACT.md#pingpong2) | 球台面积加倍 + 落台次数序列整体 +1 的纯规则思想实验 + 可玩页面 | play.html 2,636 行单文件 canvas 游戏（引擎 + 规划器） | Fair Enough | 保留规则与设计实验，不强行扩为成熟游戏 |
| [Raid_calc](FACT.md#raid_calc) | 单文件离线浏览器计算器：任意嵌套存储池树的期望数据丢失与 CTMC | raid-calc.html 213 KB 可直接开；111 项测试、53 项 Chromium 检查（上轮） | Utility / On Demand | 实用计算工具，够用即可 |
| [Wafer-thermal-calibration](FACT.md#wafer-thermal-calibration) | 低精度低稳定加热盘的离线开环温度校准算法与实验台记录 | 单 commit、无测试：disk.py 121 行 + 2 个 notebook + 4 个 memmap | On Hold | 【等实际需求】按真实工业需求推进 |
| [Iba.py](FACT.md#iba.py) | 纯 Python 的 ibaAnalyzer `.dat` 历史数据 JSON ⇄ .dat 读写 | 单文件零依赖；29 项测试通过；PDA2 3.2 RLE 子集双向转换 | Utility / On Demand | 已有与 IBA Analyzer 互操作的价值，按需维护 |
| [Asyncs7.py](FACT.md#asyncs7.py) | 不依赖 Snap7 的极简 asyncio S7（西门子 PLC）客户端 | 0.3.1：480 行 + 23 项测试 | Utility / On Demand | 保留性能研究与 S7 Client 实现，按需维护 |
| [Dinov23.cpp.py](FACT.md#dinov23.cpp.py) | 用 Python + ggml FFI 手写计算图，直接跑 DINOv2 / DINOv3 | gg.py 607 行 + dinov2 / dinov3 系列 + example + tests | Utility / On Demand | 保留独立实现，按需维护 |
| [Dinoseg](FACT.md#dinoseg) | 点几下前景 / 背景，用冻结 DINOv3 图块特征的 kNN 投票做交互分割 | dinoseg3.py 375 行 + 9 个测试 + dashboard | Utility / On Demand | 实用视觉工具，按需维护 |
| [Pushbus](FACT.md#pushbus) | 单模块零依赖的 Python 推送式路由总线（正则路径 + 自动 join 语义） | pushbus.py + 13 项测试 + 文档 | Utility / On Demand | 简单实用工具，够用即可 |
| [Hfget](FACT.md#hfget) | 单文件 CLI：在 Hugging Face 上选对 GGUF 量化、校验并下载分片 | hfget.py 371 行 + selftest + 离线模式 | Utility / On Demand | 下载工具，按需维护 |
| [Pi-keys](FACT.md#pi-keys) | Pi 的极简 key 池扩展（按错误响应轮换 `*_API_KEYS`） | 单提交 11 文件 + 两个测试；Pi 1.6.1 smoke 通过（二手记录） | Utility / On Demand | 小型插件，按需维护 |
| [Litellmgen](FACT.md#litellmgen) | 自用 LiteLLM 路由配置生成器：短配置 + 模型事实源 → 路由 YAML | 单文件 487 行；经真实 main() 生成两条路由验证 | Utility / On Demand | 配置生成工具，按需维护 |
| [GoSeamCarve](FACT.md#goSeamCarve) | Go 纯标准库实现的 Seam Carving 内容感知缩图实验 | carve.go + 23 个测试 + 20 张示例 PNG + 复验 | Fair Enough | 算法实现实验，不扩展 Scope |
| [Agent.sh](FACT.md#agent.sh) | 「没有工具的 agent」harness：整条回复就是一段 bash，交给长活 shell 执行 | 619 行单文件 + 3 个 driver + 107 条不变量 + demo run | Fair Enough | 极简 Harness 实验，保留实现与设计经验 |
| [Expyssion](FACT.md#expyssion) | 语言实验：拿掉 Python 的 if / while / for / try 等控制流关键字层 | LANGUAGE.md 10.5 KB + 包 + 文档；v1 冻结 | Fair Enough | 语言设计实验，不强行成为生产级语言 |

## E · 未充分完成，目前不需要主动继续（25）

即使没有完成，也不构成当前需要填补的研发坑。

| 项目 | 是什么 | 现在 | 状态 | 处置 / 停因 |
|---|---|---|---|---|
| [Sys_gal_rt](FACT.md#sys_gal_rt) | Sys_gal 的实时化设计稿：世界时钟从回合制改为 `worldtime = factor(t) × wallclock` 一类模型 | 9 文件 30 KB 纯设计稿，零代码零测试 | On Hold | 【等前置项目】等待 Sys_gal 本身的研究进展 |
| [USVG](FACT.md#usvg) | 为 image→SVG 设计的极小、严格、可被语言模型直接吐出的 1024-token 类型化 IR | svg_ir 包（严格 parser / serializer / tokenizer）+ spec SSOT + SYNTAX.md | On Hold | 【待用户调度】用户已主动停止训练，不强行恢复 |
| [Ydkgen](FACT.md#ydkgen) | 纯 PyTorch 从零训练的因果 Transformer，专门生成游戏王 .ydk 牌表 | main 约 1.7k 行；Model 0 固定快照可从 CPU 生成 40 主 / 15 额外 / 0 副并通过 2026.10 校验 | On Hold | 【等算力资源】有算力资源及实际研究兴趣时再继续 |
| [Ygoskill](FACT.md#ygoskill) | 给 Agent 用的游戏王知识技能树（markdown SKILL + deck 归档） | 226 文件；198 篇 markdown 约 1.48 万行 + 18 个 py | Utility / On Demand | 按实际游戏王 Agent 需求推进 |
| [Ydkskill](FACT.md#ydkskill) | 给编码 Agent 的《游戏王》组卡 skill 包（ydk 校验与展开） | skills/ygo-deck：SKILL.md 285 行 + references 16 文件 + ydkcheck.py 780 行 | Utility / On Demand | 保留与 Ygoskill 的关系，未来按需整理 |
| [Ygocli](FACT.md#ygocli) | 把 YGOPro 决斗做成纯文本、可编程、供 AI 用的客户端 | src/proto 约 2,271 行（172 个 case）、6 个工具；现为依附 ygopromcp 的无头 MCP 客户端 | Utility / On Demand | 保留现有资产，按需处理与 Ygopromcp 的关系 |
| [Ygopromcp](FACT.md#ygopromcp) | 把 YGOPro 图形客户端改造成 MCP server（6 个工具） | mcp.cpp 2,396 行 + 134 跟踪文件 + room 测试 | Utility / On Demand | 有真实使用需求再继续 |
| [Ygoimgen.sh](FACT.md#ygoimgen.sh) | Bash + sqlite3 + ImageMagick 的游戏王卡图合成脚本 | gen.sh 74 行 + 51 张 textures + demo 与四段断言 | Utility / On Demand | 老工具，按需修复 |
| [YgoDocGen](FACT.md#ygoDocGen) | 从 ocgcore 的 Lua 绑定源码生成 API 文档与补全（v2.0.0） | ygoDocGen.py 1,573 行 + 948 行测试 + legacy v1 | Historical | 历史工具，按需维护 |
| [Ygodoc.py](FACT.md#ygodoc.py) | 84 行零依赖脚本：扫 ocgcore C++ 生成 609 行签名与 Sublime 补全 | 5 个文件，609 行输出已入库 | Historical | 历史工具，按需维护 |
| [Greenlet_fiber](FACT.md#greenlet_fiber) | 用 greenlet 在单线程里造协作式 fiber；原本还想要三条抢占路线 | 只剩协作式调度器 131 行 + example + tests；抢占三条路线 12-15 被删 | On Hold | 【待用户调度】保留抢占机制的原始研究方向，但不紧迫 |
| [CppChan](FACT.md#cppChan) | 单头文件 C++11 版 Go 风格 channel | chan.hpp 104 行 + bounded_close 测试；容量 > 1、发送后关闭并排空 | Historical | 历史实现实验，不强行补齐所有语义 |
| [CppBorrow](FACT.md#cppBorrow) | 2017 年把 Rust 式所有权 / 借用纪律搬进 C++ 的小实验 | borrow.hpp 33 行 + 示例输出 `42 7` + check.sh | Historical | 历史实现实验，不强行实现完整 Rust Borrow 系统 |
| [CppTest](FACT.md#cppTest) | 让编译器支持单元测试的小实验（函数旁写测试，脚本驱动） | cppTest.sh 861 行 + selfcheck.sh 373 行 + 2017 示例 | Historical | 历史实验，保留即可 |
| [Timetable](FACT.md#timetable) | 单机只追加的传感器时序存储实验（每 1024 行分块 + 多项式拟合 + 残差） | 7 个模块 + 589 行测试 | On Hold | 【等新假设】实时数据库 Demo，有新的研究动机再继续 |
| [Myminio](FACT.md#myminio) | Python + NumPy 从零手写对象存储（第一代：本地分片 + 纠删码） | ec4.py 可用（15 项 smoke 通过）；s3svr.py 半成品 | Historical | 历史实现实验 |
| [Myminio2](FACT.md#myminio2) | 第二代：把自写的 MinIO 类对象存储搬到裸 socket + 手写 HTTP | 764 行；myhttp.py 有 IndentationError，按提交状态跑不起来 | Historical | 历史实现实验 |
| [Retnet](FACT.md#retnet) | 手搓 Retentive Network 的 retention mixer 等机制 | 28 个 notebook 约 7.1k 行 + nn.py / nnn.py；全部 cell 无输出 | Historical | 历史神经网络实验 |
| [Seq_autoenc](FACT.md#seq_autoenc) | 多尺度序列自编码器实验集（12 个 notebook） | 12 个 notebook，0 输出，主 notebook 不能从头跑 | Historical | 原始研究动机已不清晰，不需要主动恢复研发 |
| [Dino.py](FACT.md#dino.py) | 用 ggml FFI 手写计算图直接跑 DINOv2 / DINOv3（早期版） | 10 个 py（含 4 个转换脚本）+ 中英 README；无测试无结果 | Historical | 可能与更新实现重复，保留即可 |
| [Tutor_private](FACT.md#tutor_private) | 视频教程制作工作流（后来收窄为 programming 录屏） | 材料与约定见 FACT 条目 | On Hold | 【等实际需求】有真实视频教程需求再继续 |
| [Resume_improve_loop](FACT.md#resume_improve_loop) | 9 个互不可见、角色各异的 reviewer 反复评审简历并同口径打分 | loop.py 283 行 + 9 个 persona + 38 行测试；仓内无任何真实评审产物 | On Hold | 【等实际需求】有真实求职需求再继续 |
| [Resume_img_gen](FACT.md#resume_img_gen) | 把简历转成海报式图片模板的生成器 | 三阶段交付已实跑：HTML、1760×2400 PNG 与 PDF 样例 | On Hold | 【等实际需求】有真实简历设计需求再继续 |
| [Danmaku](FACT.md#danmaku) | Linux/X11 桌面弹幕（透明、置顶、点击穿透）渲染引擎 | 已冻结的完成态小工具：danmaku_engine.py 291 行 + 测试 + 样例 | Fair Enough | 保留娱乐价值及可能复用的技术资产 |
| [Lmchk](FACT.md#lmchk) | 把源码全文交给大模型，用受语法约束的结构化输出给出问题清单 | review.py 158 行 + schema→BNF + 恢复测试 + dashboard.html | Fair Enough | 简单代码审计 Demo；未来按需清理无关的 Linux 耦合描述 |

## F · 娱乐、一次性实验与低重要性（11）— 状态 Casual

保留准确的身份、历史背景与已有成果即可。不主动进一步研发，不因为没实现所有想法而视为失败。

| 项目 | 是什么 | 现在 |
|---|---|---|
| [bikeOnPelican](FACT.md#bikeOnPelican) | 把「鹈鹕骑车」反转成「自行车骑鹈鹕」的一次性作品集 | artworks 13 个 SVG（4–98 个 animate），无 script、无外链 |
| [Pelican_bike](FACT.md#pelican_bike) | 单文件交互 SVG 骑行玩具（一个速度滑块 + 六档画面与音效） | pelican_bike.html 50 KB + record3.js + 预览图 |
| [Huaqiang_game](FACT.md#huaqiang_game) | 《华强买瓜》戏剧结构改编的游戏 | 可玩的 greybox/index.html 与单文件 game.html；npm test 5/5 |
| [Huaqiang_video](FACT.md#huaqiang_video) | Remotion 制作的《华强买瓜》短片 | 封板 0.1.0：1280×720 30fps AAC，70 s |
| [Horse_video](FACT.md#horse_video) | Remotion 制作的奔马短片（与 huaqiang_video 源码同源） | 封板：1280×720 30fps，15.06 s |
| [GU · 鸽子帝国](FACT.md#gu) | 2018 年群聊梗长出的搞笑 DIY 卡牌游戏（The best card game ever） | index.html + game.js + 手绘 SVG；史料 py 原样保留不参与运行 |
| [dcg](FACT.md#dcg) | 2018 年自制的游戏王 DIY 卡包（卡图 + Lua 脚本 + cdb） | 21 张图 + 647 行 Lua + cdb/sql；DB 缺 10 张 |
| [npchallenge](FACT.md#npchallenge) | 让 Agent 只靠 NumPy 写复杂算子的实验性挑战 | attention / conv2d 等实现 + 基准 + 文档；仓内自称 teaching artifact |
| [lm_paper_test](FACT.md#lm_paper_test) | 一次论文写作能力测试：让语言模型写一篇形式完整、看似可信的 ML 论文 | 19 文件 6 commit；零数据零日志；对外身份仍是 Structured Memory Hierarchy |
| [send_teams](FACT.md#send_teams) | 单机能力探测：不碰鼠标键盘、不抢焦点发一条 Teams 1:1 私聊 | send_via_search.mjs 10.7 KB（唯一成功路径，强绑定本机）+ 证据图 |
| [mux](FACT.md#mux) | tmux 双窗格 + mkfifo 分流 stdout / stderr 的最小示例 | app.sh / split.sh + 元数据壳；中文 README 仍误写为媒体工具 |

## G · 历史、前身与参考资产（4）— 状态 Historical

保留历史价值、项目关系与可复用知识；不重启已被继承、替代或失去现实意义的方向。

| 项目 | 是什么 | 现在 | 状态 |
|---|---|---|---|
| [agent-policy](FACT.md#agent-policy) | 把 Agent 工作原则写成唯一手写的「法」并编译成各角色指令（VIBE 前身的政策线） | LAW.md 475 行 + 11 条 skills + 9 个模板 + 渲染 / lint 工具 | Historical |
| [Praxis1 / 行知（agent.my）](FACT.md#agent.my) | 用户为自己「每天真的在里面干活」写的个人 Agent Harness（Praxis 第一代） | praxis 4,138 行 + tools 5,103 行 + tests 5,458 行；fleet 自 11-12 暂停 | Historical |
| [nn](FACT.md#nn) | 2021–2022 年在裸 PyTorch 上手搓神经网络机制的 50 个 notebook | 58 个文件，所有 cell 无输出 | Historical |
| [jpi.fe](FACT.md#jpi.fe) | JPI（Java Persistence Interface）项目的前端一半（Vue 3 单页 app） | 17 个文件的小 SPA | Historical |

## H · 私人资料与非普通研发项目（5）— 状态 Private / Reference

不适用普通软件项目的完成度标准；不审计、不主动研发、不产品化。**公开索引只给名称与中性描述，内容只在本机。**

| 项目 | 是什么 | 现在 | 状态 |
|---|---|---|---|
| [personalMemory](FACT.md#personalMemory) | 私人生活记忆档案（私有仓库） | 私有；仅本地保存，不公开细节 | Private / Reference |
| [resume_private](FACT.md#resume_private) | 个人求职工作台（私有仓库） | 私有；仅本地保存，不公开细节 | Private / Reference |
| [colleague_private](FACT.md#colleague_private) | 同事知识档案（私有仓库） | 私有；仅本地保存，不公开细节 | Private / Reference |
| [my](FACT.md#my) | 个人 scratch 工作目录的一次性快照（私有仓库，2026-11-23） | 私有；单 commit 快照，保留早期动机文献 | Private / Reference |
| [ideas](FACT.md#ideas) | 个人想法收集区（21 篇 design + 16 篇 notes，零代码） | 已封存；不要求转化为研究项目 | Private / Reference |

## I · VIBE 本身（1）— 状态 Utility / On Demand（按需维护）

VIBE 不是持续研发项目：本次重整完成后只在需要时维护知识、状态与文档。

| 项目 | 是什么 | 现在 | 状态 | 处置 |
|---|---|---|---|---|
| [auto-dead-serious](FACT.md#auto-dead-serious) | VIBE 组合本身：项目事实、状态索引与维护规则（此前还有总索引、横评打分与 Studio） | 2026-12-31 重整：仓库 `/mnt/d/vibe/auto-dead-serious`（origin GitHub `main`）；文档 = README / INDEX / AGENTS + 本地 FACT（另有私有归档）；旧总索引、评分与 Studio 见 `_archive/README.md` | Utility / On Demand | 稳定，按需维护：只做知识与状态追踪，不调度、不评分、不派工；本轮 SSOT 对齐后停止 |

---

## 工作区（2026-12-31 整理后）

- **后续研发时使用的工作副本（`~/<repo>`）**：Revisit 中在 `~/chk` 的 8 个——onlybrains、dojo、praxis2、helpagent、autofe、flashdb、tiny-llm-eval-factors、auto_maintain_bench；Pending Development 的 3 个——semanticZoom、monopoly12、hypermaker。已从 `~/chk` 移到用户主目录；SSOT 修订已本地提交，未推送。
- **`/mnt/d/vibe/<repo>` 的既有工作副本**：squish、pelican-lab、ergon、backseat、superindividual、socraticMirror（Revisit）；agentic-animation、learn_draw、noosphere、approvedByGod、nomos（On Hold 等）。未迁移。
- **其余项目只保存在 GitHub**（私有的 H 组在私有远端；公开项目在各自公开远端）：本地无副本，需要时重新 clone（见 README 与各仓库远端）。`~/chk` 临时工作区已删除；完整事实库的私有归档在 `~/vibe-private/`。

---

## 维护

改状态只动本表（并保持上面的「按状态看」计数一致）；改事实先改 `FACT.md` 再改本表摘要。规则见 [AGENTS.md](AGENTS.md)。自检：`python3 -B _tools/check_index.py`。
