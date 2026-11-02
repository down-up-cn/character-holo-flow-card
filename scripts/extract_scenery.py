"""Cut a selected scenery candidate with real alpha and add an optional rim."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

from common import apply_alpha, draw_gold_edge, draw_silver_edge, load_config


def color_alpha(crop: Image.Image) -> np.ndarray:
    rgb = np.asarray(crop.convert("RGB"))
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    h, w = lab.shape[:2]
    border = np.concatenate([
        lab[:4].reshape(-1, 3), lab[-4:].reshape(-1, 3),
        lab[:, :4].reshape(-1, 3), lab[:, -4:].reshape(-1, 3),
    ])
    median = np.median(border, axis=0)
    diff = np.linalg.norm(lab - median, axis=2)
    alpha = (diff > 14).astype(np.uint8) * 255
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=2)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0).astype(np.uint8), 8)
    if n > 1:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        alpha = np.where(labels == keep, 255, 0).astype(np.uint8)
    return alpha


def grabcut_crop(crop: Image.Image) -> Image.Image:
    bgr = cv2.cvtColor(np.asarray(crop.convert("RGB")), cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    margin = max(3, min(w, h) // 12)
    rect = (margin, margin, max(1, w - 2 * margin), max(1, h - 2 * margin))
    try:
        cv2.grabCut(bgr, mask, rect, bgd, fgd, 4, cv2.GC_INIT_WITH_RECT)
        alpha = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    except cv2.error:
        alpha = np.zeros((h, w), np.uint8)
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8), iterations=1)

    border = np.concatenate([alpha[:3].ravel(), alpha[-3:].ravel(), alpha[:, :3].ravel(), alpha[:, -3:].ravel()])
    border_opaque = float((border > 0).mean()) if border.size else 1.0
    visible = float((alpha > 0).mean())
    ys, xs = np.where(alpha > 0)
    span = max((xs.max() - xs.min()) if len(xs) else 0, (ys.max() - ys.min()) if len(ys) else 0)
    # GrabCut sometimes returns only the flower centre on low-contrast blossoms.
    if alpha.sum() == 0 or border_opaque > 0.10 or visible < 0.06 or span < min(h, w) * 0.45:
        alpha = color_alpha(crop)

    if alpha.sum() == 0:
        alpha = np.zeros((h, w), np.uint8)
        cv2.ellipse(alpha, (w // 2, h // 2), (w // 2 - 2, h // 2 - 2), 0, 0, 360, 255, -1)
    n, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 0).astype(np.uint8), 8)
    if n > 1:
        keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        alpha = np.where(labels == keep, 255, 0).astype(np.uint8)
    alpha = ndimage.binary_fill_holes(alpha > 0).astype(np.uint8) * 255
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0.6)
    rgba = np.dstack([np.asarray(crop.convert("RGB")), alpha])
    out = apply_alpha(Image.fromarray(rgba, "RGBA"))
    bbox = out.getchannel("A").getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--choice", default="auto")
    ap.add_argument("--image", help="extract a standalone scenery image instead of a candidate id")
    ap.add_argument("--group", choices=["a", "b"], default="a")
    ap.add_argument("--edge", choices=["gold", "silver", "none"], default="none")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    cfg = load_config(project)
    if args.image:
        crop = Image.open(args.image).convert("RGB")
        sprite = grabcut_crop(crop)
        if args.edge == "gold":
            sprite = draw_gold_edge(sprite)
        elif args.edge == "silver":
            sprite = draw_silver_edge(sprite)
        outdir = project / "02_assets" / "sprites" / f"group-{args.group}"
        outdir.mkdir(parents=True, exist_ok=True)
        out = outdir / (Path(args.image).stem + f"-{args.group}.png")
        sprite.save(out)
        print(json.dumps({"sprite": str(out), "size": sprite.size}, ensure_ascii=False))
        return
    meta_path = project / "02_assets/scenery/candidates.json"
    if not meta_path.exists():
        raise FileNotFoundError("run detect_scenery.py first")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    items = meta.get("candidates", [])
    if not items:
        raise SystemExit("no scenery candidates; use A/B")
    if args.choice == "auto":
        choice = 0
    else:
        choice = int(args.choice)
    if not 0 <= choice < len(items):
        raise SystemExit(f"choice out of range: {choice}")
    ref = Image.open(meta["reference"]).convert("RGB")
    x, y, w, h = items[choice]["bbox"]
    pad = 10
    crop = ref.crop((max(0, x - pad), max(0, y - pad), min(ref.width, x + w + pad), min(ref.height, y + h + pad)))
    sprite = grabcut_crop(crop)
    if args.edge == "gold":
        sprite = draw_gold_edge(sprite)
    elif args.edge == "silver":
        sprite = draw_silver_edge(sprite)
    outdir = project / "02_assets" / "sprites" / f"group-{args.group}"
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"scenery-{args.group}-{choice:02d}.png"
    sprite.save(out)
    print(json.dumps({"sprite": str(out), "size": sprite.size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
