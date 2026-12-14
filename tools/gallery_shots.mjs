// Section screenshots for the portfolio gallery. Usage: node tools/gallery_shots.mjs <url> <out-dir>
import { spawn } from "node:child_process";
import { writeFileSync, mkdirSync } from "node:fs";
const [url, out = "screenshots"] = process.argv.slice(2);
mkdirSync(out, { recursive: true });
const port = 9800 + Math.floor(Math.random() * 300);
const chrome = spawn("google-chrome", ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, "--user-data-dir=/tmp/sintel-cdp-" + port, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let ws;
for (let i = 0; i < 60; i++) { try { const t = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); const pg = t.find((x) => x.type === "page"); if (pg) { ws = new WebSocket(pg.webSocketDebuggerUrl); break; } } catch {} await sleep(200); }
await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const pending = new Map();
ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } });
const send = (method, params = {}) => new Promise((r) => { const i = ++id; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const evalJS = async (expr) => (await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result.result.value;
await send("Page.enable"); await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1200, height: 900, deviceScaleFactor: 1, mobile: false });
await send("Page.navigate", { url }); await sleep(2500);
await evalJS(`document.fonts.ready.then(()=>1)`);
await evalJS(`(async()=>{const H=document.documentElement.scrollHeight;for(let y=0;y<H;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,100))}scrollTo(0,0);await new Promise(r=>setTimeout(r,600));return 1})()`);
const shots = [["desktop", "#cuts", -250, 900], ["timeline", "#timeline", 0, 900], ["reframe", "#reframe", 0, 900], ["files", "#files", 0, 900]];
for (const [name, sel, off, h] of shots) {
  const y = await evalJS(`Math.max(0, document.querySelector("${sel}").getBoundingClientRect().top + scrollY + (${off}))`);
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y, width: 1200, height: h, scale: 1 } });
  writeFileSync(`${out}/gallery-${name}.png`, Buffer.from(r.result.data, "base64"));
}
await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 2, mobile: true });
await send("Page.navigate", { url }); await sleep(2000);
const m = await send("Page.captureScreenshot", { format: "png" });
writeFileSync(`${out}/gallery-mobile.png`, Buffer.from(m.result.data, "base64"));
chrome.kill(); process.exit(0);
