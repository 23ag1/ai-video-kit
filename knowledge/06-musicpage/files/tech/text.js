// tech/text.js — lyric typography techniques. Implementation lives in remotion/src/text/*.tsx under the same `impl` key;
// this file only describes them (registry.js = the mapping layer: fn is null because rendering is done by Remotion components).
import { register } from '../engine/registry.js';
const T = (name, defaults, meta) => register('text', name, null, defaults, { impl: `text/${name}`, ...meta });
// viksum: the line grows word by word on black in one narrow bold face, then dissolves away
T('build', { size: 118, color: '#ff6a1f', wordMs: 120 }, { tags: ['calm', 'black', 'line'], energy: [0, 0.6], needsBlack: true });
// gashishaq: small lower-third caption, the sung word lights up (template-tiktok Page + createTikTokStyleCaptions)
T('karaoke', { size: 84, color: '#f2efe9', hi: '#ff6a1f' }, { tags: ['caption', 'line'], energy: [0, 1] });
// gashishaq: one word slammed over the whole frame, stretched; only on strong hits
T('punch', { color: '#f2efe9', slam: 4 }, { tags: ['punch', 'strong', 'brat'], energy: [0.55, 1], strong: true, word: true });
// every word of a short line stacked in rows that fill the frame
T('stack', { color: '#f2efe9', hi: '#ff6a1f' }, { tags: ['hard', 'line'], energy: [0.5, 1], maxWords: 4 });
// letters typed in one by one with a blinking block cursor
T('typewriter', { size: 84, color: '#f2efe9' }, { tags: ['calm', 'caption', 'line'], energy: [0, 0.65], maxWords: 5 });
