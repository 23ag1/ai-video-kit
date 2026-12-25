// node render-chapter.mjs <name> <url> <dur_s> <mode: async|sync> [fps=60]
import { chromium } from "<tmp>";
import fs from "node:fs";
const [,, name, url, dur, mode, fpsArg] = process.argv;
const fps = +(fpsArg || 60), n = Math.round(+dur * fps);
const out = `~/films/one-drop/out/frames/${name}`; fs.mkdirSync(out, { recursive: true });
const br = await chromium.launch({ channel: "chrome", args: ["--enable-gpu", "--ignore-gpu-blocklist", "--allow-file-access-from-files"] });
const page = await (await br.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage();
page.on("pageerror", (e) => console.log(name, "pageerror", e.message));
await page.goto(url, { waitUntil: "load" });
await page.evaluate(async () => { await document.fonts.ready; if (window.ready) await window.ready(); });
await page.waitForTimeout(1500);
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  const f = `${out}/m${String(i).padStart(5, "0")}.jpg`;
  if (fs.existsSync(f) && fs.statSync(f).size > 1000 && process.env.RESUME) continue;
  const t = i / fps;
  if (mode === "async") await page.evaluate((tt) => window.renderAsync(tt), t);
  else await page.evaluate(async (tt) => { window.render(tt); await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))); }, t);
  await page.screenshot({ path: f, type: "jpeg", quality: 95 });
  if (i % 300 === 0) console.log(name, i, "/", n, Math.round((Date.now() - t0) / 1000) + "s");
}
console.log(name, "DONE", n, Math.round((Date.now() - t0) / 1000) + "s");
await br.close();
