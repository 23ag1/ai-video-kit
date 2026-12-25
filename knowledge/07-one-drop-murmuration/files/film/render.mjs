// node render.mjs <page.html> <outdir> stills t1,t2,...   |   node render.mjs <page.html> <outdir> seq <fps> <from> <to>
import { chromium } from "<tmp>";
import fs from "node:fs"; import path from "node:path";
const [,, file, out, mode, a, b, c] = process.argv;
fs.mkdirSync(out, { recursive: true });
const br = await chromium.launch({ channel: "chrome", args: ["--enable-gpu", "--ignore-gpu-blocklist", "--allow-file-access-from-files"] });
const page = await (await br.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 })).newPage();
page.on("pageerror", (e) => console.log("pageerror", e.message));
page.on("console", (m) => { if (m.type() === "error") console.log("console", m.text()); });
await page.goto("file://" + path.resolve(file));
await page.evaluate(() => window.ready());
let list = [], name;
if (mode === "stills") { list = a.split(",").map(Number); name = (t) => `t${t.toFixed(2).padStart(6, "0")}`; }
else { const fps = +a, from = +b, to = +c; list = Array.from({ length: Math.round((to - from) * fps) }, (_, i) => from + i / fps); name = (t) => `m${String(Math.round(t * fps)).padStart(5, "0")}`; }
const t0 = Date.now();
for (const t of list) {
  await page.evaluate((tt) => window.renderAsync(tt), t);
  await page.screenshot({ path: `${out}/${name(t)}.${mode === "stills" ? "png" : "jpg"}`, ...(mode === "stills" ? {} : { type: "jpeg", quality: 92 }) });
}
console.log("done", list.length, "in", Math.round((Date.now() - t0) / 1000), "s");
await br.close();
