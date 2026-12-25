import {chromium} from '<tmp>';
import fs from 'node:fs';
const [reel,dir,width,height,...times]=process.argv.slice(2);
fs.mkdirSync(dir,{recursive:true});
const browser=await chromium.launch({channel:'chrome',args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=metal']});
try {
 const page=await browser.newPage({viewport:{width:+width,height:+height}});const errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('response',r=>{if(r.status()>=400)console.log('HTTP',r.status(),r.url());});
 await page.goto(`${process.env.REEL_ORIGIN ?? 'http://127.0.0.1:8431'}/${reel}.html?w=${width}&h=${height}`);
 await page.waitForFunction(()=>window.READY||window.ERR,null,{timeout:120000});
 const err=await page.evaluate(()=>window.ERR);if(err)throw Error(err);
 for(const t of times){const f=Math.round(+t*60);for(let g=Math.max(0,f-40);g<=f;g++)await page.evaluate(t=>window.renderAt(t),g/60);await page.locator('#out').screenshot({path:`${dir}/${String(f).padStart(5,'0')}.png`}); const data=await page.evaluate(()=>document.getElementById('out').toDataURL('image/jpeg',0.93));fs.writeFileSync(`${dir}/${String(f).padStart(5,'0')}.jpg`,Buffer.from(data.split(',')[1],'base64'));console.log('OK',f);}
 if(errors.length)throw Error(errors.join('\n'));
} finally {await browser.close();}
