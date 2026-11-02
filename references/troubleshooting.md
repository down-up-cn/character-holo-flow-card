# Troubleshooting

## Cutout

### OpenCV leaves a white/colored halo
- Erode the alpha 1 px and re-feather.
- Decontaminate edge colours against the nearest background colour.
- If the halo is wide, do not continue: refine in cutoutly or by hand.

### Hair disappears
- GrabCut's rectangle is too tight; add margin.
- Do not threshold the whole image at one brightness.
- A hand-refined transparent PNG is the correct fallback.

### White tights / light feet vanish
- The background remover can drop pale legs against a pale background.
- Use cutoutly/manual refinement, or initialize GrabCut with a rough foreground polygon and union that alpha with the first pass.
- Always inspect the bottom of the cutout, not only the face.

### cutoutly automation fails
- The site may require login, captcha, a browser gesture, or it may have changed.
- Ask the uploader to use <https://cutoutly.com/app> manually and return the PNG.
- Do not retry a broken automation loop indefinitely.

## Scenery

### OpenCV finds the character as a candidate
The candidate must come from the **background region only**. Mask the character before contour detection.

### Candidates are just background noise
Raise the minimum area and silhouette quality; require separation from other objects. If nothing survives, go to A/B. Do not force a bad crop.

### A2 image has a watermark
Reject it. Use only CC0/public-domain/explicitly licensed images and record the source.

### Wikimedia/Openverse TLS times out
Some sandboxes block direct HTTPS from Python. The script then cannot fetch. Ask the uploader for a scenery image or use the harness's browser/web-search tool; do not silently switch to a random unlicensed image.

## Blender / pipeline

### Blender cannot write user preferences
Set `BLENDER_USER_CONFIG` to a writable temp directory.

### Viewer works but the card is flat
Check that background, subject, effects and text have different depths. Two layers at the same depth fuse visually.

### Shader compile error
Read the browser console. Common causes are redeclared variable names, a missing uniform, or a `fract()` change that broke the sampling type. Fix the source; do not hide the error.

### Port already in use
Another preview server is still running. Stop it before starting a new one; the launcher may print `EADDRINUSE` while an older process is still serving the same folder.

## Particles

### Blank band at the top
Particles were spawned only above the viewport, or the whole texture is being translated. Spawn across the full height and respawn above the top.

### Particles fall upward
The canvas/UV orientation is inverted. Test with a two-frame canvas sample; flip the sign once and keep it consistent.

### Particles on the character
The `destination-out` mask is missing, not loaded yet, or the canvas is not 1024×1536. Do not draw before the mask image loads.

### Static mode still moves
The frame loop is still updating positions. Gate both `update()` and `draw()` on `uMotion`; only redraw for a density change.

### Density slider does nothing
The active count is computed from the full pool; ensure `draw()` uses `Math.round(parts.length * density)` and clamps to the pool.

## UI

### Reset does nothing
Reset must set the slider value and dispatch an `input` event; setting `.value` alone does not trigger the app's uniform bindings.

### Flow panel covers the depth panel
Use one floating slot: opening flow hides depth; opening depth hides flow. On narrow screens both become static blocks.

### Button text changes but the scene does not
The button updated its label but not `uMotion` (or the CPU loop is not reading it). Check `window.__holo.uniforms.uMotion` and the CPU `motion` gate.
