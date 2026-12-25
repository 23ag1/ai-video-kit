// usage: node frames4c5.mjs <outdir> <t0> <t1> [fps] [w] [h] [step] [q]
import { chromium } from '<tmp>';
import fs from 'fs';
const [dir, t0, t1, fps = 60, w = 1920, h = 1080, stepArg = 1, q = 0.93] = process.argv.slice(2);
fs.mkdirSync(dir, { recursive: true });
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal'] });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on('pageerror', (e) => console.log('pageerror', e.message)); p.on('console', (x) => { if (x.type() === 'error' && !x.text().includes('404')) console.log('console:', x.text()); });
await p.goto(`http://localhost:8431/reel4c5.html?w=${w}&h=${h}`);
await p.waitForFunction('window.READY||window.ERR', null, { timeout: 180000 });
const err = await p.evaluate('window.ERR'); if (err) { console.log('ERR', err); process.exit(1); }
const f0 = Math.round(+t0 * +fps), f1 = Math.round(+t1 * +fps);
await p.evaluate(`window.seek(${f0 / fps})`); for (let f = f0 - (+process.env.PRE || 0); f < f0; f++) await p.evaluate(`(async()=>{ await window.renderAt(${f / fps}); })()`);   // pre-roll: feeds the afterimage buffer
const T = Date.now();
for (let f = f0; f < f1; f += +stepArg) {
  const url = await p.evaluate(`(async()=>{ await window.renderAt(${f / fps}); return document.getElementById('out').toDataURL('image/jpeg', ${q}); })()`);
  fs.writeFileSync(`${dir}/${String(f).padStart(5, '0')}.jpg`, Buffer.from(url.split(',')[1], 'base64'));
  if ((f - f0) % 60 === 0) console.log('frame', f, ((Date.now() - T) / 1000).toFixed(0) + 's');
}
await b.close(); console.log('done', dir);
