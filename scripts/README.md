# Scripts

## Golden path

```powershell
python scripts\cutout_opencv.py --input 01_input\character.jpg --out 01_input\character-cutout.png --report 01_input\cutout-report.json

python scripts\detect_scenery.py --project <project>
# show 02_assets/scenery/candidates-sheet.png to the uploader; then:
python scripts\rough_refine.py --reference 01_input\reference.png --cutout 01_input\character-cutout.png --mask rough.png --out 01_input\character-refined.png --fill-zone 300,1330,405,1470
python scripts\fetch_scenery.py --project <project> --query "jellyfish" --limit 8
python scripts\extract_scenery.py --project <project> --choice 0 --group a --edge gold
# or a downloaded web reference:
python scripts\extract_scenery.py --project <project> --image <file> --group a --edge gold
python scripts\make_geometric.py --project <project> --group b --count 4 --edge silver
python scripts\make_seal.py --project <project> --text 印

python scripts\prepare_assets.py --project <project>
python scripts\build.py --project <project> --blender D:\Blender\blender.exe --skip-render
# build.py starts its own server, runs both verify_web.mjs (33 checks) and verify_ui.mjs
node scripts\verify_ui.mjs <url> --out <project>\05_out\verification --browser <edge>
```

## Actual scripts

| script | job |
|---|---|
| `common.py` | canvas, config, palette, alpha, edges, fonts |
| `cutout_opencv.py` | supplied alpha or GrabCut + report |
| `cutout_site.py` | consent-gated cutoutly manual handoff |
| `rough_refine.py` | rough-mask GrabCut union; `--fill-zone` for missing shoe corners/soles |
| `fetch_scenery.py` | A2 Wikimedia Commons licensed scenery references |
| `detect_scenery.py` | background candidate contact sheet |
| `extract_scenery.py` | alpha cut + trim + optional rim |
| `make_geometric.py` | B shapes with image-sampled palette |
| `make_seal.py` | text or image seal |
| `prepare_assets.py` | all layered assets, effects A/B, viewer config |
| `patch_viewer.py` | `uMotion`, `uGoldSpeed`, `uFlowAFlash`, `uFlowBFlash`, `tEffectsB` |
| `inject_ui.py` | two CPU canvases, character mask, panels, reset, branding |
| `make_single.py` | self-contained HTML |
| `verify_ui.mjs` | panels, five sliders, both resets, motion toggle |
| `build.py` | stage + vendored Blender build + package + both verifications |

## Notes

- `build.py` stages the project into `03_build/ruic` because the vendored pipeline expects `assets/` at its root.
- The viewer uses `effects-a.png` and `effects-b.png`; the Blender scene uses combined `effects.png`.
- `cutout_site.py` deliberately does not automate the third-party site. It prints the manual handoff and validates an existing output.
- Do not claim a check passed unless `verification/report.json` exists and the page was inspected.
