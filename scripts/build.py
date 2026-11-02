"""Stage assets into the vendored RuiC pipeline, build, inject UI and package."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
VENDOR = SKILL / "vendor" / "ruic"


def run(cmd: list[str], cwd: Path | None = None) -> None:
    print("+", " ".join(str(c) for c in cmd))
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--blender", required=True)
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--skip-verify", action="store_true")
    ap.add_argument("--browser", default=None)
    args = ap.parse_args()
    project = Path(args.project).resolve()
    stage = project / "03_build" / "ruic"
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "assets").mkdir(parents=True, exist_ok=True)
    for name in ["subject.png", "background.png", "text.png", "lineart.png", "effects.png", "effects-a.png", "effects-b.png", "seal.png"]:
        src = project / "02_assets" / name
        if src.exists():
            shutil.copy2(src, stage / "assets" / name)
    shutil.copy2(project / "card-config.json", stage / "card-config.json")

    pipeline = VENDOR / "scripts" / "run_pipeline.py"
    cmd = [sys.executable, str(pipeline), "--project", str(stage), "--blender", args.blender, "--skip-npm"]
    if args.skip_render:
        cmd.append("--skip-render")
    run(cmd, cwd=SKILL)

    web = project / "04_web"
    if web.exists():
        shutil.rmtree(web)
    shutil.copytree(stage / "web", web)
    (project / "03_build").mkdir(parents=True, exist_ok=True)
    for name in ["card.blend"]:
        src = stage / name
        if src.exists():
            shutil.copy2(src, project / "03_build" / name)
    glb = web / "assets" / "card.glb"
    if glb.exists():
        shutil.copy2(glb, project / "03_build" / "card.glb")
    hero = stage / "renders" / "hero.png"
    if hero.exists():
        shutil.copy2(hero, project / "03_build" / "hero.png")

    # The viewer uses separate A/B textures; the Blender scene uses combined effects.
    cfg = json.loads((project / "card-config.json").read_text(encoding="utf-8-sig"))
    for key, name in [("effects", "effects-a.png"), ("effectsB", "effects-b.png")]:
        src = project / "02_assets" / name
        if src.exists():
            shutil.copy2(src, web / "assets" / name)
            cfg.setdefault("assets", {})[key] = "./assets/" + name
    (web / "card-config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")

    run([sys.executable, str(SKILL / "scripts" / "patch_viewer.py"), "--web", str(web)], cwd=SKILL)
    run([
        sys.executable, str(SKILL / "scripts" / "inject_ui.py"),
        "--project", str(project), "--web", str(web),
        "--front", str(project / "02_assets" / "preview-flat.png"),
    ], cwd=SKILL)
    name = json.loads((project / "card.json").read_text(encoding="utf-8"))["character"]["name"]
    out = project / "05_out" / f"{name}-holo-flow.html"
    run([sys.executable, str(SKILL / "scripts" / "make_single.py"), "--web", str(web), "--out", str(out)], cwd=SKILL)
    front_src = project / "02_assets" / "preview-flat.png"
    if front_src.exists():
        shutil.copy2(front_src, project / "05_out" / f"{name}-front.png")
    hero_src = project / "03_build" / "hero.png"
    if hero_src.exists():
        shutil.copy2(hero_src, project / "05_out" / f"{name}-render.png")

    if not args.skip_verify:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = os.environ.copy()
        env["PORT"] = str(port)
        server = subprocess.Popen(["node", str(web / "server.mjs")], cwd=str(web), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = f"http://127.0.0.1:{port}"
            for _ in range(50):
                try:
                    urllib.request.urlopen(url + "/card-config.json", timeout=1)
                    break
                except Exception:
                    time.sleep(0.2)
            verification = project / "05_out" / "verification"
            cmd = ["node", str(VENDOR / "scripts" / "verify_web.mjs"), url, "--out", str(verification)]
            if args.browser:
                cmd.extend(["--browser", args.browser])
            run(cmd, cwd=SKILL)
            ui_cmd = ["node", str(SKILL / "scripts" / "verify_ui.mjs"), url, "--out", str(verification)]
            if args.browser:
                ui_cmd.extend(["--browser", args.browser])
            run(ui_cmd, cwd=SKILL)
        finally:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
    print("BUILT", out)


if __name__ == "__main__":
    main()
