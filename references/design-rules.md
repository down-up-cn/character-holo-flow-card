# Design rules and lessons

These are the non-obvious rules that came out of the 典藏版 build. Follow them unless the uploader explicitly asks otherwise.

## 1. Solid alpha, not translucent

A cutout with a semi-transparent body lets the blurred background ghost through. At small card size it reads as stains or extra petals on the robe.

- fill holes;
- close small gaps;
- dilate 1 px;
- feather 1 px only;
- keep the hard silhouette for the gold rim and the particle mask.

## 2. Gold rim is derived from alpha

The rim is `alpha - eroded alpha`, not a painted outline. It must follow hair, sleeves and fingers. A 2 px rim plus a soft warm glow is enough; a 6 px rim looks like a sticker.

## 3. B background

The collector's-edition default is a focus background:

- darken behind the character;
- lift the window/scenery outside;
- keep the scene readable;
- do not replace the background with a flat gradient block.

Starting points: inner darken `0.52`, outer lift `0.10`, vignette `0.38`.

## 4. Holo-flow is per-piece, not a moving wallpaper

Do **not** translate the whole effects texture with `fract()` and call it falling. That causes:

- a blank band at the top;
- the wrong direction;
- identical speed for every piece;
- a visible loop seam;
- clumps that move as one sheet.

Use a 1024×1536 CPU canvas and update each particle:

- position;
- fall speed;
- sway amplitude/frequency/phase;
- rotation;
- respawn at the top.

Upload the canvas to the effects texture every frame (or at a capped FPS).

## 5. Full-height spawn and wrap

Spawn `y` across the whole card, not only above the viewport. Respawn above the top edge when a particle passes the bottom. This prevents the empty band above the head at the start of the animation.

## 6. Character mask every frame

After drawing particles, erase them through the solid character mask:

```js
ctx.globalCompositeOperation = "destination-out";
ctx.drawImage(maskImg, 0, 0, W, H);
ctx.globalCompositeOperation = "source-over";
```

Do not rely only on a shader alpha test: the CPU canvas is the authoritative particle field.

## 7. Static means positions stop

When `uMotion = 0`:

- stop position updates;
- stop the fall;
- stop the sway;
- keep the shader breathing/flicker;
- keep density changes working (redraw the canvas).

## 8. Two groups, two flash speeds

The flow panel is the signature feature:

| slider | target |
|---|---|
| 金边流光速度 | gold rim uniform |
| 流麻 A 闪光速度 | group A breath uniform |
| 流麻 B 闪光速度 | group B breath uniform |
| 坠落速度 | CPU fall multiplier |
| 流麻密度 | active particle count |

Both panels get a reset. If the theme has only one group, hide/disable the B slider rather than duplicating A.

## 9. Sprites need readable silhouettes

- Scenery from the reference: cut with real alpha, decontaminate edges, add a 1 px gold/silver rim only when it matches.
- Bamboo-style leaves: straight lanceolate, pointed at both ends, not a bent brush stroke.
- Geometric fallback: 2–4 shapes, palette sampled from the picture, no fandom symbols.
- Do not use rectangular crops or painted checkerboard backgrounds.

## 10. Keep the collector edition shell

P0 keeps the existing page:

- brand / collection index;
- front/back — use the RuiC procedural back by default; hide it only when `ui.back: false`;
- finish swatches and gloss;
- depth panel;
- flow panel;
- reset;
- motion toggle;
- front download and 3D screenshot;
- reduced-motion handling.

Do not add scroll-unroll intros, lore popups, card stacks, AR or a new back design in P0.
