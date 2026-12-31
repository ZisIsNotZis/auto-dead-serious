# Auto Dead Serious 🧱

[English](README.md) | 简体中文

[项目现状与验收证据](PROJECTS.md) · [工作区说明](WORKSPACE.md) · [历史评审与评分](_docs/result/catalogue-redesign/README.md)

VIBE（`auto-dead-serious`）与各项目位于同一层目录。按[检出说明](WORKSPACE.md#检出项目)单独获取需要的项目。各仓库保留自己的历史和工具链。

**当前工作入口：** 使用本机 [VIBE Studio](http://127.0.0.1:18765/) 查看项目目标、结果、证据和待解决差距。下方目录是历史评审快照，不代表项目实时状态。

**适合谁：** 想判断作者到底能不能把东西做出来的人——合作者、招聘方的读者、只想看源码不想看推销的工程师。
**不适合谁：** 这不是包仓库，不是统一构建的 monorepo，也不承诺任何项目可用在生产环境。每个项目拥有自己的工具链、许可证、测试和发布路径。

[![许可证](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)
[![贡献指南](https://img.shields.io/badge/docs-contributing-0f766e)](CONTRIBUTING.md)

![作品集中的四个项目](_docs/media/showcase.jpg)

*从左到右：VibeOS、Raid Calc、Pelican Bike、AutoFE——各自仓库里已提交截图的裁切，不是为本页渲染的图。*

## 历史评审快照

<!-- BEGIN GENERATED SHOWCASE -->
| 项目 | 是什么 | 状态 | 推荐度 | 想法 | 已实现 | 潜力 | 完成度 |
|---|---|---|---:|---:|---:|---:|---:|
| [helpagent](_docs/result/catalogue-redesign/README.md#helpagent) | A completed research campaign and harness measuring a fixed small local model in bounded… | 单次交付 | 7.6 | 7.7 | 7 | 7.2 | 9 |
| [auto_maintain_bench](_docs/result/catalogue-redesign/README.md#auto-maintain-bench) | A benchmark for small language models diagnosing and maintaining Linux hosts through constrained bash… | 可用 | 6.8 | 7.0 | 6 | 6.4 | 8 |
| [agentic-animation](_docs/result/catalogue-redesign/README.md#agentic-animation) | A local, project-agnostic pipeline for structured-story input, code-driven 2D puppet motion, replaceable… | 可用 | 6.8 | 6.3 | 7 | 6.0 | 7 |
| [murderMysteryGame](_docs/result/catalogue-redesign/README.md#murdermysterygame) | 《寿宴》 is a printable six-player-and-host mystery-game POC with role booklets, host instructions, clue cards,… | 单次交付 | 6.5 | 7.0 | 6 | 5.2 | 7 |
| [fat_kakeya_needle](_docs/result/catalogue-redesign/README.md#fat-kakeya-needle) | A mathematical and computational research workbench on minimizing the swept area of a 1×ε rectangle during a… | 原型 | 6.3 | 7.3 | 5 | 5.6 | 6 |
| [raid_calc](_docs/result/catalogue-redesign/README.md#raid-calc) | Offline browser calculator for expected data loss over time in arbitrarily nested storage pools, with a CTMC… | 单次交付 | 5.9 | 6.0 | 6 | 4.5 | 8 |
| [aps](_docs/result/catalogue-redesign/README.md#aps) | An experimental local planning workbench that models manufacturing item flows, compiles constraints,… | 原型 | 5.8 | 5.3 | 6 | 5.2 | 7 |
| [dojo](_docs/result/catalogue-redesign/README.md#dojo) | A local CLI and SQLite proof of concept for storing revisable, sourced discussion candidates, alternatives,… | 原型 | 5.8 | 6.3 | 5 | 4.9 | 6 |

**70 个历史评审项目**：5 可用 · 33 原型 · 1 仅设计 · 18 单次交付 · 9 归档 · 4 私有。其中 52 行仍是首轮估计。

项目描述沿用各仓库的英文原文，避免同一事实出现两份译文。

全部 70 个历史评审项目，每项都写明能实际看到什么、每个数字怎么来的、哪些尚未验证、评分如何变化：[**打开作品总览**](_docs/result/catalogue-redesign/README.md)。所有分数是基于书面证据的 0–10 序数判断估计，不是测量，量表定义见该页。

<!-- 由 _scripts/catalogue_final.py 从 assessments.json 生成。请改评分，不要改这段。 -->
<!-- END GENERATED SHOWCASE -->

## 快速开始

从[项目总索引](PROJECTS.md)查看已验证的效果、使用入口和剩余限制。[工作区说明](WORKSPACE.md)说明如何接入本地工作与完成验收。

```sh
git clone https://github.com/ZisIsNotZis/auto-dead-serious.git vibe
cd vibe
```

评分基于历史固定版本。重建表格请运行 `python3 _scripts/catalogue_final.py`。

## 状态与限制

- **本页每个分数都是依据书面证据给出的 0–10 序数判断估计。** 没有任何构建、测试、渲染或模型运行作为支撑，没有一个是测量值。
- **70 行中有 52 行未复核。** 它们保留首轮估计，只有复核过的行会在“评分轨迹”里注明。
- 已发布的作品总览逐项写明：访客实际能看到什么、每个维度怎么得出、哪些尚未验证、评分如何变化——[打开总览](_docs/result/catalogue-redesign/README.md)。
- 本页图片均来自项目仓库中已提交文件的裁切，并标注来源；没有为本页渲染、摆拍或修图。

## 如何阅读本工作区

项目目标、当前决策、证据和限制以各项目自己的记录为准。历史评审目录说明其评估依据和日期。使用评分或旧 README 判断当前状态前，应核对其链接的来源和版本。

## 范围与贡献

VIBE 维护项目索引和版本链接。贡献前请阅读[贡献说明](CONTRIBUTING.md)和对应项目的说明。对外发布需要另行授权。

## 许可证

本汇总仓库的原创材料采用 AGPL-3.0-only。项目仓库保留各自许可证；复用前请逐个检查。
