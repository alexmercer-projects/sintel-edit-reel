// Screenshots and an overflow check through Chrome's DevTools protocol.
// Usage: node tools/shot.mjs <url> <out-dir> [prefix] [views]
//   views: comma list of desktop,tablet,mobile (default all three)
//   Adds "-top.png" and "-full.png" per view and prints any element wider than the page.
import { spawn } from "node:child_process";
import { writeFileSync, mkdirSync } from "node:fs";
const [url, out = "screens", prefix = "", viewArg = "desktop,tablet,mobile", waitArg = "1800"] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const port = 9400 + Math.floor(Math.random() * 400);
const chrome = spawn("google-chrome", ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, "--user-data-dir=/tmp/tansy-cdp-" + port, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws;
for (let i = 0; i < 60; i++) {
  try { const t = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); const pg = t.find((x) => x.type === "page"); if (pg) { ws = new WebSocket(pg.webSocketDebuggerUrl); break; } } catch {}
  await sleep(200);
}
await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const pending = new Map();
ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const evalJS = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result.result.value;
await send("Page.enable"); await send("Runtime.enable");
const all = { desktop: [1440, 900, 1, false], tablet: [820, 1180, 1, false], mobile: [390, 844, 2, true], shotd: [1440, 900, 1, false], shotm: [390, 844, 2, true] };
const p = prefix ? prefix + "-" : "";
let bad = 0;
for (const name of viewArg.split(",")) {
  const [w, h, dpr, mobile] = all[name];
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: dpr, mobile });
  await send("Page.navigate", { url }); await sleep(+waitArg);
  await evalJS(`document.fonts.ready.then(()=>1)`);
  // scroll through so lazy images and reveal effects load
  await evalJS(`(async()=>{document.documentElement.style.scrollBehavior="auto";const H=document.documentElement.scrollHeight;for(let y=0;y<H;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}scrollTo(0,0);await new Promise(r=>setTimeout(r,900));return 1})()`);
  const info = await evalJS(`(() => { const cw = document.documentElement.clientWidth; const o = []; document.querySelectorAll("body *").forEach(e => { const r = e.getBoundingClientRect(); if (r.width && r.right > cw + 1 && !e.closest("[data-scroll-x]") && !(e.ownerSVGElement)) o.push(e.tagName + "." + (e.className.baseVal ?? e.className)); }); return { sw: document.documentElement.scrollWidth, cw, h: document.documentElement.scrollHeight, over: o.slice(0, 12) }; })()`);
  if (info.sw > info.cw || info.over.length) bad++;
  console.log(name, JSON.stringify(info));
  const top = await send("Page.captureScreenshot", { format: "png" });
  writeFileSync(`${out}/${p}${name}-top.png`, Buffer.from(top.result.data, "base64"));
  if (!name.startsWith("shot")) {
    const full = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width: w, height: info.h, scale: 1 } });
    writeFileSync(`${out}/${p}${name}-full.png`, Buffer.from(full.result.data, "base64"));
  }
}
ws.close(); chrome.kill();
process.exit(bad ? 1 : 0);
