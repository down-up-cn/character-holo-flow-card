# Workflow and decision gates

This file expands the blocking decisions in `SKILL.md`. Read it before asking the uploader anything.

## Autonomy

`autonomy` is decision authority, not file access.

| mode | when | behaviour |
|---|---|---|
| `ask` | default | stop at every gate; no silent choices |
| `full` | uploader explicitly says 全权/你决定/不用问 | use reference scenery if found; if none, choose B; choose seal A1; still ask before third-party uploads |

`full` is not permission to upload private images to cutoutly or any other service.

## Gate 1 — cutout

Try in this order:

1. transparent PNG supplied → validate;
2. OpenCV local cutout → default for raw images;
3. cutoutly → refinement when OpenCV is poor and the uploader accepts the upload;
4. uploader-refined PNG → final fallback.

Quality gate:

- plausible transparent fraction, normally 5–80%;
- no opaque rectangular corners;
- no wide white/colored halo around hair, fingers or hem;
- no large accidental holes in the body;
- aligned to the 1024×1536 canvas.

If the gate fails, stop and ask for a better cutout. Do not hide a bad matte under a gold rim.

## Gate 2 — scenery

### Consent

Before extracting anything from the character reference, ask:

> 这张参考图的背景里有花/叶/光点之类的景物。是否允许我用其中一部分作为这张卡的流麻？

If the uploader says no, skip extraction and go to Gate 3.

### Detection

Only background regions. Exclude the character, skin, hands, clothing, typography, logos and watermarks.

Candidate classes:

- flowers / petals / blossoms
- leaves / branches / grass
- snow / rain / dust / light motes
- feathers / paper scraps / ink strokes

Show 3–5 crops. A candidate is good when its silhouette is readable at small size and it does not contain another object's edge.

### If candidates exist

- `ask`: show them; uploader chooses; if they say “你定”, pick the cleanest.
- `full`: pick the cleanest and state the choice.

### If no candidate, no permission, or rejected

- `ask`: **stop**. Say:

  > 我没在这张参考图的背景里找到适合做流麻的景物。请选：
  > A. 你指定一个景物（A1 你上传参考图；A2 我上网找）
  > B. 用几何图形做流麻

  Do not generate the card until the uploader answers.

- `full`: choose **B** automatically and report:

  > 没找到合适的背景景物，已按默认使用几何流麻。如果你要指定景物，回答 A，我可以重做流麻层。

### A — uploader-specified scenery

- A1: uploader uploads a scenery reference (recommended).
- A2: agent searches the web for a match.
  - CC0 / public domain / explicitly licensed only.
  - No watermarks, no unclear sources, no copyrighted character art.
  - Record source URLs in the project notes.
  - If nothing suitable is found, return to the A/B gate.

### B — geometric fallback

- Pick 2–4 shapes: diamond, ring, bar, dot, star.
- Sample the palette from the reference/character image (median + k-means dominant colours). This is the confirmed rule: geometric colours come from the picture.
- Optional thin gold/silver edge.
- No fandom motif, no image search.

## Gate 3 — seal

`full`: auto A1 (agent picks one suitable character).

`ask`:

> 印章这里请选：
> A. 用一个字（A1 我替你选；A2 你给字）
> B. 用一张文化印章图片

- A1: agent suggests one character.
- A2: uploader supplies the character.
- B: uploader supplies a PNG. A generator such as <http://www.nicetool.net/Tool.php?Id=943> can be used; it fits up to four characters.
- If B is chosen but no image arrives, return to A and let the uploader choose A1 or A2. Do not silently generate a seal.

## Gate 4 — delivery

Only after:

- alpha gate passes;
- scenery/seal gates are resolved;
- layers share one canvas;
- the viewer compiles;
- 33 base checks + UI checks pass;
- the front, both tilts and the back have been inspected.

Deliver the single HTML first. The ZIP is optional.
