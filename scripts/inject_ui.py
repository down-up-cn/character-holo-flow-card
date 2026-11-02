"""Inject the front download, motion toggle, depth/flow panels and two-canvas CPU flow."""
from __future__ import annotations

import argparse
import base64
import json
from io import BytesIO
from pathlib import Path

from PIL import Image

from common import load_config


def b64(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--web", required=True)
    ap.add_argument("--front", required=True)
    args = ap.parse_args()
    project = Path(args.project).resolve()
    web = Path(args.web).resolve()
    card = load_config(project)
    viewer = json.loads((web / "card-config.json").read_text(encoding="utf-8-sig"))
    html_path = web / "index.html"
    html = html_path.read_text(encoding="utf-8")
    changed = False
    name = str(card.get("character", {}).get("name", "角色"))
    groups = card.get("particles", {}).get("groups", {})
    label_a = str(groups.get("a", {}).get("label", "流麻 A"))
    label_b = str(groups.get("b", {}).get("label", "流麻 B"))
    params = viewer.get("parameters", {})
    brand = str(card.get("brand", "典藏"))

    # Make the collector shell generic instead of shipping the base template's brand.
    html = html.replace("<title>白相 · White Atelier</title>", f"<title>{name} · {brand}</title>")
    html = html.replace('aria-label="白相首页"', f'aria-label="{brand} 首页"')
    html = html.replace('<span class="wordmark-cn">白相<span class="brand-dot"></span></span>', f'<span class="wordmark-cn">{brand}<span class="brand-dot"></span></span>')
    html = html.replace('<span class="wordmark-en">WHITE ATELIER</span>', '<span class="wordmark-en">HOLO-FLOW</span>')
    html = html.replace('<p class="dialog-mark">白相</p>', f'<p class="dialog-mark">{brand}</p>')
    # The template splits some tags across lines; replace any remaining base brand.
    html = html.replace("白相", brand)
    changed = True

    if 'id="download-front"' not in html:
        link = (
            f'        <a class="download-front" id="download-front" href="./assets/front.png" '
            f'download="{name}-正面.png" aria-label="保存正面图" title="保存正面图">正面图</a>\n'
        )
        html = html.replace('<div class="header-actions">', '<div class="header-actions">\n' + link, 1)
        changed = True

    if 'id="motion-toggle"' not in html:
        motion = (
            '        <button class="motion-toggle" id="motion-toggle" type="button" '
            'aria-pressed="true" title="切换静态/动态流麻">动态</button>\n'
        )
        html = html.replace('<div class="header-actions">', '<div class="header-actions">\n' + motion, 1)
        changed = True

    if 'id="flow-toggle"' not in html:
        idx = html.find('id="depth-toggle"')
        close = html.find("</button>", idx)
        if idx >= 0 and close >= 0:
            close += len("</button>")
            button = (
                '\n        <button id="flow-toggle" class="depth-toggle flow-toggle" type="button" '
                'aria-controls="flow-panel" aria-expanded="false" '
                'aria-label="显示或隐藏流麻调整" title="显示或隐藏流麻调整">'
                '<i data-lucide="sliders-horizontal"></i><span>流麻调整</span></button>'
            )
            html = html[:close] + button + html[close:]
            changed = True

    if 'id="flow-panel"' not in html:
        idx = html.find('id="parameter-panel"')
        end = html.find("</section>", idx)
        if idx >= 0 and end >= 0:
            panel = f"""
        <div class="parameter-panel flow-panel" id="flow-panel" hidden>
          <div class="panel-heading"><span>流麻与闪光</span><button class="panel-reset" id="flow-reset" type="button" aria-label="重置流麻参数">重置</button></div>
          <label class="range-row" for="gold-speed"><span>金边流光速度</span><output id="gold-speed-value"></output
            ><input id="gold-speed" type="range" min="0.2" max="3" step="0.05" value="1"
          /></label>
          <label class="range-row" for="flow-a-flash"><span>{label_a} 闪光速度</span><output id="flow-a-flash-value"></output
            ><input id="flow-a-flash" type="range" min="0.2" max="2.5" step="0.05" value="1"
          /></label>
          <label class="range-row" for="flow-b-flash"><span>{label_b} 闪光速度</span><output id="flow-b-flash-value"></output
            ><input id="flow-b-flash" type="range" min="0.2" max="2.5" step="0.05" value="1"
          /></label>
          <label class="range-row" for="fall-speed"><span>坠落速度</span><output id="fall-speed-value"></output
            ><input id="fall-speed" type="range" min="0.3" max="2.5" step="0.05" value="1"
          /></label>
          <label class="range-row" for="density"><span>流麻密度</span><output id="density-value"></output
            ><input id="density" type="range" min="0.4" max="1.3" step="0.05" value="0.8"
          /></label>
        </div>
"""
            html = html[:end] + panel + html[end:]
            changed = True

    if 'id="depth-reset"' not in html:
        html = html.replace(
            "<span>景深与构图</span>",
            '<span>景深与构图</span><button class="panel-reset" id="depth-reset" type="button" aria-label="重置景深参数">重置</button>',
            1,
        )
        changed = True

    if 'data-edition-finish' not in html:
        anchor = '            </div>\n            <span id="finish-name">'
        swatches = """              <button class="swatch edition-jade" data-edition-finish="jade" aria-pressed="false" aria-label="竹青" title="竹青"></button>
              <button class="swatch edition-ink" data-edition-finish="ink" aria-pressed="false" aria-label="墨玉" title="墨玉"></button>
              <button class="swatch edition-violet" data-edition-finish="violet" aria-pressed="false" aria-label="紫霞" title="紫霞"></button>
"""
        assert html.count(anchor) == 1, html.count(anchor)
        html = html.replace(anchor, swatches + anchor, 1)
        changed = True

    if "__EDITION_FINISH" not in html:
        edition_script = """
<script>
// __EDITION_FINISH
(function () {
  var FINISH = { jade: 4, ink: 5, violet: 6 };
  var NAMES = { jade: "竹青", ink: "墨玉", violet: "紫霞" };
  var edition = document.querySelectorAll("[data-edition-finish]");
  var base = document.querySelectorAll("[data-finish]");
  function clear() {
    edition.forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
  }
  function clearBase() {
    base.forEach(function (b) { b.setAttribute("aria-pressed", "false"); });
  }
  function label() {
    edition.forEach(function (b) {
      b.dataset.name = b.getAttribute("aria-label") || b.title || "";
    });
    base.forEach(function (b) {
      b.dataset.name = b.getAttribute("aria-label") || b.title || "";
    });
  }
  label();
  edition.forEach(function (b) {
    b.addEventListener("click", function () {
      var u = window.__holo && window.__holo.uniforms;
      if (!u || !u.uFinish) return;
      clear();
      clearBase();
      b.setAttribute("aria-pressed", "true");
      u.uFinish.value = FINISH[b.dataset.editionFinish];
      var name = document.getElementById("finish-name");
      if (name) name.textContent = NAMES[b.dataset.editionFinish];
    });
  });
  base.forEach(function (b) {
    b.addEventListener("click", clear);
  });
})();
</script>
"""
        html = html.replace("</body>", edition_script + "</body>", 1)
        changed = True

    if "__MOTION_TOGGLE" not in html:
        script = """
<script>
// __MOTION_TOGGLE
(function () {
  var btn = document.getElementById("motion-toggle");
  if (!btn) return;
  function apply(on) {
    var u = window.__holo && window.__holo.uniforms && window.__holo.uniforms.uMotion;
    if (u) u.value = on ? 1 : 0;
    btn.textContent = on ? "动态" : "静态";
    btn.setAttribute("aria-pressed", on ? "true" : "false");
  }
  btn.addEventListener("click", function () {
    var u = window.__holo && window.__holo.uniforms && window.__holo.uniforms.uMotion;
    if (!u) return;
    apply(u.value < 0.5);
  });
})();
</script>
"""
        html = html.replace("</body>", script + "</body>", 1)
        changed = True

    if "__FLOW_PANEL" not in html:
        depth_defaults = {
            "scale": float(params.get("subjectScale", 1.08)),
            "depth": float(params.get("subjectDepth", 0.40)),
            "fx-depth": float(params.get("effectsDepth", 0.12)),
            "bg-depth": float(params.get("backgroundDepth", -0.30)),
        }
        flow_script = """
<script>
// __FLOW_PANEL
(function () {
  window.__flowSettings = window.__flowSettings || { fall: 1, density: 0.8 };
  var depthDefaults = __DEPTH_DEFAULTS__;
  function setU(name, value) {
    var u = window.__holo && window.__holo.uniforms && window.__holo.uniforms[name];
    if (u) u.value = value;
  }
  function bind(id, outId, fn, fmt) {
    var el = document.getElementById(id);
    var out = document.getElementById(outId);
    if (!el || !out) return;
    function sync() { var v = Number(el.value); out.textContent = fmt(v); fn(v); }
    el.addEventListener("input", sync);
    sync();
  }
  bind("gold-speed", "gold-speed-value", function (v) { setU("uGoldSpeed", v); }, function (v) { return v.toFixed(2); });
  bind("flow-a-flash", "flow-a-flash-value", function (v) { setU("uFlowAFlash", v); }, function (v) { return v.toFixed(2); });
  bind("flow-b-flash", "flow-b-flash-value", function (v) { setU("uFlowBFlash", v); }, function (v) { return v.toFixed(2); });
  bind("fall-speed", "fall-speed-value", function (v) { window.__flowSettings.fall = v; }, function (v) { return v.toFixed(2); });
  bind("density", "density-value", function (v) { window.__flowSettings.density = v; window.__flowRedraw = true; }, function (v) { return v.toFixed(2); });

  function setVal(id, value) {
    var el = document.getElementById(id);
    if (!el) return;
    el.value = value;
    el.dispatchEvent(new Event("input", { bubbles: true }));
  }
  var d = document.getElementById("depth-reset");
  if (d) d.addEventListener("click", function () { Object.keys(depthDefaults).forEach(function (id) { setVal(id, depthDefaults[id]); }); });
  var f = document.getElementById("flow-reset");
  if (f) f.addEventListener("click", function () {
    ["gold-speed", "flow-a-flash", "flow-b-flash", "fall-speed"].forEach(function (id) { setVal(id, 1); });
    setVal("density", 0.8);
  });

  var flowBtn = document.getElementById("flow-toggle");
  var flowPanel = document.getElementById("flow-panel");
  var depthBtn = document.getElementById("depth-toggle");
  var depthPanel = document.getElementById("parameter-panel");
  var flowHome = flowPanel ? flowPanel.parentElement : null;
  var narrow = window.matchMedia("(max-width:960px)");
  function placeFlow() {
    if (!flowPanel) return;
    if (narrow.matches) {
      var main = document.querySelector("main");
      if (main && flowPanel.parentElement !== main) main.appendChild(flowPanel);
    } else if (flowHome && flowPanel.parentElement !== flowHome) {
      flowHome.appendChild(flowPanel);
    }
  }
  placeFlow();
  window.addEventListener("resize", placeFlow);
  if (flowBtn && flowPanel) {
    flowBtn.addEventListener("click", function () {
      var open = flowPanel.hidden;
      flowPanel.hidden = !open;
      flowBtn.setAttribute("aria-expanded", String(open));
      if (open && narrow.matches) {
        setTimeout(function () {
          flowPanel.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }, 60);
      }
      if (open && !narrow.matches && depthBtn && depthPanel) {
        depthPanel.hidden = true;
        depthBtn.setAttribute("aria-expanded", "false");
      }
    });
    if (depthBtn) depthBtn.addEventListener("click", function () {
      if (!narrow.matches) {
        flowPanel.hidden = true;
        flowBtn.setAttribute("aria-expanded", "false");
      }
    });
  }
})();
</script>
"""
        flow_script = flow_script.replace("__DEPTH_DEFAULTS__", json.dumps(depth_defaults))
        html = html.replace("</body>", flow_script + "</body>", 1)
        changed = True

    if "__CPU_FLOW" not in html:
        sprite_dir = project / "02_assets" / "sprites"
        a_files = sorted((sprite_dir / "group-a").glob("*.png"))
        b_files = sorted((sprite_dir / "group-b").glob("*.png"))
        lineart = Image.open(web / "assets" / "lineart.png").convert("RGBA")
        mask_img = Image.new("RGBA", (1024, 1536), (255, 255, 255, 0))
        mask_img.putalpha(lineart.getchannel("A").resize((1024, 1536), Image.LANCZOS))
        buf = BytesIO()
        mask_img.save(buf, "PNG")
        mask_uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        group_cfg = card.get("particles", {}).get("groups", {})
        count_a = int(group_cfg.get("a", {}).get("count", 40))
        count_b = int(group_cfg.get("b", {}).get("count", 48))

        flow_template = r"""
<script>
// __CPU_FLOW
(function () {
  var A = __SPRITES_A__;
  var B = __SPRITES_B__;
  var MASK = "__MASK__";
  var W = 1024, H = 1536;
  window.__flowSettings = window.__flowSettings || { fall: 1, density: 0.8 };
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var canvasA = document.createElement("canvas"), canvasB = document.createElement("canvas");
  canvasA.width = W; canvasA.height = H; canvasB.width = W; canvasB.height = H;
  var ctxA = canvasA.getContext("2d"), ctxB = canvasB.getContext("2d");
  var maskImg = new Image(), imgsA = [], imgsB = [];
  var partsA = [], partsB = [], holo = null, texA = null, texB = null;
  var t = 0, last = 0, lastDraw = 0, ready = false, pending = 0;

  function rand(a, b) { return a + Math.random() * (b - a); }
  function add(list, imgs, count) {
    for (var i = 0; i < count && imgs.length; i++) {
      var img = imgs[i % imgs.length];
      var target = rand(28, 72);
      var s = target / Math.max(img.width, img.height);
      list.push({
        img: img, w: img.width * s, h: img.height * s,
        x: rand(0, W), y: rand(0, H), baseX: rand(0, W),
        speed: rand(10, 26), sway: rand(8, 30), freq: rand(0.35, 1.15),
        phase: rand(0, Math.PI * 2), rot: rand(0, Math.PI * 2),
        rotSpeed: rand(-0.18, 0.18), flip: Math.random() < 0.5 ? -1 : 1,
        alpha: rand(0.72, 1.0)
      });
    }
  }
  function drawGroup(ctx, parts, tex) {
    ctx.clearRect(0, 0, W, H);
    var density = (window.__flowSettings && window.__flowSettings.density) || 0.8;
    var active = Math.min(parts.length, Math.round(parts.length * density));
    for (var i = 0; i < active; i++) {
      var p = parts[i];
      ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot); ctx.scale(p.flip, 1);
      ctx.globalAlpha = p.alpha; ctx.drawImage(p.img, -p.w / 2, -p.h / 2, p.w, p.h); ctx.restore();
    }
    ctx.globalCompositeOperation = "destination-out";
    ctx.drawImage(maskImg, 0, 0, W, H);
    ctx.globalCompositeOperation = "source-over";
    if (tex) tex.needsUpdate = true;
  }
  function draw() { drawGroup(ctxA, partsA, texA); drawGroup(ctxB, partsB, texB); ready = true; }
  function update(dt) {
    var fall = (window.__flowSettings && window.__flowSettings.fall) || 1;
    [ [partsA], [partsB] ].forEach(function (entry) {
      entry[0].forEach(function (p) {
        p.y += p.speed * fall * dt;
        p.baseX += Math.sin(t * 0.13 + p.phase) * 0.7 * dt;
        p.x = p.baseX + Math.sin(t * p.freq + p.phase) * p.sway;
        p.rot += p.rotSpeed * dt;
        if (p.y > H + 40 || p.baseX < -60 || p.baseX > W + 60) {
          p.y = -40; p.baseX = rand(10, W - 10); p.phase = rand(0, Math.PI * 2); p.alpha = rand(0.72, 1.0);
        }
      });
    });
  }
  function frame(now) {
    requestAnimationFrame(frame);
    if (!ready || !texA || !texB) return;
    if (now - lastDraw < 50) return;
    var dt = Math.min(0.05, (now - last) / 1000);
    last = now; lastDraw = now;
    var motion = !reduce && holo.uniforms.uMotion && holo.uniforms.uMotion.value > 0.5;
    if (!motion) { if (window.__flowRedraw) { window.__flowRedraw = false; draw(); } return; }
    t += dt; update(dt); draw();
  }
  function loaded() {
    pending--;
    if (pending > 0) return;
    add(partsA, imgsA, __COUNT_A__);
    add(partsB, imgsB, __COUNT_B__);
    last = performance.now(); draw(); requestAnimationFrame(frame);
  }
  function boot() {
    holo = window.__holo;
    if (!holo || !holo.uniforms || !holo.uniforms.tEffects || !holo.uniforms.tEffectsB) { setTimeout(boot, 120); return; }
    texA = holo.uniforms.tEffects.value;
    texB = holo.uniforms.tEffectsB.value;
    texA.image = canvasA; texA.needsUpdate = true;
    texB.image = canvasB; texB.needsUpdate = true;
    pending = 1 + A.length + B.length;
    maskImg.onload = loaded; maskImg.src = MASK;
    A.forEach(function (src) { var im = new Image(); im.onload = loaded; im.src = src; imgsA.push(im); });
    B.forEach(function (src) { var im = new Image(); im.onload = loaded; im.src = src; imgsB.push(im); });
  }
  boot();
})();
</script>
"""
        flow = flow_template.replace("__SPRITES_A__", json.dumps([b64(p) for p in a_files]))
        flow = flow.replace("__SPRITES_B__", json.dumps([b64(p) for p in b_files]))
        flow = flow.replace("__MASK__", mask_uri)
        flow = flow.replace("__COUNT_A__", str(count_a)).replace("__COUNT_B__", str(count_b))
        html = html.replace("</body>", flow + "</body>", 1)
        changed = True

    if changed:
        html_path.write_text(html, encoding="utf-8")

    # CSS for the new controls
    css_path = web / "style.css"
    css = css_path.read_text(encoding="utf-8")
    if ".download-front" not in css:
        css += """
.download-front { display:inline-flex; align-items:center; height:42px; padding:0 15px; border-radius:999px; background:#f1eae5; color:#242625; font-size:11px; letter-spacing:.08em; text-decoration:none; transition:background .18s; }
.download-front:hover { background:#e6ddd7; }
"""
    if ".motion-toggle" not in css:
        css += """
.motion-toggle { display:inline-flex; align-items:center; justify-content:center; height:42px; padding:0 14px; border:0; border-radius:999px; background:#e8e2dc; color:#2a2a28; font-size:11px; letter-spacing:.08em; cursor:pointer; }
.motion-toggle[aria-pressed="true"] { background:#242625; color:#f5eee3; }
.motion-toggle { margin-right: 2px; }
"""
    if ".flow-panel" not in css:
        css += """
.panel-reset { border:1px solid #d8dbd5; border-radius:4px; background:transparent; color:#777d72; font-size:10px; letter-spacing:.08em; padding:3px 7px; cursor:pointer; }
.panel-reset:hover { color:#242625; background:#fff; }
.flow-panel[hidden] { display:none; }
@media (max-width:960px) {
  .finish-cluster { flex-wrap: wrap; }
  .flow-panel {
    position: static;
    width: calc(100% - 48px);
    margin: 24px auto 0;
    box-shadow: none;
    background: #f1f2ee;
    max-height: none;
    overflow: visible;
  }
}
@media (max-width:760px) { .download-front, .motion-toggle { height:38px; padding:0 10px; font-size:10px; } }
"""
    if ".edition-jade" not in css:
        css += """
.swatch.edition-jade { background: radial-gradient(circle at 74% 24%, #dcf4ba, #3f8a58 48%, #102619); }
.swatch.edition-ink { background: radial-gradient(circle at 74% 24%, #c5ddd7, #1c373a 48%, #070b0c); }
.swatch.edition-violet { background: radial-gradient(circle at 74% 24%, #f2c6f0, #6d3f85 48%, #1a0e24); }
.finish-heading { flex-wrap: wrap; gap: 6px; }
.finish-heading > span:first-child { white-space: nowrap; }
.finish-heading .swatches { flex-wrap: wrap; }
.finish-control { min-width: 390px; }
@media (max-width:960px) { .finish-control { min-width: 0; width: 100%; } }
"""
    if ".finish-control { min-width: 390px" not in css:
        css += """
.finish-heading { flex-wrap: wrap; gap: 6px; }
.finish-heading > span:first-child { white-space: nowrap; }
.finish-heading .swatches { flex-wrap: wrap; }
.finish-control { min-width: 390px; }
@media (max-width:960px) { .finish-control { min-width: 0; width: 100%; } }
"""
    if ".depth-toggle { white-space: nowrap" not in css:
        css += """
.depth-toggle { white-space: nowrap; flex-shrink: 0; }
.finish-control { min-width: 0; width: 360px; flex: 0 0 360px; }
@media (max-width:960px) { .finish-control { width: 100%; flex: 1 1 100%; } }
@media (max-width:960px) {
  .swatches { gap: 10px; row-gap: 22px; }
  .swatch { margin-bottom: 14px; }
  .swatch::before {
    content: attr(data-name);
    position: absolute;
    top: 27px;
    left: 50%;
    transform: translateX(-50%);
    color: #777d72;
    font-size: 9px;
    line-height: 1;
    white-space: nowrap;
  }
}
"""
    if ".finish-heading > span:last-child { display: none; }" not in css:
        css += """
@media (max-width:960px) { .finish-heading > span:last-child { display: none; } }
"""
    if card.get("ui", {}).get("back") is False and not card.get("back") and "#back { display:none" not in css:
        css += "\n#back { display: none !important; }\n"
    css_path.write_text(css, encoding="utf-8")

    front_src = Path(args.front).resolve()
    front_dst = web / "assets" / "front.png"
    front_dst.parent.mkdir(parents=True, exist_ok=True)
    if front_src.exists():
        front_dst.write_bytes(front_src.read_bytes())
    print("injected UI ->", web)


if __name__ == "__main__":
    main()
