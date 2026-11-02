"""Refine a cutout with a rough foreground mask and union the two alphas.

Use this when the first pass drops pale details (white tights, light shoes,
translucent cloth). The rough mask should be white over the whole character and
black elsewhere; a hand-drawn polygon is enough.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from common import apply_alpha


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True)
    ap.add_argument("--cutout", required=True)
    ap.add_argument("--mask", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--iterations", type=int, default=6)
    ap.add_argument(
        "--fill-zone",
        action="append",
        default=[],
        help="x1,y1,x2,y2; add dark shoe/detail pixels in this rectangle (repeatable)",
    )
    args = ap.parse_args()

    ref = Image.open(args.reference).convert("RGB")
    W, H = ref.size
    base = Image.open(args.cutout).convert("RGBA").resize((W, H), Image.LANCZOS)
    rough = Image.open(args.mask).convert("L").resize((W, H), Image.LANCZOS)

    bgr = cv2.cvtColor(np.asarray(ref), cv2.COLOR_RGB2BGR)
    rough_np = np.asarray(rough)
    mask = np.zeros((H, W), np.uint8)
    mask[rough_np > 127] = cv2.GC_PR_FGD
    mask[rough_np <= 127] = cv2.GC_BGD
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, None, bgd, fgd, args.iterations, cv2.GC_INIT_WITH_MASK)
    rough_alpha = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)

    b = np.asarray(base)
    base_alpha = b[..., 3]
    # The original cutout is trusted where it exists; the rough pass fills pale
    # regions it missed. Union rather than replace, so hair/tail detail survives.
    alpha = np.maximum(base_alpha, rough_alpha)
    # Always take colour from the untouched reference: a first-pass cutout can
    # carry opaque background pixels inside pale shoes/cloth.
    rgb = np.asarray(ref).copy()
    # Small missing details (usually dark shoe soles/corners) can be recovered
    # inside explicit rectangles without re-running GrabCut on the whole card.
    for spec in args.fill_zone:
        try:
            x1, y1, x2, y2 = (int(float(v)) for v in spec.split(","))
        except ValueError:
            raise SystemExit(f"bad --fill-zone: {spec!r}; expected x1,y1,x2,y2")
        zone = np.zeros((H, W), bool)
        zone[max(0, y1):min(H, y2), max(0, x1):min(W, x2)] = True
        dark = (
            (rgb[..., 2] > rgb[..., 0] + 10)
            & (rgb[..., 2] > rgb[..., 1] + 3)
            & (rgb[..., 0] < 120)
            & (rgb[..., 1] < 140)
            & (rgb[..., 2] > 30)
        )
        alpha[zone & dark] = 255
    # A rough mask can leave small detached islands; keep the character.
    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 16).astype(np.uint8), 8)
    if n > 1:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        alpha = np.where(labels == keep, alpha, 0).astype(np.uint8)
    out = Image.fromarray(np.dstack([rgb, alpha]).astype(np.uint8), "RGBA")
    out = apply_alpha(out)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    out.save(args.out)
    print(f"refined -> {args.out}")


if __name__ == "__main__":
    main()
