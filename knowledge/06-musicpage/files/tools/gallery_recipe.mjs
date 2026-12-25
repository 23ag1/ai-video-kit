// node tools/gallery_recipe.mjs <kind>/<name>  -> recipes/gallery_<kind>_<name>.json (2 s on plates). Render:
//   cd remotion && npx remotion render src/index.ts Demo ../render/gallery_<kind>_<name>.mp4 --gl=angle --props=../recipes/gallery_<kind>_<name>.json
import fs from 'fs'; import './../engine/director.mjs'; import { get } from '../engine/registry.js';
const R = new URL('..', import.meta.url).pathname, [kind, name] = (process.argv[2] ?? 'transition/whipPan').split('/'), e = get(kind, name);
const words = JSON.parse(fs.readFileSync(R + 'recipes/demo_words.json', 'utf8')).filter(w => w.t0 >= 21.4 && w.t0 < 23).map(w => ({ ...w, t0: w.t0 - 21.4 + 0.1, t1: w.t1 - 21.4 + 0.1 }));
const base = JSON.parse(fs.readFileSync(R + 'recipes/demo.json', 'utf8')), A = 'C1_drift', B = 'F5_yell';
const motion = { name: kind === 'shot' ? name : 'pushIn', ...(kind === 'shot' ? e.defaults : {}) };
const two = kind === 'transition', cut = 1;
const r = { ...base, t0: 0, t1: 2, words, text: [], vhs: [], bursts: [], trans: [], audio: 'excerpt.wav',
  shots: two ? [{ t0: 0, t1: cut, plate: A, motion }, { t0: cut, t1: 2, plate: B, motion }] : [{ t0: 0, t1: 2, plate: A, motion }] };
if (two) r.trans = [{ at: cut, name, impl: e.meta.impl, ...e.defaults }];
if (kind === 'text') r.text = [{ kind: name, t0: 0.1, t1: 1.9, w: name === 'punch' ? [words.findIndex(w => w.hit)] : words.map((_, i) => i), ...e.defaults }];
if (kind === 'pass') { if (name === 'vhs') r.vhs = [{ t0: 0, t1: 2 }]; else r.bursts = [{ t: 0.6, name, dur: e.meta.fx ? 0.8 : 0.5, fx: e.meta.fx, ...e.defaults }]; }
const out = `${R}recipes/gallery_${kind}_${name}.json`; fs.writeFileSync(out, JSON.stringify(r)); console.log(out);
