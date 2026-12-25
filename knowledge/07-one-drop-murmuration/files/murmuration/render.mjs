// node render.mjs stills 1.5 9 12 ...      → stills/t-<t>.png
// node render.mjs film out.mp4 [K] [from] [to] → frames piped straight into ffmpeg
// node render.mjs cues cues.json
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { createRequire } from 'node:module';
const require = createRequire('/usr/lib/node_modules/');
const { chromium } = require('playwright');

const ROOT = path.dirname(new URL(import.meta.url).pathname);
const TYPES = { '.html': 'text/html', '.woff2': 'font/woff2', '.ttf': 'font/ttf' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(req.url.split('?')[0]));
  if (!p.startsWith(ROOT) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;

const browser = await chromium.launch({ args: ['--disable-gpu-vsync', '--force-color-profile=srgb', '--font-render-hinting=none'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
page.on('console', m => { if (m.type() === 'error') console.error('[page]', m.text()); });
page.on('pageerror', e => console.error('[page error]', e.message));
await page.goto(`http://127.0.0.1:${port}/film.html?render=1`);
await page.waitForFunction(() => window.READY === true, null, { timeout: 30000 });
const info = await page.evaluate(() => ({ N: FILM.N, cells: FILM.cells }));
console.log('birds', info.N, 'cells', info.cells);
const canvas = await page.$('#c');

const [mode, ...rest] = process.argv.slice(2);
async function shot(t, K) {
  await page.evaluate(([t, K]) => FILM.renderFrame(t, K), [t, K]);
  return canvas.screenshot({ type: 'png' });
}

if (mode === 'stills') {
  fs.mkdirSync(path.join(ROOT, 'stills'), { recursive: true });
  for (const a of rest) {
    const t = +a;
    fs.writeFileSync(path.join(ROOT, 'stills', `t-${a}.png`), await shot(t, 1));
    console.log('still', t);
  }
} else if (mode === 'film') {
  const out = rest[0], K = +(rest[1] || 1);
  const from = +(rest[2] || 0), to = +(rest[3] || 34);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '60', '-c:v', 'png', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-tune', 'animation', '-threads', '2', '-x264-params', 'rc-lookahead=20', '-pix_fmt', 'yuv420p',
    '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-movflags', '+faststart', out],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  const f0 = Math.round(from * 60), f1 = Math.round(to * 60);
  const t0 = Date.now();
  for (let f = f0; f < f1; f++) {
    const buf = await shot(f / 60, K);
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % 120 === 0) console.log(`frame ${f}/${f1}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  console.log('done', out, ((Date.now() - t0) / 1000).toFixed(0) + 's');
} else if (mode === 'cues') {
  const c = await page.evaluate(() => FILM.cues());
  fs.writeFileSync(rest[0], JSON.stringify(c));
  console.log('cues', c.flaps.length, 'flaps', c.lands.length, 'lands');
}
await browser.close();
server.close();
