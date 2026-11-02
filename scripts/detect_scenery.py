"""Propose background scenery candidates from a character reference.

Candidates are only proposals. Show the contact sheet to the uploader (or pick
the cleanest in full-autonomy mode) before cutting anything.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import load_config, first_existing


def iou(a, b) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x1, y1 = max(ax, bx), max(ay, by)
    x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    union = aw * ah + bw * bh - inter
    return inter / union if union else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--max", type=int, default=12)
    args = ap.parse_args()
    project = Path(args.project).resolve()
    cfg = load_config(project)

    ref_path = first_existing([
        project / cfg.get("inputs", {}).get("reference", ""),
        project / "01_input/reference.jpg",
        project / "01_input/reference.png",
    ])
    cut_path = first_existing([
        project / "01_input/character-cutout.png",
        project / "01_input/character.png",
    ])
    if ref_path is None:
        raise FileNotFoundError("missing 01_input/reference.jpg|png")

    ref = Image.open(ref_path).convert("RGB")
    cut = Image.open(cut_path).convert("RGBA") if cut_path else None
    if cut is not None and cut.size != ref.size:
        cut = cut.resize(ref.size, Image.LANCZOS)
    mask = np.zeros((ref.height, ref.width), np.uint8)
    if cut is not None:
        mask = (np.asarray(cut.getchannel("A")) > 16).astype(np.uint8) * 255
        mask = cv2.dilate(mask, np.ones((15, 15), np.uint8), iterations=1)

    rgb = np.asarray(ref)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    sat, val = hsv[..., 1], hsv[..., 2]
    edges = cv2.Canny(gray, 35, 110)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=1)
    # Canny contours work better than a saturation mask: a saturation mask on a
    # painted scene fills the whole background and becomes one giant contour.
    interest = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=1)
    interest[mask > 0] = 0
    # exclude a 2px image border; frames/window lines are not scenery
    interest[:4, :] = 0
    interest[-4:, :] = 0
    interest[:, :4] = 0
    interest[:, -4:] = 0
    # A second large close can bridge the decorative frame into one giant contour;
    # that swallowed every small scenery candidate on the deep-sea example.
    contours, _ = cv2.findContours(interest, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        area = cv2.contourArea(c)
        if w < 20 or h < 20 or w > 600 or h > 600:
            continue
        if area < 80 or area > 120000:
            continue
        if w * h > ref.width * ref.height * 0.18:
            continue
        # silhouette should not be a thin frame line
        if min(w, h) / max(w, h) < 0.12:
            continue
        roi = interest[y:y + h, x:x + w]
        density = float((roi > 0).mean())
        if density < 0.04:
            continue
        score = round(area * (0.4 + density), 1)
        candidates.append({"bbox": [int(x), int(y), int(w), int(h)], "area": int(area), "density": round(density, 3), "score": score})

    candidates.sort(key=lambda c: -c["score"])
    deduped = []
    for c in candidates:
        if all(iou(c["bbox"], d["bbox"]) < 0.35 for d in deduped):
            deduped.append(c)
        if len(deduped) >= args.max:
            break

    outdir = project / "02_assets" / "scenery"
    outdir.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 14) if Path(r"C:\Windows\Fonts\consola.ttf").exists() else ImageFont.load_default()
    cell = 150
    sheet = Image.new("RGB", (cell * 4, cell * ((len(deduped) + 3) // 4) + 24), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for i, c in enumerate(deduped):
        x, y, w, h = c["bbox"]
        pad = 12
        box = (max(0, x - pad), max(0, y - pad), min(ref.width, x + w + pad), min(ref.height, y + h + pad))
        crop = ref.crop(box)
        crop.save(outdir / f"candidate-{i:02d}.png")
        thumb = crop.copy()
        thumb.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
        cx, cy = (i % 4) * cell, (i // 4) * cell + 20
        sheet.paste(thumb, (cx + 4, cy))
        draw.text((cx + 4, cy - 17), f"{i:02d}  {w}x{h}", font=font, fill=(235, 225, 205))
    sheet.save(outdir / "candidates-sheet.png")
    (outdir / "candidates.json").write_text(json.dumps({"reference": str(ref_path), "candidates": deduped}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(deduped), "sheet": str(outdir / "candidates-sheet.png")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
