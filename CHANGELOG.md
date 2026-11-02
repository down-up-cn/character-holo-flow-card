# Changelog

## v0.3 — current

Baseline: v0.2 (collector-edition process, vendored RuiC viewer/Blender,
OpenCV cutout, A/B particle groups, depth panel, four finish swatches).

### Added

- **Three collector finishes**
  - 竹青 / 墨玉 / 紫霞, mapped to `uFinish = 4 / 5 / 6`.
  - Shader color branches, swatches, names and selected state.
- **Material labels + mutual exclusion**
  - At `max-width: 960px`, every swatch has its name underneath.
  - Selecting an edition finish clears the four base finishes, and vice versa.
- **Natural embedded flow panel**
  - Narrow layout: `position: static` inside `<main>`, matching the depth panel.
  - 24px separator from the finish row; smooth scroll to the panel when opened.
- **Shared panel header**
  - Both panels: title on the left, `重置` on the right.
  - Removed the flow-only `×`; panels are toggled by their top buttons.

### Fixed

- Back side is visible by default (RuiC procedural back); only
  `ui.back: false` hides it.
- `safeArea 1.0 + subjectScale 1.0` no longer crops feet/shoes.
- Title moved above the shoe band.
- Text gradient excluded the character mask, so legs are not darkened.
- Flow panel no longer overlays the finish controls or causes a layout jump.
- `rough_refine.py` now:
  - accepts a PIL mask correctly;
  - always takes RGB from the original reference;
  - fills shoe-body/sole regions and keeps the largest connected subject.
- `detect_scenery.py` no longer closes away small candidates.
- `extract_scenery.py --image` supports a supplied image.
- `verify_ui.mjs` now has 12 checks and closes the flow panel via its toggle.

### Scripts added / validated

- `scripts/rough_refine.py` — rough-mask GrabCut, reference-color composite,
  shoe-corner/component cleanup.
- `scripts/fetch_scenery.py` — Wikimedia Commons A2 search with
  CC0/PD/CC BY/CC BY-SA filtering; network-dependent.
- `extract_scenery.py --image` — use a downloaded/uploaded image directly.

### Verification

- Base viewer: 33/33.
- UI: 12/12.
- Reference example: a user-owned project under `_skill_test/example` in the
  development workspace (not distributed in this repository).

### Tried and removed

- Panel save/restore: localStorage/sessionStorage/URL-hash was implemented, but
  `file://` storage is per-file and fragile; the `保存` buttons and all save code
  were removed. `重置` remains.

### Deliberately not included

- cutoutly automation: site works, but its local Muse model frequently stays
  at “正在准备模型”; manual cutoutly handoff remains.
- Broader real-world style regression set.
