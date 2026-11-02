/**
 * UI verification for character-holo-flow-card.
 *
 * Usage:
 *   node scripts/verify_ui.mjs <url> --out <dir> [--browser <edge>]
 *
 * Requires a running viewer (build.py starts one for you). It checks the flow
 * panel, all five sliders, both resets, and the static/dynamic toggle through
 * real DOM events and the live uniforms.
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const args = process.argv.slice(2);
const url = args.find((a) => !a.startsWith("--") && /^https?:/.test(a));
const outDir = args.includes("--out") ? args[args.indexOf("--out") + 1] : "verification";
const browserArg = args.includes("--browser") ? args[args.indexOf("--browser") + 1] : null;
if (!url) {
  console.error("usage: node scripts/verify_ui.mjs <url> --out <dir> [--browser <path>]");
  process.exit(2);
}
fs.mkdirSync(outDir, { recursive: true });

function findBrowser() {
  if (browserArg) return browserArg;
  if (process.env.EDGE_PATH) return process.env.EDGE_PATH;
  const candidates = [
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
    "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  ];
  return candidates.find((p) => fs.existsSync(p)) || "msedge.exe";
}

const port = 9334 + Math.floor(Math.random() * 400);
const profile = path.join(process.env.TEMP || ".", `holo-flow-ui-${Date.now()}`);
const child = spawn(findBrowser(), [
  "--headless=new",
  `--remote-debugging-port=${port}`,
  `--user-data-dir=${profile}`,
  "--no-first-run",
  "about:blank",
], { stdio: "ignore" });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function target() {
  for (let i = 0; i < 80; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = list.find((t) => t.type === "page");
      if (page) return page;
    } catch {}
    await sleep(200);
  }
  throw new Error("no CDP target");
}

const page = await target();
const ws = new WebSocket(page.webSocketDebuggerUrl);
let seq = 0;
const pending = new Map();
const failures = [];
ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  if (msg.id && pending.has(msg.id)) {
    pending.get(msg.id)(msg);
    pending.delete(msg.id);
  }
};
function send(method, params = {}) {
  return new Promise((resolve) => {
    const id = ++seq;
    pending.set(id, resolve);
    ws.send(JSON.stringify({ id, method, params }));
  });
}
async function evaluate(expression) {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.result?.exceptionDetails) throw new Error(r.result.exceptionDetails.text || "evaluate failed");
  return r.result?.result?.value;
}
function check(name, ok, detail) {
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}  — ${detail}`);
  if (!ok) failures.push({ name, detail });
}
async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(outDir, name), Buffer.from(r.result.data, "base64"));
}

try {
  await new Promise((resolve) => (ws.onopen = resolve));
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: 1400, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url });
  await sleep(2500);
  for (let i = 0; i < 50; i++) {
    if (await evaluate("!!(window.__holo && window.__holo.ready)")) break;
    await sleep(200);
  }
  check("viewer ready", await evaluate("!!(window.__holo && window.__holo.ready)"), "window.__holo.ready");
  const backVisible = await evaluate(`(() => {
    const b = document.getElementById("back");
    return !!b && getComputedStyle(b).display !== "none" && b.getBoundingClientRect().width > 0;
  })()`);
  check("back button visible", backVisible, String(backVisible));

  const initial = await evaluate(`(() => ({
    depth: ["scale","depth","fx-depth","bg-depth"].map(id => Number(document.getElementById(id).value)),
    flow: ["gold-speed","flow-a-flash","flow-b-flash","fall-speed","density"].map(id => Number(document.getElementById(id).value)),
    flowHidden: document.getElementById("flow-panel").hidden
  }))()`);

  const opened = await evaluate(`(() => {
    const b = document.getElementById("flow-toggle");
    b.click();
    return {
      hidden: document.getElementById("flow-panel").hidden,
      expanded: b.getAttribute("aria-expanded"),
      sliders: document.querySelectorAll("#flow-panel input[type=range]").length,
      depthHidden: document.getElementById("parameter-panel").hidden
    };
  })()`);
  check("flow panel opens", opened.hidden === false && opened.expanded === "true", JSON.stringify(opened));
  check("flow panel has five sliders", opened.sliders === 5, String(opened.sliders));
  check("flow panel hides depth panel", opened.depthHidden === true, String(opened.depthHidden));

  const changed = await evaluate(`(() => {
    const set = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event("input", {bubbles:true})); };
    set("gold-speed", "2.2");
    set("flow-a-flash", "1.7");
    set("flow-b-flash", "0.6");
    set("fall-speed", "1.8");
    set("density", "1.2");
    return {
      gold: window.__holo?.uniforms?.uGoldSpeed?.value,
      a: window.__holo?.uniforms?.uFlowAFlash?.value,
      b: window.__holo?.uniforms?.uFlowBFlash?.value,
      fall: window.__flowSettings?.fall,
      density: window.__flowSettings?.density,
      labels: [...document.querySelectorAll("#flow-panel output")].map(o => o.textContent)
    };
  })()`);
  check("five flow sliders drive uniforms/settings",
    changed.gold === 2.2 && changed.a === 1.7 && changed.b === 0.6 && changed.fall === 1.8 && changed.density === 1.2,
    JSON.stringify(changed));

  const resetFlow = await evaluate(`(() => {
    document.getElementById("flow-reset").click();
    return {
      values: ["gold-speed","flow-a-flash","flow-b-flash","fall-speed","density"].map(id => Number(document.getElementById(id).value)),
      a: window.__holo?.uniforms?.uFlowAFlash?.value,
      b: window.__holo?.uniforms?.uFlowBFlash?.value,
      fall: window.__flowSettings?.fall,
      density: window.__flowSettings?.density
    };
  })()`);
  check("flow reset restores defaults",
    JSON.stringify(resetFlow.values) === JSON.stringify([1, 1, 1, 1, 0.8]) && resetFlow.a === 1 && resetFlow.b === 1 && resetFlow.fall === 1 && resetFlow.density === 0.8,
    JSON.stringify(resetFlow));
  await shot("flow-panel.png");

  const closed = await evaluate(`(() => {
    document.getElementById("flow-toggle").click();
    return {
      hidden: document.getElementById("flow-panel").hidden,
      expanded: document.getElementById("flow-toggle").getAttribute("aria-expanded"),
      scrollY
    };
  })()`);
  check("flow panel closes without scrolling", closed.hidden === true && closed.expanded === "false" && closed.scrollY === 0, JSON.stringify(closed));

  const resetDepth = await evaluate(`(() => {
    document.getElementById("depth-toggle").click();
    document.getElementById("depth-reset").click();
    return {
      values: ["scale","depth","fx-depth","bg-depth"].map(id => Number(document.getElementById(id).value)),
      scale: window.__holo?.uniforms?.uScale?.value,
      depth: window.__holo?.uniforms?.uDepth?.value,
      fx: window.__holo?.uniforms?.uFxDepth?.value,
      bg: window.__holo?.uniforms?.uBgDepth?.value,
      flowHidden: document.getElementById("flow-panel").hidden
    };
  })()`);
  check("depth reset restores defaults",
    JSON.stringify(resetDepth.values) === JSON.stringify(initial.depth) &&
    resetDepth.scale === initial.depth[0] && resetDepth.depth === initial.depth[1] &&
    resetDepth.fx === initial.depth[2] && resetDepth.bg === initial.depth[3],
    JSON.stringify({ resetDepth, initialDepth: initial.depth }));
  check("depth panel hides flow panel", resetDepth.flowHidden === true, String(resetDepth.flowHidden));
  await shot("depth-panel.png");

  const toggled = await evaluate(`(() => {
    const b = document.getElementById("motion-toggle");
    b.click();
    const off = {value: window.__holo?.uniforms?.uMotion?.value, label: b.textContent};
    b.click();
    return {off, on: {value: window.__holo?.uniforms?.uMotion?.value, label: b.textContent}};
  })()`);
  check("motion toggle switches static/dynamic",
    toggled.off.value === 0 && toggled.off.label === "静态" && toggled.on.value === 1 && toggled.on.label === "动态",
    JSON.stringify(toggled));

  const editions = await evaluate(`(() => {
    const out = [];
    document.querySelectorAll("[data-edition-finish]").forEach((b) => {
      b.click();
      out.push({
        key: b.dataset.editionFinish,
        value: window.__holo?.uniforms?.uFinish?.value,
        name: document.getElementById("finish-name")?.textContent,
        pressed: b.getAttribute("aria-pressed")
      });
    });
    return {
      out,
      basePressed: [...document.querySelectorAll("[data-finish][aria-pressed='true']")].length,
      editionPressed: [...document.querySelectorAll("[data-edition-finish][aria-pressed='true']")].length,
      named: [...document.querySelectorAll("[data-finish],[data-edition-finish]")].filter(b => b.dataset.name).length
    };
  })()`);
  const editionOk = editions.out.length === 3 &&
    editions.out[0].key === "jade" && editions.out[0].value === 4 && editions.out[0].name === "竹青" &&
    editions.out[1].key === "ink" && editions.out[1].value === 5 && editions.out[1].name === "墨玉" &&
    editions.out[2].key === "violet" && editions.out[2].value === 6 && editions.out[2].name === "紫霞" &&
    editions.basePressed === 0 && editions.editionPressed === 1 && editions.named >= 7;
  check("three collector finishes (jade/ink/violet)", editionOk, JSON.stringify(editions));
  await shot("edition-finish.png");

  if (failures.length) {
    console.error(JSON.stringify({ pass: false, failures }, null, 2));
    process.exitCode = 1;
  } else {
    console.log("UI checks passed");
  }
} catch (error) {
  console.error("UI verification failed:", error);
  process.exitCode = 1;
} finally {
  ws.close();
  child.kill();
}
