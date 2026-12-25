// node tools/make_recipe.mjs [seed] -> recipes/demo.json (also copied to remotion/public for the studio)
import fs from 'fs'; import { direct } from '../engine/director.mjs';
const J = p => JSON.parse(fs.readFileSync(p, 'utf8')), R = new URL('..', import.meta.url).pathname;
const sync = J('~/films/madk1d/music/sync.json'), words = J(R + 'recipes/demo_words.json');
const plates = [
  { id: 'C1_drift', tags: ['calm', 'wide'], depth: 1 }, { id: 'C3_inside', tags: ['hard', 'face'], depth: 1 }, { id: 'C4_redsmoke', tags: ['calm', 'dark', 'red'], depth: 1 },
  { id: 'F5_yell', tags: ['hard', 'face'], depth: 1 }, { id: 'F8_fist_cam', tags: ['hard', 'action'], depth: 1 }, { id: 'W6_lighter', tags: ['calm', 'dark', 'face'], depth: 1 },
  { id: 'W13_sparks_face', tags: ['hard', 'fire', 'face'], depth: 1 }, { id: 'W7_flare_smoke', tags: ['calm', 'red', 'fire'], depth: 1 }, { id: 'Z1_corridor_run', tags: ['hard', 'action'], depth: 1 }, { id: 'Z3_rooftop_edge', tags: ['calm', 'wide', 'dark'], depth: 1 }];
const lineStarts = sync.lines.map(l => l.t);
const rec = direct({ sync, words, t0: 13.93, t1: 27.8, plates, seed: +(process.argv[2] ?? 7), lineStarts });
fs.writeFileSync(R + 'recipes/demo.json', JSON.stringify(rec, null, 1));
fs.copyFileSync(R + 'recipes/demo.json', R + 'remotion/src/demo.json');
console.log(rec.log.join('\n')); console.log('shots', rec.shots.length, 'energy', rec.energy.join(' '));
