# character-holo-flow-card

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**人物周邊典藏流麻閃光卡 / character holo-flow card**

[English](README.en.md) · [简体中文](README.md) · **繁體中文**

一個 DSH skill，用來製作自包含的 3D 典藏卡：一張人物立繪素材、一張背景、一圈金邊，
再加上兩組帶景深、視差與材質質感的流麻粒子。

![範例卡片：青竹小軒 · 韓立 · 典藏版](docs/preview.gif)

> 範例卡片「青竹小軒 · 韓立 · 典藏版」由本 skill 製作；立繪為作者同人習作，
> 僅用於展示效果，詳見 [`NOTICE.md`](NOTICE.md)。

> v0.3 —— 去背、素材準備、瀏覽器 viewer、打包流程皆已實作。
> v0.2 → v0.3 的功能差異見 [`CHANGELOG.md`](CHANGELOG.md)。

## 產出內容

- 2:3 直式卡片，每層 1024×1536
- 實心 alpha 的人物去背圖，帶一圈細金邊／銀邊
- 主體、背景、文字、線稿四個圖層
- A/B 兩組特效，閃光速度可獨立調整
- 景深面板：整體縮放、主體景深、特效景深、背景景深
- 流麻面板：金邊流速、A/B 閃光、落下速度、密度
- 7 種材質：珠光 / 銀箔 / 燙金 / 原畫 + 竹青 / 墨玉 / 紫霞
- 靜態／動態切換、正面下載、全解析度截圖
- 一個自包含 HTML 檔案，可離線直接開啟

## 範例

用本 skill 製作的範例卡片「青竹小軒 · 韓立 · 典藏版」：

**頁面效果**（景深／流麻面板、材質工坊、正反面切換）：

![頁面效果](docs/preview.png)

**3D 渲染圖**：

![3D 渲染](docs/hero-render.jpg)

## 環境需求

| 依賴 | 說明 |
|---|---|
| Python 3.10+ | 腳本使用 `numpy`、`Pillow`、`opencv-python` |
| Node.js 22+ | `verify_ui.mjs` 使用內建 `WebSocket`，無需 npm install |
| Blender 4.2.1 | 透過 `--blender` 傳入；Windows/Linux 路徑不同 |
| Edge 或 Chrome | 瀏覽器驗收；預設測試環境是 Edge |
| 網路（選用） | A2 的 Wikimedia 檢索；核心建置不需要 |

```powershell
python -m pip install -r requirements.txt
```

## 安裝為 DSH skill

複製（clone）倉庫時，讓資料夾名稱等於 skill 名稱：

```powershell
git clone https://github.com/down-up-cn/character-holo-flow-card.git .dsh/skills/character-holo-flow-card
```

skill 的 frontmatter 在 `SKILL.md` 裡；**資料夾名稱與 `name` 欄位都必須是**
`character-holo-flow-card`。

## 快速開始

```powershell
# 1. 用通用設定建立專案
copy templates\card.json <project>\card.json

# 2. 把提供的／原始參考圖放在這裡
#    <project>\01_input\reference.png

# 3. 去背（優先使用已提供的 alpha PNG；GrabCut 作為備援）
python scripts\cutout_opencv.py --input <project>\01_input\reference.png `
  --out <project>\01_input\character-cutout.png `
  --report <project>\01_input\cutout-report.json

# 4. 產生圖層 + RuiC 卡片設定
python scripts\prepare_assets.py --project <project>

# 5. 建置、跑 33 項基礎檢查 + 12 項 UI 檢查、打包單一 HTML
python scripts\build.py --project <project> --blender D:\Blender\blender.exe --skip-render
```

若鞋／腿偏淺色需要補色，走 rough-mask 流程，並可選擇性指定細節補色區域：

```powershell
python scripts\rough_refine.py --reference <project>\01_input\reference.png `
  --cutout <project>\01_input\character-cutout.png `
  --mask <project>\01_input\rough-mask.png `
  --out <project>\01_input\character-cutout.png `
  --fill-zone 300,1330,405,1470
```

產物輸出到 `<project>\05_out\`，包含一個 HTML、驗收截圖與 `report.json`。

## 目錄結構

```text
character-holo-flow-card/
├─ SKILL.md                 # agent 工作流、關卡、P0 規則
├─ README.md                # 簡體中文說明（預設首頁）
├─ README.en.md             # 英文說明
├─ README.zh-TW.md          # 繁體中文說明（本文件）
├─ CHANGELOG.md
├─ requirements.txt
├─ LICENSE
├─ NOTICE.md
├─ templates/card.json      # 通用專案設定
├─ docs/                    # README 範例圖（同人習作，僅作展示）
├─ references/              # 工作流、設計規則、疑難排解
├─ scripts/                 # 去背、取景、素材、viewer、驗收
└─ vendor/ruic/             # MIT 授權的 viewer/Blender 基礎程式碼
```

## 驗收

- 基礎 viewer：**33/33**
- UI：**12/12** —— 背面可見、面板開關、5 個流麻滑桿、兩個重置、
  動效開關、竹青／墨玉／紫霞材質、材質名稱／互斥
- 瀏覽器檢查需要可執行的 Edge/Chrome，由 `build.py` 啟動

## A2 取景（scenery）

`scripts/fetch_scenery.py` 會檢索 Wikimedia Commons，只篩選
CC0 / 公有領域 / CC BY / CC BY-SA 的圖片，並記錄作者與授權中繼資料。
此功能為選用，且依賴網路。若使用自行提供的圖片：

```powershell
python scripts\extract_scenery.py --project <project> --image <file> --group a --edge gold
```

## 素材與授權

- **skill 本身不附帶任何角色原圖、同人素材、字型或印章。**
  產生的卡片素材屬於使用者自己的專案。
- `docs/` 下的範例圖（`preview.gif`、`preview.png`、`hero-render.jpg`）
  是**作者的同人習作**，僅用於展示本 skill 的產出效果，
  不屬於 skill 的可重複使用素材；其中角色與作品的版權歸原作者及權利方所有。
  詳見 [`NOTICE.md`](NOTICE.md)。
- `vendor/ruic/` 下的 viewer/Blender 基礎程式碼是 **HRuiCcc** 的 MIT 授權作品；
  原始聲明保留在 `vendor/ruic/LICENSE`（`Copyright (c) 2026 HRuiCcc`），
  並在 `NOTICE.md` 中說明。
- 本 skill 自身程式碼為 MIT，`Copyright (c) 2026 down-up-cn`；見 `LICENSE`。

建議先讀：

1. `SKILL.md`
2. `references/workflow.md`
3. `references/design-rules.md`
4. `templates/card.json`
