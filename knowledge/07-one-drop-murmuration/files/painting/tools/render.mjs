// node tools/render.mjs <out.png> '<js expression using API>'   — renders one frame headlessly (no window shown)
import { createRequire } from 'module';
import http from 'http'; import fs from 'fs'; import path from 'path';
const require = createRequire('<tmp>');
const { chromium } = require('playwright');
const root = path.resolve(new URL('..', import.meta.url).pathname);
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.frag': 'text/plain', '.glsl': 'text/plain', '.woff2': 'font/woff2', '.json': 'application/json' };
export async function start() {
  const srv = http.createServer((q, r) => {
    const f = path.join(root, decodeURIComponent(q.url.split('?')[0]).replace(/^\/$/, '/index.html'));
    if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'Content-Type': MIME[path.extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); fs.createReadStream(f).pipe(r);
  });
  await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
  const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal'] });
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  page.on('console', m => { if (m.type() !== 'log' || process.env.V) console.log('[page]', m.text()); });
  page.on('pageerror', e => console.log('[pageerror]', e.message));
  await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`);
  await page.waitForFunction(() => window.READY || window.ERR, null, { timeout: 60000 });
  const err = await page.evaluate(() => window.ERR); if (err) throw new Error(err);
  return { page, close: async () => { await browser.close(); srv.close(); } };
}
export async function shot(page, out, expr) {
  const t0 = Date.now();
  const info = await page.evaluate(async e => { const r = await (0, eval)(e); return r; }, expr);
  const url = info && info.url ? info.url : await page.evaluate(c => API.png(c), info && info.crop ? info.crop : null);
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, Buffer.from(url.split(',')[1], 'base64'));
  console.log(out, JSON.stringify({ ...(info ?? {}), url: undefined }), ((Date.now() - t0) / 1000).toFixed(1) + 's');
}
if (process.argv[1] === new URL(import.meta.url).pathname) {
  const { page, close } = await start();
  await shot(page, process.argv[2], process.argv[3]);
  await close();
}
