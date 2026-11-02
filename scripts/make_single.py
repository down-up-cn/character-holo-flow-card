"""Bundle the viewer into one self-contained HTML file."""
from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path


def data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    web = Path(args.web).resolve()
    out = Path(args.out).resolve()
    html = (web / "index.html").read_text(encoding="utf-8")
    bundle = (web / "app.bundle.js").read_text(encoding="utf-8")
    css = (web / "style.css").read_text(encoding="utf-8")
    cfg = json.loads((web / "card-config.json").read_text(encoding="utf-8-sig"))

    mime = {
        "subject": "image/png",
        "background": "image/png",
        "text": "image/png",
        "lineart": "image/png",
        "effects": "image/png",
        "effectsB": "image/png",
    }
    for key, mime_type in mime.items():
        if key not in cfg.get("assets", {}):
            continue
        rel = cfg["assets"][key].replace("./", "", 1)
        cfg["assets"][key] = data_uri(web / rel, mime_type)
    model_rel = cfg["assets"]["model"].replace("./", "", 1)
    cfg["assets"]["model"] = data_uri(web / model_rel, "model/gltf-binary")

    needle = 'fetch("./card-config.json")'
    assert bundle.count(needle) == 1, f"config fetch count = {bundle.count(needle)}"
    bundle = bundle.replace(needle, "Promise.resolve({ok:true,json:()=>Promise.resolve(window.__CARD_CONFIG__)})")
    bundle = bundle.replace("</script", "<\\/script")

    assert html.count('<link rel="stylesheet" href="./style.css" />') == 1
    html = html.replace('<link rel="stylesheet" href="./style.css" />', "<style>\n" + css + "\n</style>")
    html = html.replace('<script type="module" src="./app.bundle.js"></script>', "")

    assert html.count('href="./assets/front.png"') == 1
    front = web / "assets/front.png"
    html = html.replace('href="./assets/front.png"', 'href="' + data_uri(front, "image/png") + '"')

    config_js = "window.__CARD_CONFIG__ = " + json.dumps(cfg, ensure_ascii=False) + ";"
    html = html.replace(
        "</body>",
        "<script>\n" + config_js + "\n</script>\n<script type=\"module\">\n" + bundle + "\n</script>\n</body>",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print("wrote", out, f"{out.stat().st_size / 1024 / 1024:.1f} MB")


if __name__ == "__main__":
    main()
