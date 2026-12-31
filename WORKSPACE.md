# VIBE 工作区

VIBE 的仓库名为 `auto-dead-serious`。在同一个工作目录下，VIBE 与各项目平级。每个仓库独立管理版本、依赖、测试和发布。获取 VIBE 只会取得总览与维护工具。

## 布局

```text
vibe/
├── auto-dead-serious/
│   ├── PROJECTS.md
│   ├── _docs/
│   ├── _scripts/
│   ├── _tests/
│   └── _tools/
├── autofe/
└── pathlm/
```

示例中的两个项目按需获取。VIBE 的 `_docs/` 保存文档和[历史横评](_docs/result/catalogue-redesign/README.md)。`_scripts/`、`_tests/`、`_tools/` 分别保存生成脚本、测试和辅助工具。本机的 `_dashboard/` 提供 Studio，`_local/` 存放私有资料，保持 Git 忽略。

## 检出项目

在选定的工作目录中运行以下命令。已有同名目录时先检查远端、分支和未提交的工作，跳过对应的克隆命令。

```sh
git clone https://github.com/ZisIsNotZis/auto-dead-serious.git
git clone https://github.com/ZisIsNotZis/autofe.git
git -C autofe remote -v
git -C autofe status --short --branch
```

[项目索引](PROJECTS.md)中的仓库名指向项目主页。要体验特定版本，请用该行的下载或复现入口。默认分支可能与交付版本不同。例如，单独验证 AutoFE 离线版时，可以在工作目录下新建一个独立检出。

```sh
git clone --branch archive/offline-compare-311c7e1b --single-branch https://github.com/ZisIsNotZis/autofe.git autofe-example
git -C autofe-example rev-parse HEAD
```

核对输出与索引中的版本一致，再按 `autofe-example/delivery/compare/README.md` 操作。也可以直接从索引下载离线包。

## 验收入口

在 VIBE 仓库内检查公开目录和历史横评。历史评审测试需要完整的 VIBE 提交历史，无需安装其他项目。

```sh
python3 -B _tools/scope.py --check
python3 -B -m unittest discover -s _tests
```

验证产品时，从用户能取得的版本完成实际任务，再检查重新打开后的使用情况。研究项目要给出证据、复算方法和适用范围。目录检查只覆盖索引和版本记录。

## 项目生命周期

1. 立项时在独立项目仓库记录目标和使用入口。VIBE 用[项目索引](PROJECTS.md)连接公开仓库、成果、证据和固定版本。私人资料和未公开的项目身份只保存在本机。
2. 交付时核对原目标、用户反馈、负责人结论和剩余限制。按原权限和可见性推送到原仓库，重新取回交付版本，确认源码、数据和成果可恢复。保留历史版本与横评依据。
3. 更新 VIBE 的目录和 Studio 入口，验证预览、下载和恢复路径。按授权推送目录并回读核对。项目仓库和 VIBE 分别提交。
4. 迁移或回收前先确认写入者、会话和后台任务已交接退出。检查分支、标签、未跟踪与忽略文件、独有资料及外部引用。仅清理已完成、可恢复、没有独有内容或使用依赖的副本。保留其他副本及原因，再检查入口和释放空间。
