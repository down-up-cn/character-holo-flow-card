"""Shared helpers for character-holo-flow-card."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageFilter, ImageFont

W, H = 1024, 1536
SKILL = Path(__file__).resolve().parents[1]
DEFAULT_FONTS = [
    r"C:\Windows\Fonts\simkai.ttf",
    r"C:\Windows\Fonts\STKAITI.TTF",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]


def load_config(project: Path) -> dict:
    path = project / "card.json"
    if not path.exists():
        raise FileNotFoundError(f"missing {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def ensure_project(project: Path) -> None:
    for name in ["01_input", "02_assets", "02_assets/sprites/group-a", "02_assets/sprites/group-b", "03_build", "04_web", "05_out"]:
        (project / name).mkdir(parents=True, exist_ok=True)


def find_font(preferred: str | None = None, size: int = 40) -> ImageFont.FreeTypeFont:
    candidates = []
    if preferred:
        candidates.append(preferred)
    candidates.extend(DEFAULT_FONTS)
    for path in candidates:
        try:
            if Path(path).exists():
                return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def cover_crop(image: Image.Image, width: int = W, height: int = H, top_bias: float = 0.42) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)
    left = (resized.width - width) // 2
    top = round((resized.height - height) * top_bias)
    return resized.crop((left, top, left + width, top + height))


def apply_alpha(image: Image.Image) -> Image.Image:
    """Fill holes, close gaps and keep a crisp 1px feather."""
    from scipy import ndimage

    rgba = image.convert("RGBA")
    a = rgba.getchannel("A").filter(ImageFilter.GaussianBlur(0.7))
    solid = ndimage.binary_fill_holes(np.asarray(a) > 24)
    solid = ndimage.binary_closing(solid, structure=np.ones((5, 5)))
    solid = ndimage.binary_dilation(solid, iterations=1)
    out = rgba.copy()
    out.putalpha(Image.fromarray((solid * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.0)))
    return out


def solid_mask(image: Image.Image, dilate: int = 2) -> Image.Image:
    from scipy import ndimage

    a = np.asarray(image.convert("RGBA").getchannel("A")) > 24
    a = ndimage.binary_fill_holes(a)
    a = ndimage.binary_closing(a, structure=np.ones((5, 5)))
    a = ndimage.binary_dilation(a, iterations=dilate)
    return Image.fromarray((a * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.8))


def sample_palette(image: Image.Image, count: int = 6) -> list[tuple[int, int, int]]:
    """Median-cut palette from the non-transparent, non-extreme pixels."""
    rgba = np.asarray(image.convert("RGBA"))
    rgb = rgba[..., :3][rgba[..., 3] > 32]
    if len(rgb) == 0:
        return [(220, 210, 190), (170, 150, 120), (90, 100, 100)]
    small = Image.fromarray(rgb.reshape(-1, 1, 3).astype(np.uint8), "RGB")
    q = small.quantize(colors=max(2, count), method=Image.Quantize.MEDIANCUT).convert("RGB")
    colors = q.getcolors(maxcolors=count * 4) or []
    colors.sort(reverse=True)
    return [c for _, c in colors[:count]]


def draw_gold_edge(image: Image.Image, color=(216, 181, 98), width: int = 3) -> Image.Image:
    from PIL import ImageChops

    a = image.getchannel("A")
    rim = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(width)), a).filter(ImageFilter.GaussianBlur(0.25))
    layer = Image.new("RGBA", image.size, color + (0,))
    layer.putalpha(rim)
    return Image.alpha_composite(image, layer)


def draw_silver_edge(image: Image.Image, color=(222, 230, 240), width: int = 3) -> Image.Image:
    from PIL import ImageChops

    a = image.getchannel("A")
    rim = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(width)), a).filter(ImageFilter.GaussianBlur(0.25))
    layer = Image.new("RGBA", image.size, color + (0,))
    layer.putalpha(rim)
    return Image.alpha_composite(image, layer)


def load_group_sprites(project: Path, group: str) -> list[Image.Image]:
    folder = project / "02_assets" / "sprites" / f"group-{group}"
    return [Image.open(p).convert("RGBA") for p in sorted(folder.glob("*.png"))]


def paste_random(canvas: Image.Image, sprites: list[Image.Image], count: int, scale: tuple[float, float], mask: np.ndarray | None, seed: int = 1) -> None:
    import random

    rng = random.Random(seed)
    if not sprites:
        return
    for _ in range(count):
        sprite = rng.choice(sprites)
        x, y = rng.randrange(W), rng.randrange(H)
        if mask is not None:
            for _ in range(100):
                if mask[y, x] < 25:
                    break
                x, y = rng.randrange(W), rng.randrange(H)
        sc = rng.uniform(*scale)
        im = sprite.resize((max(1, int(sprite.width * sc)), max(1, int(sprite.height * sc))), Image.LANCZOS)
        im = im.rotate(rng.uniform(0, 360), expand=True, resample=Image.BICUBIC)
        dx = min(max(0, x - im.width // 2), max(0, W - im.width))
        dy = min(max(0, y - im.height // 2), max(0, H - im.height))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(im, (dx, dy), im)
        canvas.alpha_composite(layer)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def first_existing(paths: Iterable[Path]) -> Path | None:
    for path in paths:
        if path.exists():
            return path
    return None
