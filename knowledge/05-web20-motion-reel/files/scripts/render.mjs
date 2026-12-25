// usage: node render.mjs <moment> <t> <outfile> [w] [h] [extra query]
import { chromium } from '<tmp>';
const [m, t, file, w = 1920, h = 1080, extra = ''] = process.argv.slice(2);
const b = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist', '--use-angle=metal'] });
const p = await b.newPage({ viewport: { width: +w, height: +h } });
p.on("pageerror",(e)=>console.log("pageerror",e.message)); p.on("console", (x) => { if (x.type() === 'error') console.log('console:', x.text()); });
await p.goto(`http://localhost:8431/index.html?m=${m}&t=${t}&w=${w}&h=${h}&${extra}`);
await p.waitForFunction('window.READY||window.ERR', null, { timeout: 40000 });
const err = await p.evaluate('window.ERR'); if (err) { console.log('ERR', err); process.exit(1); }
const url = await p.evaluate("document.getElementById('out').toDataURL('image/png')");
const fs = await import('fs'); fs.writeFileSync(file, Buffer.from(url.split(',')[1], 'base64'));
await b.close(); console.log('ok', file);
