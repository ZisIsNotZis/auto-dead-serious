# VIBE Studio

**目标** 让用户在一个本机页面找回长期项目的初衷、作品、结论和证据，选定项目后在自己的独立 Pi 或 Codex 会话里接手。

## 使用边界

只阅览和本机记录。没有活动监控、任务分发、模型调用或自动恢复。旧 wave、会话、负责人和 GPU 等待信息只供历史核对。不得启动旧转交程序、投递消息、依据旧记录重开项目或恢复中央调度。用户明确停止的项目保持原范围。

已完成须有回答原问题的结论、证据和边界，可信的否定答案也能成立。其余有缺口的项目在 [未完成项目](http://127.0.0.1:18765/#unfinished) 查看。旧验收未通过只保留尝试事实。历史资料、已退役、已替代和有证据的不可行结论分别保留。版本判断只覆盖对应交付。本机保存不会触发任何工作。

## 资料和迁移

Studio 所在仓库与独立项目平级。公开 PROJECTS.md 给出链接。私有 _local/map.json 的精确项目名是跨版本身份。_local/studio-archive.json 保留目标、成果、结论和证据摘要。_local/studio/ 保存卡片、art 预览、media 视频、downloads 附件和 pins.json 摘要。私有目录整体保留，禁止提交或发布。更新留存附件时先核对授权和 SHA-256，使用固定文件名，禁止沿符号链接读取。HTML 仅供下载。

handoff.py 仅按精确项目名读取当前用户 ~/.local/state/vibe/transfer 下的同名 JSON。核对 name、repo、visibility、commit，拒绝跨目录、符号链接和 comp 前缀。使用同级目录的 HANDOFF.md 或 AGENTS.md，旧 path、notes 和会话定位均不投影。缺资料时展示留存内容并说明工作区未找到，不猜测目录。交接登记随新增记录更新，重启无需绑定任何会话。

## 恢复和验证

见 [交接页](HANDOFF.md)。正式数据只读核验，所有反馈写入和版本决定测试均用隔离夹具。WSL 仅可显式无头，先核查脚本，移除 DISPLAY 和 WAYLAND_DISPLAY，仅使用 chrome-headless-shell，禁止有头回退。

## 外部对照

[桌面工作台](https://learn.chatgpt.com/docs/features) 可管理对话。Studio 用项目身份串联作品、证据和独立交接文档，需要保管本机档案。未比较真实使用耗时。
