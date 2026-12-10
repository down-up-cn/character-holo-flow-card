# character-holo-flow-card

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**人物周边典藏流麻闪光卡 / character holo-flow card**

**English** · [简体中文](README.md) · [繁體中文](README.zh-TW.md)

A DSH skill for building a self-contained 3D collector card: one character cutout,
one background, a gold rim, and two groups of holo-flow particles with depth,
parallax and material finishes.

![Sample card: Qingzhu Xiaoxuan · Han Li · Collector's Edition](docs/preview.gif)

> The sample card "Qingzhu Xiaoxuan · Han Li · Collector's Edition" was made with
> this skill; its artwork is the author's fan work, shown for demonstration only.
> See [`NOTICE.md`](NOTICE.md).

> v0.3 — the cutout, preparation, viewer and packaging pipeline is implemented.
> See [`CHANGELOG.md`](CHANGELOG.md) for the v0.2 → v0.3 feature diff.

## What it produces

- 2:3 portrait card, 1024×1536 per layer
- solid-alpha character cutout with a thin gold/silver rim
- subject, background, text and line-art layers
- two effect groups A/B with independent flash speeds
- depth panel: scale, subject depth, effects depth, background depth
- flow panel: gold speed, A/B flash, fall speed, density
- 7 material swatches: 珠光 / 银箔 / 烫金 / 原画 + 竹青 / 墨玉 / 紫霞
- static/dynamic toggle, front download, full-resolution screenshot
- one self-contained HTML file that can be opened offline

## Sample

The sample card "Qingzhu Xiaoxuan · Han Li · Collector's Edition" made with this skill:

**Page** (depth/flow panels, finish workshop, front/back toggle):

![Page](docs/preview.png)

**3D render**:

![3D render](docs/hero-render.jpg)

## Requirements

| Dependency | Notes |
|---|---|
| Python 3.10+ | scripts use `numpy`, `Pillow`, `opencv-python` |
| Node.js 22+ | `verify_ui.mjs` uses the built-in `WebSocket`; no npm install |
| Blender 4.2.1 | passed via `--blender`; Windows/Linux paths vary |
| Edge or Chrome | browser verification; Edge is the tested default |
| Network (optional) | A2 Wikimedia search; not needed for the core build |

```powershell
python -m pip install -r requirements.txt
```

## Install as a DSH skill

Clone the repository so the folder name is the skill name:

```powershell
git clone https://github.com/down-up-cn/character-holo-flow-card.git .dsh/skills/character-holo-flow-card
```

The skill frontmatter is in `SKILL.md`; the folder name and `name` field must both
be `character-holo-flow-card`.

## Quick start

```powershell
# 1. Create a project from the generic config
copy templates\card.json <project>\card.json

# 2. Put the supplied/raw reference here
#    <project>\01_input\reference.png

# 3. Cutout (supplied alpha PNG is preferred; GrabCut is the fallback)
python scripts\cutout_opencv.py --input <project>\01_input\reference.png `
  --out <project>\01_input\character-cutout.png `
  --report <project>\01_input\cutout-report.json

# 4. Build layers + RuiC card config
python scripts\prepare_assets.py --project <project>

# 5. Build, run 33 base checks + 12 UI checks, and package one HTML
python scripts\build.py --project <project> --blender D:\Blender\blender.exe --skip-render
```

For a pale shoe/leg correction, use the rough-mask path and optionally a detail
fill zone:

```powershell
python scripts\rough_refine.py --reference <project>\01_input\reference.png `
  --cutout <project>\01_input\character-cutout.png `
  --mask <project>\01_input\rough-mask.png `
  --out <project>\01_input\character-cutout.png `
  --fill-zone 300,1330,405,1470
```

Outputs land in `<project>\05_out\` as a single HTML plus verification screenshots
and `report.json`.

## Project layout

```text
character-holo-flow-card/
├─ SKILL.md                 # agent workflow, gates, P0 rules
├─ README.md                # Simplified Chinese (default, repo landing page)
├─ README.en.md             # English (this file)
├─ README.zh-TW.md          # Traditional Chinese
├─ CHANGELOG.md
├─ requirements.txt
├─ LICENSE
├─ NOTICE.md
├─ templates/card.json      # generic project config
├─ docs/                    # README sample images (author's fan work, demo only)
├─ references/              # workflow, design rules, troubleshooting
├─ scripts/                 # cutout, scenery, assets, viewer, verification
└─ vendor/ruic/             # MIT-licensed viewer/Blender base
```

## Verification

- base viewer: **33/33**
- UI: **12/12** — back visible, panel toggle, five flow sliders, both resets,
  motion toggle, jade/ink/violet finishes, material labels/exclusivity
- The browser checks need a runnable Edge/Chrome and are started by `build.py`.

## A2 scenery

`scripts/fetch_scenery.py` searches Wikimedia Commons, filters to
CC0 / public domain / CC BY / CC BY-SA, and records author/licence metadata.
It is optional and network-dependent. For a supplied image use:

```powershell
python scripts\extract_scenery.py --project <project> --image <file> --group a --edge gold
```

## Artwork and licensing

- **The skill itself bundles no character artwork, fandom assets, fonts or seals.**
  Generated card assets belong to the user's project.
- The sample images under `docs/` (`preview.gif`, `preview.png`, `hero-render.jpg`)
  are the **author's own fan work**, included only to demonstrate what this skill
  produces. They are not reusable skill assets, and the characters and source
  works remain the property of their respective rights holders. See `NOTICE.md`.
- The viewer/Blender base under `vendor/ruic/` is MIT-licensed work by
  **HRuiCcc**; its original notice is retained at `vendor/ruic/LICENSE`
  (`Copyright (c) 2026 HRuiCcc`) and described in `NOTICE.md`.
- The skill's own code is MIT, `Copyright (c) 2026 down-up-cn`; see `LICENSE`.

Read first:

1. `SKILL.md`
2. `references/workflow.md`
3. `references/design-rules.md`
4. `templates/card.json`
