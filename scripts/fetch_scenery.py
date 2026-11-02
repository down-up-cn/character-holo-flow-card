"""A2: search Wikimedia Commons for licensed scenery references.

Only CC0, public-domain, CC BY and CC BY-SA results are accepted. Attribution
metadata is written next to every downloaded candidate. This is a *reference
finder*: the agent/uploader still chooses a candidate and runs extract_scenery.
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

UA = "character-holo-flow-card/0.2 (local card authoring; contact: local)"
API = "https://commons.wikimedia.org/w/api.php"


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def allowed(license_name: str) -> bool:
    s = (license_name or "").lower()
    if "noncommercial" in s or "no derivative" in s or "fair use" in s:
        return False
    return any(k in s for k in ["cc0", "public domain", "cc by", "cc-by", "pd-"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--query", required=True, help="e.g. 'white flower', 'jellyfish', 'bubble'")
    ap.add_argument("--limit", type=int, default=12)
    args = ap.parse_args()
    project = Path(args.project).resolve()
    outdir = project / "02_assets" / "scenery" / "web"
    outdir.mkdir(parents=True, exist_ok=True)

    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {args.query}",
        "gsrnamespace": "6",
        "gsrlimit": str(max(1, min(args.limit, 30))),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime",
        "iiurlwidth": "1200",
        "format": "json",
    }
    try:
        data = get_json(API + "?" + urllib.parse.urlencode(params))
    except Exception as exc:
        raise SystemExit(
            "Wikimedia request failed: "
            + str(exc)
            + "\nThis sandbox may block TLS. Use the harness web-search/browser or ask the uploader for a licensed scenery image; do not substitute an unlicensed image."
        )
    pages = list((data.get("query", {}).get("pages", {}) or {}).values())
    items = []
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        name = meta.get("LicenseShortName", {}).get("value", "")
        if not allowed(name):
            continue
        url = info.get("thumburl") or info.get("url")
        if not url:
            continue
        items.append({
            "title": page.get("title", ""),
            "url": url,
            "descriptionurl": info.get("descriptionurl", ""),
            "license": name,
            "artist": meta.get("Artist", {}).get("value", ""),
            "licenseurl": meta.get("LicenseUrl", {}).get("value", ""),
        })
        if len(items) >= args.limit:
            break

    font = ImageFont.truetype(r"C:\Windows\Fonts\consola.ttf", 13) if Path(r"C:\Windows\Fonts\consola.ttf").exists() else ImageFont.load_default()
    cell = 170
    sheet = Image.new("RGB", (cell * 4, cell * ((max(len(items), 1) + 3) // 4) + 24), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    for i, item in enumerate(items):
        try:
            req = urllib.request.Request(item["url"], headers={"User-Agent": UA})
            raw = urllib.request.urlopen(req, timeout=30).read()
            path = outdir / f"web-{i:02d}.img"
            path.write_bytes(raw)
            im = Image.open(path).convert("RGB")
            item["file"] = str(path)
            thumb = im.copy()
            thumb.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
            x, y = (i % 4) * cell, (i // 4) * cell + 20
            sheet.paste(thumb, (x + 4, y))
            draw.text((x + 4, y - 17), f"{i:02d} {item['license'][:18]}", font=font, fill=(235, 225, 205))
        except Exception as exc:
            item["error"] = str(exc)
    sheet.save(outdir / "web-sheet.png")
    (outdir / "web.json").write_text(json.dumps({"query": args.query, "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"query": args.query, "count": len(items), "sheet": str(outdir / "web-sheet.png")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
