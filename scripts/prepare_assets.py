"""Prepare generic collector-card layers from card.json + input images."""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from scipy import ndimage

from common import (
    H,
    W,
    apply_alpha,
    cover_crop,
    find_font,
    first_existing,
    load_config,
    load_group_sprites,
    solid_mask,
    write_json,
)
from make_seal import text_seal

GOLD = (232, 205, 150, 255)
CREAM = (247, 240, 224, 255)
SHADOW = (8, 12, 18, 200)


def resolve(project: Path, value: str | None) -> Path | None:
    if not value:
        return None
    p = Path(value)
    return p if p.is_absolute() else project / p


def fit_font(text: str, max_width: int, start: int, path: str | None = None) -> ImageFont.FreeTypeFont:
    size = start
    while size > 16:
        font = find_font(path, size)
        box = font.getbbox(text)
        if box[2] - box[0] <= max_width:
            return font
        size -= 4
    return find_font(path, 16)


def place_static(canvas: Image.Image, sprites: list[Image.Image], count: int, mask: np.ndarray, seed: int) -> None:
    rng = random.Random(seed)
    if not sprites:
        return
    for _ in range(count):
        sprite = rng.choice(sprites)
        target = rng.randint(52, 132)
        ratio = target / max(sprite.width, sprite.height)
        im = sprite.resize((max(1, int(sprite.width * ratio)), max(1, int(sprite.height * ratio))), Image.LANCZOS)
        im = im.rotate(rng.uniform(0, 360), expand=True, resample=Image.BICUBIC)
        x, y = rng.randrange(W), rng.randrange(H)
        for _ in range(100):
            if mask[y, x] < 25:
                break
            x, y = rng.randrange(W), rng.randrange(H)
        dx = min(max(0, x - im.width // 2), max(0, W - im.width))
        dy = min(max(0, y - im.height // 2), max(0, H - im.height))
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.paste(im, (dx, dy), im)
        canvas.alpha_composite(layer)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--config", default="card.json")
    args = ap.parse_args()
    project = Path(args.project).resolve()
    cfg = load_config(project)
    assets = project / "02_assets"
    assets.mkdir(parents=True, exist_ok=True)

    ref_path = first_existing([
        resolve(project, cfg.get("inputs", {}).get("reference")),
        project / "01_input/reference.jpg",
        project / "01_input/reference.png",
    ])
    cut_path = first_existing([
        project / "01_input/character-cutout.png",
        resolve(project, cfg.get("inputs", {}).get("character")),
        project / "01_input/character.png",
    ])
    if ref_path is None:
        raise FileNotFoundError("missing reference image under 01_input/")
    if cut_path is None:
        raise FileNotFoundError("missing character cutout under 01_input/")

    ref = Image.open(ref_path).convert("RGB")
    base = cover_crop(ref)
    cut = Image.open(cut_path).convert("RGBA")
    fit_mode = cfg.get("subject", {}).get("fit", "same-frame")
    if fit_mode == "bbox" or abs(cut.width / cut.height - ref.width / ref.height) > 0.08:
        bbox = cut.getchannel("A").getbbox()
        if bbox:
            cut = cut.crop(bbox)
        target_h = round(H * float(cfg.get("subject", {}).get("height", 0.90)))
        scale = target_h / cut.height
        cut = cut.resize((max(1, round(cut.width * scale)), target_h), Image.LANCZOS)
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        x = (W - cut.width) // 2
        y = round(H * float(cfg.get("subject", {}).get("bottom", 0.96))) - cut.height
        canvas.alpha_composite(cut, (max(0, x), max(0, y)))
        cut = canvas
    else:
        scale = max(W / cut.width, H / cut.height)
        resized = cut.resize((round(cut.width * scale), round(cut.height * scale)), Image.LANCZOS)
        left = (resized.width - W) // 2
        top = round((resized.height - H) * 0.42)
        cut = resized.crop((left, top, left + W, top + H))

    cut = apply_alpha(cut)
    mask = solid_mask(cut, dilate=1)
    subject = cut.copy()
    subject.putalpha(mask)
    subject.save(assets / "subject-body.png")

    # Background: soft-fill the character, keep the scene readable.
    bg = cfg.get("background", {})
    fill = base.filter(ImageFilter.GaussianBlur(45))
    bg_mask = mask.filter(ImageFilter.MaxFilter(31))
    bg_src = base.copy()
    bg_src.paste(fill, (0, 0), bg_mask)
    bg_img = bg_src.filter(ImageFilter.GaussianBlur(5))
    bg_img = ImageEnhance.Brightness(bg_img).enhance(float(bg.get("brightness", 0.68)))
    bg_img = ImageEnhance.Color(bg_img).enhance(float(bg.get("saturation", 0.90)))
    bg_img = ImageEnhance.Contrast(bg_img).enhance(float(bg.get("contrast", 1.03)))
    bg_img = Image.blend(bg_img, Image.new("RGB", (W, H), (8, 14, 26)), float(bg.get("tint", 0.10)))

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt(((xx - W * 0.5) / (W * 0.72)) ** 2 + ((yy - H * 0.46) / (H * 0.72)) ** 2)
    vig = np.clip((rr - 0.55) / 0.55, 0, 1) ** 1.6
    arr = np.asarray(bg_img).astype(np.float32)
    arr *= (1 - float(bg.get("vignette", 0.38)) * vig[..., None])
    if bg.get("mode", "focus") == "focus":
        d = np.sqrt(((xx / W - 0.50) / 0.38) ** 2 + ((yy / H - 0.46) / 0.52) ** 2)
        dark = np.clip((0.95 - d) / 0.55, 0, 1) ** 1.4
        arr = arr * (1.0 - float(bg.get("innerDark", 0.52)) * dark[..., None]) * (1.0 + float(bg.get("outerLift", 0.10)) * (1.0 - dark)[..., None])
    bg_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.5))
    bg_img.save(assets / "background.png")

    # Gold rim + glow.
    gold = cfg.get("gold", {})
    width = int(gold.get("width", 2))
    dil = mask.filter(ImageFilter.MaxFilter(width * 2 + 1))
    rim = ImageChops.subtract(dil, mask).filter(ImageFilter.GaussianBlur(0.6))
    glow = rim.filter(ImageFilter.GaussianBlur(5))
    glow_layer = Image.new("RGBA", (W, H), (255, 205, 110, 0))
    glow_layer.putalpha(glow.point(lambda v: int(v * float(gold.get("glow", 0.55)))))
    subject = Image.alpha_composite(subject, glow_layer)
    gold_layer = Image.new("RGBA", (W, H), (230, 192, 100, 0))
    gold_layer.putalpha(rim.point(lambda v: int(v * 0.9)))
    subject = Image.alpha_composite(subject, gold_layer)
    subject.save(assets / "subject.png")

    # Lineart + solid mask in alpha.
    gray = np.asarray(cut.convert("L").filter(ImageFilter.GaussianBlur(0.7)), dtype=np.float32)
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    edge = np.hypot(gx, gy) > 26
    edge &= (np.asarray(mask) > 128)
    line = np.where(edge, 0, 255).astype(np.uint8)
    line_img = Image.fromarray(line, "L").convert("RGB").filter(ImageFilter.GaussianBlur(0.35))
    line_mask = solid_mask(cut, dilate=2)
    line_img = line_img.convert("RGBA")
    line_img.putalpha(line_mask)
    line_img.save(assets / "lineart.png")

    # Text layer.
    text = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(text)
    fade = Image.new("L", (1, H), 0)
    fd = ImageDraw.Draw(fade)
    for y in range(int(H * 0.73), H):
        a = int(150 * (max(0.0, y - H * 0.73) / (H - H * 0.73)) ** 1.3)
        fd.point((0, y), fill=a)
    fade = fade.resize((W, H))
    # Keep the darkening for typography, but never dim the character itself.
    fade = ImageChops.multiply(fade, ImageChops.invert(mask.filter(ImageFilter.GaussianBlur(8))))
    black = Image.new("RGBA", (W, H), (6, 10, 16, 255))
    black.putalpha(fade)
    text.alpha_composite(black)

    td.rectangle((40, 40, W - 40, H - 40), outline=GOLD[:3] + (150,), width=2)
    td.rectangle((52, 52, W - 52, H - 52), outline=GOLD[:3] + (80,), width=1)
    for x, y, sx, sy in [(40, 40, 1, 1), (W - 40, 40, -1, 1), (40, H - 40, 1, -1), (W - 40, H - 40, -1, -1)]:
        td.line((x, y, x + 22 * sx, y), fill=GOLD[:3] + (220,), width=2)
        td.line((x, y, x, y + 22 * sy), fill=GOLD[:3] + (220,), width=2)

    brand = str(cfg.get("brand", "典藏"))
    character = cfg.get("character", {})
    name = str(character.get("name", "角色"))
    title = str(character.get("title", "作品"))
    subtitle = str(character.get("subtitle", ""))
    edition = str(cfg.get("edition", "001 / 001"))
    td.text((76, 86), brand, font=find_font(None, 24), fill=GOLD)
    td.text((78, 124), "HOLO-FLOW · MULTILAYER", font=find_font(r"C:\Windows\Fonts\georgia.ttf", 13), fill=GOLD[:3] + (190,))
    td.text((W - 78, 92), "典藏版", font=find_font(None, 20), fill=GOLD[:3] + (200,), anchor="ra")

    f_name = fit_font(name, 700, 140)
    f_title = fit_font(title, 700, 44)
    # Leave the bottom band for full-body shoes/feet instead of painting the
    # title directly over them.
    name_y, title_y, sub_y = 1060, 1230, 1300
    td.text((80, name_y), name, font=f_name, fill=CREAM, stroke_width=3, stroke_fill=SHADOW)
    td.text((86, title_y), title, font=f_title, fill=GOLD, stroke_width=2, stroke_fill=SHADOW)
    if subtitle:
        td.text((88, sub_y), subtitle, font=find_font(None, 26), fill=GOLD[:3] + (235,), stroke_width=1, stroke_fill=SHADOW)

    # Seal image or generated text seal.
    seal_path = assets / "seal.png"
    if not seal_path.exists():
        seal_cfg = cfg.get("seal", {})
        if seal_cfg.get("mode") == "image" and seal_cfg.get("image"):
            src = resolve(project, seal_cfg["image"])
            if src and src.exists():
                Image.open(src).convert("RGBA").save(seal_path)
        if not seal_path.exists():
            seal_text = str(seal_cfg.get("text") or "印")
            text_seal(seal_text).save(seal_path)
    seal = Image.open(seal_path).convert("RGBA")
    seal.thumbnail((112, 112), Image.LANCZOS)
    name_w = td.textbbox((80, name_y), name, font=f_name)[2]
    sx = min(W - 160, max(80, name_w + 44))
    text.alpha_composite(seal, (sx, name_y + 20))

    td.text((W - 78, 1458), edition, font=find_font(r"C:\Windows\Fonts\georgia.ttf", 13), fill=GOLD[:3] + (210,), anchor="ra")
    td.text((W - 78, 1480), "HOLO-FLOW", font=find_font(r"C:\Windows\Fonts\georgia.ttf", 13), fill=GOLD[:3] + (150,), anchor="ra")
    text.save(assets / "text.png")

    # Static effects textures: A/B for the viewer, combined for Blender/fallback.
    groups = cfg.get("particles", {}).get("groups", {})
    a = load_group_sprites(project, "a")
    b = load_group_sprites(project, "b")
    fx_a = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fx_b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    place_static(fx_a, a, int(groups.get("a", {}).get("count", 40)), np.asarray(mask), 11)
    place_static(fx_b, b, int(groups.get("b", {}).get("count", 48)), np.asarray(mask), 12)
    for fx in (fx_a, fx_b):
        fx_alpha = np.asarray(fx.getchannel("A")).copy()
        fx_alpha[np.asarray(mask) > 24] = 0
        fx.putalpha(Image.fromarray(fx_alpha, "L"))
    fx_a.save(assets / "effects-a.png")
    fx_b.save(assets / "effects-b.png")
    fx = Image.alpha_composite(fx_a, fx_b)
    fx.save(assets / "effects.png")

    # Preview + viewer config.
    flat = bg_img.copy()
    flat.paste(subject, (0, 0), subject)
    flat = Image.alpha_composite(flat.convert("RGBA"), text).convert("RGB")
    (project / "02_assets/preview-flat.png").parent.mkdir(parents=True, exist_ok=True)
    flat.save(project / "02_assets/preview-flat.png")
    sub_preview = Image.new("RGB", (W, H), (12, 18, 28))
    sub_preview.paste(subject, (0, 0), subject)
    sub_preview.save(project / "02_assets/preview-subject.png")

    params = cfg.get("parameters", {})
    viewer_cfg = {
        "title": name,
        "subtitle": title,
        "technique": brand,
        "tagline": subtitle or "HOLO-FLOW EDITION",
        "edition": edition,
        "collection": brand,
        "description": str(cfg.get("description", "人物周边典藏流麻闪光卡。")),
        "assets": {
            "model": "./assets/card.glb",
            "subject": "./assets/subject.png",
            "background": "./assets/background.png",
            "text": "./assets/text.png",
            "lineart": "./assets/lineart.png",
            "effects": "./assets/effects-a.png",
            "effectsB": "./assets/effects-b.png",
        },
        "parameters": {
            "subjectScale": float(params.get("subjectScale", 1.0)),
            "subjectDepth": float(params.get("subjectDepth", 0.40)),
            "backgroundDepth": float(params.get("backgroundDepth", -0.30)),
            "effectsScale": 1.0,
            "effectsDepth": float(params.get("effectsDepth", 0.12)),
            "foil": float(params.get("foil", 0.85)),
        },
        # Start on gold; the first pearl click then makes a visible material change.
        "appearance": {"finish": "gold"},
        # Do not crop the feet/shoes of a full-body character by shrinking the
        # safe area. The caller can override these if the composition needs it.
        "safeArea": {"scale": 1.0, "offset": [0.0, 0.0]},
    }
    write_json(project / "card-config.json", viewer_cfg)
    write_json(assets / "prepare-report.json", {
        "reference": str(ref_path),
        "cutout": str(cut_path),
        "subject_fit": fit_mode,
        "size": [W, H],
        "sprites": {"a": len(a), "b": len(b)},
    })
    print("assets ready", assets)


if __name__ == "__main__":
    main()
