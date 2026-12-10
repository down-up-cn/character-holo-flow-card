# character-holo-flow-card

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**人物周边典藏流麻闪光卡 / character holo-flow card**

**简体中文** · [English](README.en.md) · [繁體中文](README.zh-TW.md)

一个 DSH skill，用来制作自包含的 3D 典藏卡：一张人物立绘素材、一张背景、一圈金边，
再加两组带景深、视差和材质质感的流麻粒子。

![示例卡片：青竹小轩 · 韩立 · 典藏版](docs/preview.gif)

> 示例卡片「青竹小轩 · 韩立 · 典藏版」由本 skill 制作；立绘为作者同人习作，
> 仅用于展示效果，详见 [`NOTICE.md`](NOTICE.md)。

> v0.3 —— 抠图、素材准备、浏览器 viewer、打包流程均已实现。
> v0.2 → v0.3 的功能差异见 [`CHANGELOG.md`](CHANGELOG.md)。

## 产出内容

- 2:3 竖版卡片，每层 1024×1536
- 实心 alpha 的人物抠图，带一圈细金边/银边
- 主体、背景、文字、线稿四个图层
- A/B 两组特效，闪光速度可独立调节
- 景深面板：整体缩放、主体景深、特效景深、背景景深
- 流麻面板：金边流速、A/B 闪光、下落速度、密度
- 7 种材质：珠光 / 银箔 / 烫金 / 原画 + 竹青 / 墨玉 / 紫霞
- 静态/动态切换、正面下载、全分辨率截图
- 一个自包含 HTML 文件，可离线直接打开

## 示例

用本 skill 制作的示例卡片「青竹小轩 · 韩立 · 典藏版」：

**页面效果**（景深/流麻面板、材质工坊、正反面切换）：

![页面效果](docs/preview.png)

**3D 渲染图**：

![3D 渲染](docs/hero-render.jpg)

## 环境依赖

| 依赖 | 说明 |
|---|---|
| Python 3.10+ | 脚本使用 `numpy`、`Pillow`、`opencv-python` |
| Node.js 22+ | `verify_ui.mjs` 使用内置 `WebSocket`，无需 npm install |
| Blender 4.2.1 | 通过 `--blender` 传入；Windows/Linux 路径不同 |
| Edge 或 Chrome | 浏览器验收；默认测试环境是 Edge |
| 网络（可选） | A2 的 Wikimedia 检索；核心构建不需要 |

```powershell
python -m pip install -r requirements.txt
```

## 安装为 DSH skill

克隆仓库时让文件夹名等于 skill 名：

```powershell
git clone https://github.com/down-up-cn/character-holo-flow-card.git .dsh/skills/character-holo-flow-card
```

skill 的 frontmatter 在 `SKILL.md` 里；**文件夹名和 `name` 字段都必须是**
`character-holo-flow-card`。

## 快速开始

```powershell
# 1. 用通用配置创建项目
copy templates\card.json <project>\card.json

# 2. 把提供的/原始参考图放这里
#    <project>\01_input\reference.png

# 3. 抠图（优先使用已提供的 alpha PNG；GrabCut 作为兜底）
python scripts\cutout_opencv.py --input <project>\01_input\reference.png `
  --out <project>\01_input\character-cutout.png `
  --report <project>\01_input\cutout-report.json

# 4. 生成图层 + RuiC 卡片配置
python scripts\prepare_assets.py --project <project>

# 5. 构建、跑 33 项基础检查 + 12 项 UI 检查、打包单个 HTML
python scripts\build.py --project <project> --blender D:\Blender\blender.exe --skip-render
```

如果鞋/腿偏浅色需要补色，走 rough-mask 流程，并可选地指定细节补色区域：

```powershell
python scripts\rough_refine.py --reference <project>\01_input\reference.png `
  --cutout <project>\01_input\character-cutout.png `
  --mask <project>\01_input\rough-mask.png `
  --out <project>\01_input\character-cutout.png `
  --fill-zone 300,1330,405,1470
```

产物输出到 `<project>\05_out\`，包含一个 HTML、验收截图和 `report.json`。

## 目录结构

```text
character-holo-flow-card/
├─ SKILL.md                 # agent 工作流、关卡、P0 规则
├─ README.md                # 简体中文说明（本文件，默认首页）
├─ README.en.md             # 英文说明
├─ README.zh-TW.md          # 繁体中文说明
├─ CHANGELOG.md
├─ requirements.txt
├─ LICENSE
├─ NOTICE.md
├─ templates/card.json      # 通用项目配置
├─ docs/                    # README 示例图（同人习作，仅作展示）
├─ references/              # 工作流、设计规则、排错
├─ scripts/                 # 抠图、取景、素材、viewer、验收
└─ vendor/ruic/             # MIT 许可的 viewer/Blender 基础代码
```

## 验收

- 基础 viewer：**33/33**
- UI：**12/12** —— 背面可见、面板开关、5 个流麻滑杆、两个重置、
  动效开关、竹青/墨玉/紫霞材质、材质名称/互斥
- 浏览器检查需要可运行的 Edge/Chrome，由 `build.py` 启动

## A2 取景（scenery）

`scripts/fetch_scenery.py` 会检索 Wikimedia Commons，只筛选
CC0 / 公有领域 / CC BY / CC BY-SA 的图片，并记录作者与许可元数据。
该功能可选，且依赖网络。若使用自己提供的图片：

```powershell
python scripts\extract_scenery.py --project <project> --image <file> --group a --edge gold
```

## 素材与许可

- **skill 本身不附带任何角色原图、同人素材、字体或印章。**
  生成的卡片素材属于用户自己的项目。
- `docs/` 下的示例图（`preview.gif`、`preview.png`、`hero-render.jpg`）
  是**作者的同人习作**，仅用于展示本 skill 的产出效果，
  不属于 skill 的可复用素材；其中角色与作品的版权归原作者及权利方所有。
  详见 [`NOTICE.md`](NOTICE.md)。
- `vendor/ruic/` 下的 viewer/Blender 基础代码是 **HRuiCcc** 的 MIT 许可作品；
  原始声明保留在 `vendor/ruic/LICENSE`（`Copyright (c) 2026 HRuiCcc`），
  并在 `NOTICE.md` 中说明。
- 本 skill 自身代码为 MIT，`Copyright (c) 2026 down-up-cn`；见 `LICENSE`。

建议先读：

1. `SKILL.md`
2. `references/workflow.md`
3. `references/design-rules.md`
4. `templates/card.json`
