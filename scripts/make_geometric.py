"""B-mode geometric flow sprites, coloured from the supplied picture."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw

from common import draw_gold_edge, draw_silver_edge, first_existing, load_config, sample_palette


def shape(kind: str, size: int, color: tuple[int, int, int]) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = size * 0.12
    if kind == "diamond":
        d.polygon([(size / 2, m), (size - m, size / 2), (size / 2, size - m), (m, size / 2)], fill=color + (235,))
    elif kind == "ring":
        d.ellipse((m, m, size - m, size - m), outline=color + (245,), width=max(4, size // 14))
    elif kind == "bar":
        d.rounded_rectangle((size * 0.14, size * 0.42, size * 0.86, size * 0.58), radius=size // 18, fill=color + (240,))
    elif kind == "star":
        pts = []
        for i in range(10):
            r = size * (0.40 if i % 2 == 0 else 0.18)
            a = -math.pi / 2 + i * math.pi / 5
            pts.append((size / 2 + r * math.cos(a), size / 2 + r * math.sin(a)))
        d.polygon(pts, fill=color + (240,))
    else:
        d.ellipse((m, m, size - m, size - m), fill=color + (235,))
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--group", choices=["a", "b"], default="a")
    ap.add_argument("--count", type=int, default=4)
    ap.add_argument("--edge", choices=["gold", "silver", "none"], default="none")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    cfg = load_config(project)
    ref = first_existing([
        project / cfg.get("inputs", {}).get("reference", ""),
        project / "01_input/reference.jpg",
        project / "01_input/reference.png",
    ])
    if ref is None:
        raise FileNotFoundError("missing reference image")
    palette = sample_palette(Image.open(ref).convert("RGB"), 6)
    shapes = cfg.get("particles", {}).get("geometric", {}).get("shapes", ["diamond", "ring", "bar", "dot"])
    outdir = project / "02_assets" / "sprites" / f"group-{args.group}"
    outdir.mkdir(parents=True, exist_ok=True)
    for i in range(args.count):
        color = palette[i % len(palette)]
        im = shape(shapes[i % len(shapes)], 160, color)
        if args.edge == "gold":
            im = draw_gold_edge(im)
        elif args.edge == "silver":
            im = draw_silver_edge(im)
        im.save(outdir / f"geometric-{args.group}-{i:02d}.png")
    print(f"wrote {args.count} geometric sprites to {outdir}")


if __name__ == "__main__":
    main()
