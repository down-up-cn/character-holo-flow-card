"""Create a seal PNG from one character or a supplied image."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

from common import find_font


def text_seal(text: str, size: int = 256) -> Image.Image:
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((10, 10, size - 10, size - 10), radius=10, fill=(126, 32, 42, 235))
    d.rounded_rectangle((26, 26, size - 26, size - 26), radius=4, outline=(242, 226, 198, 190), width=3)
    font = find_font(None, 132)
    d.text((size // 2, size // 2 - 4), text, font=font, fill=(247, 240, 224, 245), anchor="mm")
    return im


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--text")
    ap.add_argument("--image")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    out = project / "02_assets" / "seal.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    if args.image:
        im = Image.open(args.image).convert("RGBA")
        im.thumbnail((320, 320), Image.LANCZOS)
        im.save(out)
        print(f"seal image -> {out}")
    elif args.text:
        text_seal(args.text).save(out)
        print(f"seal text -> {out}")
    else:
        raise SystemExit("supply --text or --image")


if __name__ == "__main__":
    main()
