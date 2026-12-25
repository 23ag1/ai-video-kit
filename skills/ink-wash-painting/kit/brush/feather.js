// Feather (растушёвка, Photoshop's Feather): marks drawn into a side canvas, then laid on the ink layer through a
// small blur, so their edges fade into the ground instead of stopping at a vector edge. Ink on sized silk or damp
// paper always creeps a little past the brush; hard polygon edges on wide marks (an axe chop's flat head, a
// bristle ribbon) read as cut paper. Keep the radius small (≈ .5-1.2 design units): it softens, it does not blur.
//
//   feathered(c.l, .9, o => { o.clip(path); chop(o, ...); });            // ink
//   feathered(c.w, 2, o => { ... }, 'multiply');                          // a wet wash mark
//
// The reveal still sees every mark: if the ink context records stroke times (recordInkTimes), the side canvas
// records into the same map.
import { timeFills } from './inktime.js';

// op: how the feathered marks combine with what is already there ('multiply' for a wash layer, 'lighten' for wetness)
export function feathered(g, radius, draw, op = 'source-over') {
  const off = document.createElement('canvas');
  off.width = g.canvas.width; off.height = g.canvas.height;
  const o = off.getContext('2d'), m = g.getTransform();
  o.setTransform(m);
  if (g.__inkTime) { timeFills(o, g.__inkTime); o.__inkTime = g.__inkTime; }   // field strokes record their own times
  draw(o);
  g.save();
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.filter = `blur(${radius * Math.hypot(m.a, m.b)}px)`;
  g.globalCompositeOperation = op;
  g.drawImage(off, 0, 0);
  g.restore();
}
