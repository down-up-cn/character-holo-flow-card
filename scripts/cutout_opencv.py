"""Character cutout: use supplied alpha, otherwise a local OpenCV GrabCut pass.

This is the default first cutout pass. It is intentionally conservative: when
the alpha report is poor, stop and ask for cutoutly/manual refinement instead of
hiding the matte under a rim.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

from common import apply_alpha


def alpha_report(rgba: Image.Image) -> dict:
    a = np.asarray(rgba.getchannel("A"))
    transparent = float((a < 8).mean())
    visible = float((a > 248).mean())
    border = np.concatenate([a[0, :], a[-1, :], a[:, 0], a[:, -1]])
    border_opaque = float((border > 240).mean())
    return {
        "transparent_fraction": round(transparent, 4),
        "visible_fraction": round(visible, 4),
        "opaque_border_fraction": round(border_opaque, 4),
        "ok": transparent > 0.05 and border_opaque < 0.35 and visible > 0.02,
    }


def grabcut(path: Path) -> tuple[Image.Image, dict]:
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(f"cannot read image: {path}")
    h, w = bgr.shape[:2]
    max_side = 1400
    scale = min(1.0, max_side / max(h, w))
    if scale < 1.0:
        bgr = cv2.resize(bgr, (round(w * scale), round(h * scale)), interpolation=cv2.INTER_AREA)
    h, w = bgr.shape[:2]

    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    mx, my = max(8, round(w * 0.06)), max(8, round(h * 0.06))
    rect = (mx, my, w - 2 * mx, h - 2 * my)
    cv2.grabCut(bgr, mask, rect, bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    alpha = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=2)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)

    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0).astype(np.uint8), 8)
    if n > 1:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        alpha = np.where(labels == keep, 255, 0).astype(np.uint8)
    alpha = ndimage.binary_fill_holes(alpha > 0).astype(np.uint8) * 255
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.7)
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGBA)
    rgba[..., 3] = alpha
    out = Image.fromarray(rgba, "RGBA")
    if scale < 1.0:
        out = out.resize((w, h), Image.LANCZOS)
    out = apply_alpha(out)
    return out, alpha_report(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    args = ap.parse_args()

    src = Path(args.input)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(src).convert("RGBA")
    report = alpha_report(image)

    if report["transparent_fraction"] > 0.02 and report["opaque_border_fraction"] < 0.6:
        result = apply_alpha(image)
        used = "supplied-alpha"
    else:
        result, report = grabcut(src)
        used = "opencv-grabcut"

    result.save(out)
    report.update({"method": used, "input": str(src), "output": str(out)})
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
