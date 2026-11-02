"""Patch the vendored viewer for gold/flow-A/flow-B uniforms and two textures."""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

MARKER = "// __HOLO_FLOW"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", required=True)
    args = ap.parse_args()
    web = Path(args.web).resolve()
    bundle_path = web / "app.bundle.js"
    s = bundle_path.read_text(encoding="utf-8")
    if MARKER in s:
        print("viewer already patched")
        return

    backup = bundle_path.with_name("app.bundle.original.js")
    if not backup.exists():
        shutil.copy2(bundle_path, backup)

    # 1. Shader uniforms
    uni_old = "uniform float uTime, uFoil, uScale, uDepth, uBgDepth, uFinish, uHasLine, uRelief, uSafeScale, uFxDepth, uHasFx;"
    assert s.count(uni_old) == 1, s.count(uni_old)
    s = s.replace(uni_old, uni_old[:-1] + ", uMotion, uGoldSpeed, uFlowAFlash, uFlowBFlash, uHasFxB;", 1)

    # 2. Front shader sampler list
    sampler_old = "uniform sampler2D tSubject, tBackground, tText, tLine, tEffects;"
    assert s.count(sampler_old) == 1, s.count(sampler_old)
    s = s.replace(sampler_old, "uniform sampler2D tSubject, tBackground, tText, tLine, tEffects, tEffectsB;", 1)

    # 3. Load the B texture
    load_old = """  const hasFx = !!config.assets.effects;
  const effects = hasFx ? await textureLoader.loadAsync(config.assets.effects) : new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  effects.colorSpace = NoColorSpace;
  if (!hasFx) effects.needsUpdate = true;
  [...textures, line, effects].forEach((t) => {
    t.colorSpace = NoColorSpace;
    t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  });"""
    assert s.count(load_old) == 1, s.count(load_old)
    load_new = """  const hasFx = !!config.assets.effects;
  const effects = hasFx ? await textureLoader.loadAsync(config.assets.effects) : new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  const hasFxB = !!config.assets.effectsB;
  const effectsB = hasFxB ? await textureLoader.loadAsync(config.assets.effectsB) : new DataTexture(new Uint8Array([0, 0, 0, 0]), 1, 1);
  effects.colorSpace = NoColorSpace;
  effectsB.colorSpace = NoColorSpace;
  if (!hasFx) effects.needsUpdate = true;
  if (!hasFxB) effectsB.needsUpdate = true;
  [...textures, line, effects, effectsB].forEach((t) => {
    t.colorSpace = NoColorSpace;
    t.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  });"""
    s = s.replace(load_old, load_new, 1)

    # 4. Uniform values
    obj_old = "    uHasFx: { value: hasFx ? 1 : 0 },"
    assert s.count(obj_old) == 1, s.count(obj_old)
    obj_new = """    tEffectsB: { value: effectsB },
    uHasFx: { value: hasFx ? 1 : 0 },
    uHasFxB: { value: hasFxB ? 1 : 0 },
    uMotion: { value: 1 },
    uGoldSpeed: { value: 1 },
    uFlowAFlash: { value: 1 },
    uFlowBFlash: { value: 1 },"""
    s = s.replace(obj_old, obj_new, 1)

    # 5. Sample both textures
    fx_old = "  vec4 fx = texture2D(tEffects,clamp(eu,0.,1.));"
    assert s.count(fx_old) == 1, s.count(fx_old)
    fx_new = """  vec4 fxA = texture2D(tEffects,clamp(eu,0.,1.));
  vec4 fxB = texture2D(tEffectsB,clamp(eu,0.,1.));"""
    s = s.replace(fx_old, fx_new, 1)

    # 6. Composite with per-group breath; no whole-texture scrolling
    comp_old = "  col = mix(col,fx.rgb,fx.a*(1.-uRelief)*uHasFx);"
    assert s.count(comp_old) == 1, s.count(comp_old)
    comp_new = """  // __HOLO_FLOW
  float charSolid = texture2D(tLine, clamp(su, 0.0, 1.0)).a;
  float bgOnly = 1.0 - smoothstep(0.08, 0.40, charSolid);
  float maskA = fxA.a * uHasFx * bgOnly;
  float maskB = fxB.a * uHasFxB * bgOnly;
  vec2 fxc = floor(eu * vec2(12.0, 18.0));
  float fphase = hash(fxc) * 6.28318;
  float fspeed = 0.8 + hash(fxc + 7.1) * 1.8;
  float breathA = 0.30 + 0.70 * (0.5 + 0.5 * sin(uTime * fspeed * uFlowAFlash + fphase));
  float breathB = 0.30 + 0.70 * (0.5 + 0.5 * sin(uTime * fspeed * uFlowBFlash + fphase));
  float flowWave = 0.5 + 0.5 * sin((uv.x * 0.8 + uv.y * 1.15) * 11.0 - uTime * 1.15);
  float flow = mix(0.5, flowWave, uMotion);
  col += fxA.rgb * maskA * breathA * (0.25 + 0.75 * flow) * 1.3;
  col += fxB.rgb * maskB * breathB * (0.25 + 0.75 * flow) * 1.3;"""
    s = s.replace(comp_old, comp_new, 1)

    # 6b. Three collector finishes: jade (4), ink (5), violet (6).
    film_anchor = "  if (uFinish > 2.5) {\n"
    assert s.count(film_anchor) == 1, s.count(film_anchor)
    film_new = """  if (uFinish > 5.5) {
    float hi = 0.5 + 0.5 * sin(phase * 6.28318);
    float glint = 0.5 + 0.5 * cos((phase + 0.25) * 6.28318);
    return mix(vec3(.25, .12, .34), vec3(.95, .66, 1.0), hi * .7 + glint * .3);
  }
  if (uFinish > 4.5) {
    float hi = 0.5 + 0.5 * sin(phase * 6.28318);
    float glint = 0.5 + 0.5 * cos((phase + 0.25) * 6.28318);
    return mix(vec3(.03, .12, .13), vec3(.30, .62, .57), hi * .7 + glint * .3);
  }
  if (uFinish > 3.5) {
    float hi = 0.5 + 0.5 * sin(phase * 6.28318);
    float glint = 0.5 + 0.5 * cos((phase + 0.25) * 6.28318);
    return mix(vec3(.08, .25, .14), vec3(.62, .92, .55), hi * .7 + glint * .3);
  }
  if (uFinish > 2.5) {
"""
    s = s.replace(film_anchor, film_new, 1)
    tint_old = "  if (uFinish > 2.5) col = col * vec3(1.02, .95, .78) + vec3(.05, .012, 0.0);"
    assert s.count(tint_old) == 1, s.count(tint_old)
    tint_new = """  if (uFinish > 5.5) col = col * vec3(1.05, .92, 1.12) + vec3(.02, 0.0, .04);
  else if (uFinish > 4.5) col = col * vec3(.92, 1.02, 1.0) + vec3(0.0, .015, .02);
  else if (uFinish > 3.5) col = col * vec3(.94, 1.06, .92) + vec3(.0, .02, .0);
  else if (uFinish > 2.5) col = col * vec3(1.02, .95, .78) + vec3(.05, .012, 0.0);"""
    s = s.replace(tint_old, tint_new, 1)

    # 7. Running gold rim
    anchor = "  vec4 text = texture2D(tText,uv);"
    assert s.count(anchor) == 1, s.count(anchor)
    gold = """  // __HOLO_GOLD
  float e0 = texture2D(tSubject, clamp(su, 0.0, 1.0)).a;
  float eL = texture2D(tSubject, clamp(su - vec2(0.004, 0.0), 0.0, 1.0)).a;
  float eR = texture2D(tSubject, clamp(su + vec2(0.004, 0.0), 0.0, 1.0)).a;
  float eU = texture2D(tSubject, clamp(su + vec2(0.0, 0.006), 0.0, 1.0)).a;
  float eD = texture2D(tSubject, clamp(su - vec2(0.0, 0.006), 0.0, 1.0)).a;
  float rimEdge = max(0.0, e0 - min(min(eL, eR), min(eU, eD)));
  float run = pow(0.5 + 0.5 * sin((vUv.x + vUv.y) * 24.0 - uTime * 2.4 * uGoldSpeed), 10.0);
  col += vec3(1.0, 0.70, 0.28) * rimEdge * (0.18 + 0.82 * run) * 1.35;

"""
    s = s.replace(anchor, gold + anchor, 1)

    # Make reset deterministic even when a heavy two-texture particle canvas
    # lowers the frame rate in headless verification.
    reset_old = "function reset() {\n  targetX = -0.035;"
    assert s.count(reset_old) == 1, s.count(reset_old)
    reset_new = "function reset() {\n  if (root) root.rotation.set(-0.035, -0.15, 0);\n  targetX = -0.035;"
    s = s.replace(reset_old, reset_new, 1)

    bundle_path.write_text(s, encoding="utf-8")
    print("patched", bundle_path, "chars", len(s))


if __name__ == "__main__":
    main()
