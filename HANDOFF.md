# VIBE 接手入口

这里维护项目索引和 Studio。其他项目由用户在各自目录独立使用 Pi 或 Codex 维护。先读 [AGENTS.md](AGENTS.md)，再看[工作区](WORKSPACE.md)与 [Studio 运行说明](_dashboard/README.md)。

从 [PROJECTS.md](PROJECTS.md) 查公开入口。完整的本机资料保存在 Git 忽略的 `_local/` 中，迁移时保留它，不公开上传。已归档项目不要求本地检出。需要接手某个项目时，进入对应仓库，阅读那里的 AGENTS.md 和 HANDOFF.md，先确认工作区及原始资料，再从断点继续。

本机 Studio 使用回环地址 [127.0.0.1:18765](http://127.0.0.1:18765/)。服务已运行就复用。公开仓库不含本机私有数据。维护目录时运行工作区说明中的检查，修改 Studio 时另运行其测试。

## 独立项目

仓库链接指向当前版本，交接链接固定在转交时的版本。

### 未完成，已暂停

- [learn_draw](https://github.com/ZisIsNotZis/learn_draw) · [交接](https://github.com/ZisIsNotZis/learn_draw/blob/562441699956ee3100ce685333d14283f6ba4994/HANDOFF.md)　从临摹走向独立绘画
- [socraticMirror](https://github.com/ZisIsNotZis/socraticMirror) · [交接](https://github.com/ZisIsNotZis/socraticMirror/blob/f2c7ce93717e782da5efe3650dd57cb30fbb6e99/HANDOFF.md)　检验推理地图对陌生任务的预测
- [ergon](https://github.com/ZisIsNotZis/ergon) · [交接](https://github.com/ZisIsNotZis/ergon/blob/3873e5561e465d646fdbfb0ba707e5b05349e8e3/HANDOFF.md)　让人放心委托日常工作
- [agentic-animation](https://github.com/ZisIsNotZis/agentic-animation) · [交接](https://github.com/ZisIsNotZis/agentic-animation/blob/9bd9e658f89b1d422ae981b2e7491ac412ece8bd/HANDOFF.md)　小模型独立制作中文动画
- [backseat](https://github.com/ZisIsNotZis/backseat) · [交接](https://github.com/ZisIsNotZis/backseat/blob/8564361decb8e2fa7131c0a97416fec7d47688c9/HANDOFF.md)　端侧助手适时提醒
- [nomos](https://github.com/ZisIsNotZis/nomos) · [交接](https://github.com/ZisIsNotZis/nomos/blob/6a1bd87f585328fb1a604902045ce1b3e5977637/HANDOFF.md)　小模型内化复杂工作方法
- [noosphere](https://github.com/ZisIsNotZis/noosphere) · [交接](https://github.com/ZisIsNotZis/noosphere/blob/c0e1eb8f2c60d50ee32af72494cf0ed087546f95/HANDOFF.md)　群体能否自主积累文化和知识
- [superindividual](https://github.com/ZisIsNotZis/superindividual) · [交接](https://github.com/ZisIsNotZis/superindividual/blob/5c2831b2235e62ac465d5d51f6139e5a5ed714b3/HANDOFF.md)　持续思考的多人私人助手
- [praxis2](https://github.com/ZisIsNotZis/praxis2) · [交接](https://github.com/ZisIsNotZis/praxis2/blob/34e86c1dca5fa8c8388c38b3dd46d6fd9a0f9fa1/HANDOFF.md)　中小模型独立推进长期项目
- [pelican-lab](https://github.com/ZisIsNotZis/pelican-lab) · [交接](https://github.com/ZisIsNotZis/pelican-lab/blob/847a0809a32175f3a775ffec0c0f23f85dce0303/HANDOFF.md)　通用短前缀对千问交付的影响

### 已有结论，单列供复看

- [squish](https://github.com/ZisIsNotZis/squish) · [交接](https://github.com/ZisIsNotZis/squish/blob/1195af59a12d0075330ed8c995539cad6d270ffc/HANDOFF.md)　将固定模型编译为最小等价电路
- [approvedByGod](https://github.com/ZisIsNotZis/approvedByGod)　追踪六个智能体如何改变彼此和环境
- [onlybrains](https://github.com/ZisIsNotZis/onlybrains) · [交接](https://github.com/ZisIsNotZis/onlybrains/blob/eaf22fdc0116d3c169393be99ac6c7f8b575413b/HANDOFF.md)　分离记忆、分工和交流的贡献

### 已回收本地工作区的公开版本

- [cross](https://github.com/ZisIsNotZis/cross/tree/e546836b07c1eb580c7a2ad39878acb5ee7656da)
- [gemmNn](https://github.com/ZisIsNotZis/gemmNn/tree/70c0a948ad41af217a619008a7958f4dabe1a2e3)
- [dimentionalTypography](https://github.com/ZisIsNotZis/dimentionalTypography/tree/a7a289986598e6d1e71c8162b13c87039e9c4cb1)
- [justShutItDown](https://github.com/ZisIsNotZis/justShutItDown/tree/ba18f95d8950fd4e1679490f6e541894f1cea73f)
- [monoshot](https://github.com/ZisIsNotZis/monoshot/tree/8dbd25994cff2e568f5821000afe2207d9392290)
