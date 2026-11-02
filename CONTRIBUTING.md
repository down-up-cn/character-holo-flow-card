# Contributing

This is a DSH skill, not a standalone web app.

1. Read `SKILL.md`, `references/workflow.md` and `references/design-rules.md`.
2. Keep changes generic. Do not add fandom artwork, character images, fonts,
   seals or generated card projects to this repository.
3. Keep the P0 boundaries: no new P0 design, no scroll-opening/lore/AR/card-stack
   features.
4. If you touch the viewer, re-run the full `build.py` path so the 33 base checks
   and 12 UI checks run.
5. Update `CHANGELOG.md` and any affected docs with the change.

For a local check without Blender/browser:

```powershell
python -m compileall -q scripts
node --check scripts/verify_ui.mjs
```
