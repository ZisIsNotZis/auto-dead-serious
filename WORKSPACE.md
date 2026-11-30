# Vibe 工作区

[项目总索引](PROJECTS.md)是当前状态与顺序的入口。[横向比较与评分](docs/result/catalogue-redesign/README.md)保留原评审所依据的固定版本。分数变化需要新证据，项目移出子模块本身不改分。

## 检出与迁移

```sh
git clone https://github.com/ZisIsNotZis/auto-dead-serious.git vibe
cd vibe
```

父仓固定仍有开放范围的公开项目，包含暂缓项目。按[项目总索引](PROJECTS.md)选择本批项目，再用下面的命令分别检出。输入的是父仓中的路径，可以用 `git submodule status` 核对。每个子模块都有独立 Git 历史、版本和工作树。本地目录名可与 GitHub 仓库名不同，身份以 `.gitmodules` 的 URL 为准。

```sh
printf '要检出的项目路径：'
IFS= read -r project
if [ -n "$project" ]; then
  git submodule update --init --depth 1 -- "$project"
fi
```

已有工作区先检查每个子目录的未提交文件、未跟踪材料、只存在于本地的分支和远端差异。接入父仓时保留原有子目录及本地运行数据。不要在有本地工作时用 `git submodule update --force` 或清理工具覆盖它们。`git submodule status` 的加号通常表示子目录正在另一个提交上，先查实际状态再调整父仓的固定版本。

## 怎么推进

按 [总索引](PROJECTS.md) 选择项目，优先完成已有可验收切片，再推进短、独立、能端到端验收的工作。长期研究按可发布的里程碑推进。需要接手尚未检出的项目时，先初始化选中的子模块，再为它登记目标。暂缓项目保留子模块固定版本。

Praxis2 的根负责人按实际容量、套餐额度、付费速率和交付优先级决定同时调度哪些项目。`PRAXIS2_MAX_CONCURRENT_TURNS` 约束同时运行的模型轮次。可据此将更多项目保持在调度范围内，由 Harness 接续轮次。

每个项目先跑真实入口，记录验收范围、产物、复现方式、结果和仍开放的限制。维护者更新 README 的状态和 GitHub 简介，随后独立复核。已交付的阶段可以在 README 中标明其范围，整项目状态仍可能是进行中。

## 完成与移出

确认完整范围已达成后，在项目根目录新增 `COMPLETION.md`。记下日期、验收范围、入口与命令、结果、证据链接及已知限制。README 第一屏写清完成范围并链接此标记。GitHub 简介使用 `Completed:` 后接实际交付物。被另一项目取代、暂缓和历史归档沿用各自状态。

先推送项目交付，再用独立目录从远端取回固定提交，打开真实产物或执行验收。然后在总索引的完成区记录固定提交和证据链接，在父仓移除对应子模块。原目录只有在独有文件、分支及运行数据都已确认可恢复后才清理。
