---
name: character-holo-flow-card
description: 人物周边典藏流麻闪光卡（holo-flow card）：从人物参考图抠出立绘，提取背景景物或生成几何流麻，制作带景深、金边流光、静态/动态流麻面板的 3D 闪光卡网页。Use when the user asks for a character merchandise card, 人物周边, 典藏卡, 流麻闪光卡, holo-flow card, or a character card with flowing background particles.
---

# Character Holo-Flow Card

Build a collector's-edition character card: one character cutout, one background, gold rim, and holo-flow particles that fall through the card with per-piece motion. The result is a self-contained 3D card webpage that can be sent to someone and opened offline.

This is **v0.3**: the input, preparation, viewer injection and packaging scripts are implemented. The vendored viewer/Blender base is in `vendor/ruic/` under its MIT license. See `CHANGELOG.md` for the v0.2 → v0.3 feature diff. Always inspect the output; a green script is not a visual review.

## What it produces

- A 2:3 portrait card, normally 1024×1536 per layer.
- `subject.png`: solid-alpha character cutout with a thin gold rim.
- `background.png`: opaque scene, default **focus** mode — darker behind the character, brighter around the window/scenery.
- `lineart.png`: contours plus a solid character mask in the alpha channel.
- `text.png`: title, subtitle, seal, card furniture.
- `effects` sprites: scenery extracted from the reference, or geometric fallback shapes.
- A Three.js/Blender-built 3D card page with:
  - pointer/tilt parallax
  - running gold rim
  - per-piece CPU holo-flow (fall + sway + variable speed + density)
  - static/dynamic toggle
  - depth panel + flow panel, both with reset
  - front-PNG download and 3D screenshot
- A single-file HTML, a flat front PNG, a render, and a verification report.

## Non-negotiables

1. **Character alpha is solid.** Fill holes, close small gaps, dilate 1 px, feather only ~1 px. Never ship a semi-transparent body that lets the background ghost through.
2. **The subject is cut out, not painted onto the background.** Keep real alpha; the gold rim is derived from that alpha.
3. **Holo-flow is per-piece CPU animation.** Do not translate the whole effects texture. Each leaf/petal/shape has its own position, speed, sway phase, rotation and respawn.
4. **Particles never land on the character.** Erase them with the solid character mask every frame.
5. **Spawn across the full card height.** Do not leave a blank band at the top; respawn above the top edge and wrap.
6. **Static mode stops positions only.** Breathing/flicker continues; no falling, no drift.
7. **Two flow groups at most, A/B.** They may have different flash speeds. If the chosen scenery is one group, collapse the second slider.
8. **Flow panel is a first-class feature.** It must contain: gold speed, flow-A flash, flow-B flash, fall speed, density, plus reset.
9. **No new card designs in P0.** Keep the collector-edition page; do not add scroll-unroll intros, lore popups, AR, card stacks, or a redesigned back.
10. **No fandom assets in the skill.** Character art, scenery, seals and fonts belong to the user's project. The skill ships only code, docs, placeholders and a geometric fallback.

## Inputs

Required:

| input | notes |
|---|---|
| `character` | A character image. A transparent PNG is ideal; a JPG/photo is accepted and routed through the cutout ladder. |
| `reference` | The scene/background image. Usually the same source as the character. Used for background, scenery extraction and B-mode palette sampling. |
| `name` | Character name. |
| `title` | Work / series / card title. Free text; no IP assumptions. |
| `subtitle` | One line of copy. Optional. |

Optional:

| input | notes |
|---|---|
| `seal_text` | One character for the seal. If omitted, resolve via the seal decision tree. |
| `seal_image` | A ready-made seal PNG. Overrides text. |
| `scenery` | Uploader-provided scenery reference or already-cut sprites. |
| `theme` | A free-text label; default `auto`. Do not assume bamboo/petals. |
| `brand` | House/collection label. Default `典藏`. |
| `back` | Optional back artwork. The RuiC procedural back is used by default; set `ui.back: false` to hide the control. |

## Autonomy

This is decision autonomy, not file-sandbox permission.

- `ask` (default): stop at each gate and wait for an answer. Do not silently choose.
- `full`: only when the uploader explicitly says “你全权决定 / 不用问我 / 按默认走”. Then:
  - use reference scenery if found;
  - if no scenery, choose geometric fallback **B** automatically and say so;
  - choose a single seal character **A1** automatically;
  - still ask for explicit consent before uploading anything to a third-party service such as cutoutly.

`full` never means “upload private images without asking”.

## Workflow

### 0. Intake and permissions

1. Collect character, reference, name/title/subtitle.
2. Ask whether the uploader permits using scenery from the character reference as holo-flow. If `full`, treat that as yes, but state it in the report.
3. Ask whether the uploader permits a third-party cutout service if needed. Keep the default local.
4. Write `card.json` from `templates/card.json`.

### 1. Character cutout

The requirement is on **output alpha**, not on the input already having alpha. A raw JPG/photo is accepted, but the final character layer must be a real, solid RGBA cutout.

Try methods in this order:

1. **Transparent PNG already supplied** — validate and use it.
2. **OpenCV local cutout** — default for JPG/photo; the agent does the work, no upload.
3. **cutoutly refinement** — if OpenCV edges are poor and the uploader agrees to the upload. Try browser automation best-effort; if the site requires login/captcha or breaks, ask the uploader to use <https://cutoutly.com/app> manually.
4. **Uploader refinement** — transparent PNG returned by the uploader.

OpenCV is usually the easiest path for the agent; cutoutly is the higher-quality refinement path; a hand-refined transparent PNG is best. Quality is not negotiable:

- transparent fraction is plausible (usually 5–80%);
- no opaque rectangular corners;
- no broad white/colored halo around hair or hem;
- no large accidental holes in the body;
- the subject is centered and aligned to the 1024×1536 canvas.

If the alpha gate fails, do not continue. Ask for a refined cutout.

### 2. Background

Default `focus`:

- soft-fill the character region from the reference;
- blur lightly (do not erase the window/scenery);
- darken the character zone, lift the outer scenery;
- default inner darkening `0.52`, outer lift `0.10`, vignette `0.38`;
- keep the original scene readable. Do not replace it with a flat gradient block.

`soft` is an allowed alternate mode; `focus` is the collector's-edition default.

### 3. Scenery decision tree

Ask before extracting. Only use **background** regions; exclude the character, face, hands, clothing, text, logos and watermarks.

1. Run OpenCV candidate detection on the background:
   - flowers, petals, leaves, branches, grass, snow, rain, light motes, feathers, paper/ink marks;
   - rank by isolation, sharpness and silhouette quality;
   - produce 3–5 candidate crops.
2. If candidates exist:
   - `ask`: show them and let the uploader choose;
   - `full`: pick the cleanest and state the choice.
3. If no suitable candidate, or permission was refused:
   - `ask`: **stop and block** on A/B.
   - `full`: choose **B** automatically and state that A is available on request.
4. A — uploader-specified scenery:
   - A1: uploader uploads a scenery reference (recommended);
   - A2: agent searches the web for matching imagery. Use only CC0/public-domain/explicitly licensed sources; no watermarks or unclear licenses. If nothing suitable is found, return to A/B.
5. B — geometric fallback:
   - shapes: diamond, ring, bar, dot, star (pick 2–4);
   - palette: **sample from the reference/character image** (median + k-means dominant colors);
   - optional thin gold/silver edge;
   - no image search, no fandom motif.

Scenery must be cut with real alpha, edge-decontaminated, and given a 1 px gold or silver rim only if it matches the card. Do not use rectangular crops.

### 4. Seal

`full` mode: choose a suitable single character (A1) automatically.

`ask` mode:

- A — one character:
  - A1: agent suggests a character;
  - A2: uploader supplies a character.
- B — a cultural seal image:
  - uploader supplies a PNG;
  - a generator such as <http://www.nicetool.net/Tool.php?Id=943> can be used (four characters max).

If B is chosen but no image arrives, return to **A** and let the uploader choose A1 or A2. Do not silently substitute a generated seal.

### 5. Layer preparation

- **Subject**: solid alpha, 2 px gold rim + soft glow; keep the original colors.
- **Background**: focus/soft treatment; opaque.
- **Lineart**: edge pass from the subject plus a solid character mask in the alpha channel.
- **Text**: title, subtitle, seal, edition/serial, small furniture; true alpha.
- **Sprites**: extracted scenery or geometric shapes; per-group assignment A/B; optional gold/silver rims; random-looking but non-overlapping placement is handled by the runtime, not by a static pile.
- **Effects texture**: may exist for Blender/fallback, but the browser's per-piece canvas is authoritative.

### 6. Build

Use the vendored viewer/Blender pipeline. Keep the current collector-edition page and controls:

- brand, collection index, front/back; RuiC procedural back by default, hide only with `ui.back: false`;
- finish swatches and gloss; 珠光 / 银箔 / 烫金 / 原画 plus 竹青 / 墨玉 / 紫霞 (uFinish 4/5/6);
- depth panel: scale, subject depth, effects depth, background depth;
- flow panel: gold speed, A flash, B flash, fall speed, density;
- reset on both panels; saving was intentionally removed because `file://` storage is per-file and too fragile;
- motion toggle, front download, screenshot, reduced-motion support.

The shader handles the gold rim and A/B breathing. The CPU canvas handles fall, sway, variable speed, density and character clipping. Do not reintroduce whole-texture scrolling.

### 7. Package and verify

- Build a single HTML with inlined images, GLB, CSS, JS, sprites and mask.
- Output a flat front PNG, a render, and `verification/report.json`.
- Required checks:
  - base asset/viewer checks (the RuiC-derived 33-check suite or equivalent);
  - both panels open/close; both reset to the documented defaults;
  - five flow sliders update their uniforms/settings;
  - static/dynamic changes `uMotion` and the label;
  - CPU texture is 1024×1536;
  - no console errors, no failed assets, no horizontal overflow at 390 px;
  - reduced motion keeps the card still;
  - visually inspect the front, both tilts and the back.
- ZIP is optional; the single HTML is the primary deliverable.

## Defaults

| thing | default |
|---|---|
| canvas | 1024×1536 |
| background | `focus`, innerDark 0.52, outerLift 0.10 |
| gold | 2 px, `#d8b45f`, speed 1.0 |
| flow count | 40 A + 48 B (or 88 total if one group) |
| density | 0.80 |
| fall speed | 1.00 |
| motion | dynamic |
| panels | depth + flow, both reset |
| front download | on |
| ZIP | off |

## Project layout

```text
<project>/
  01_input/
    character.png | character.jpg
    reference.jpg
  02_assets/
    subject.png
    background.png
    lineart.png
    text.png
    effects.png
    sprites/
      group-a/
      group-b/
  03_build/
    card.blend
    card.glb
    hero.png
  04_web/
    index.html
    style.css
    app.bundle.js
    assets/
  05_out/
    <name>-holo-flow.html
    <name>-front.png
    verification/report.json
  card.json
```

## Scripts

| script | job |
|---|---|
| `scripts/cutout_opencv.py` | supplied-alpha check, local GrabCut/alpha candidate + quality report |
| `scripts/cutout_site.py` | consent-gated cutoutly manual handoff; no fragile automation |
| `scripts/rough_refine.py` | rough-mask GrabCut + union for pale legs/shoes/veils; `--fill-zone x1,y1,x2,y2` repairs missing dark shoe corners/soles |
| `scripts/fetch_scenery.py` | A2 Wikimedia Commons search with license metadata |
| `scripts/detect_scenery.py` | background Canny candidate detection and contact sheet |
| `scripts/extract_scenery.py` | GrabCut/colour-alpha cut, trim, gold/silver rim |
| `scripts/make_geometric.py` | B shapes, palette sampled from the picture |
| `scripts/make_seal.py` | text/image seal resolution |
| `scripts/prepare_assets.py` | subject/background/lineart/text/effects A+B |
| `scripts/build.py` | stage, vendored Blender build, patch, inject, single-file, outputs |
| `scripts/patch_viewer.py` | gold/A/B uniforms, two effect textures |
| `scripts/inject_ui.py` | CPU A/B particles, mask, panels, reset, motion toggle, branding |
| `scripts/make_single.py` | single-file HTML |
| `scripts/verify_ui.mjs` | panels, five sliders, both resets, motion toggle |
| `vendor/ruic/scripts/verify_web.mjs` | base 33-check regression |

## Licensing

- `vendor/ruic/` contains MIT-licensed base code copied from `RuiC-card-skill`; keep `LICENSE` and attribution.
- Generated character art, scenery, seals and fonts belong to the uploader. Do not package them into the skill.
- Do not bundle fandom characters or third-party images.
- A2 web images must be CC0/public domain/explicitly licensed; record the source.
