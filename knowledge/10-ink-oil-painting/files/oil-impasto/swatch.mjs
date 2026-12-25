// A 600 px swatch to compare with a 1:1 crop of real paint (about 43 px per cm)
import { Oil, hex, shift, rng, mixLab, noise } from './oil.mjs';
const o = new Oil(600, 600, hex('#b59f7d'), 3), r = rng(11), arc = (x, y, a, l, b = 0) => { const P = []; for (let i = 0; i <= 14; i++) { const t = i / 14 - .5, q = a + b * t; P.push([x + Math.cos(a) * l * t - Math.sin(a) * b * l * t * t * .5, y + Math.sin(a) * l * t + Math.cos(a) * b * l * t * t * .5]); } return P; }, N = () => r() + r() - 1;
const sc = (c, k = 1) => shift(hex(c), N() * .05 * k, N() * .2 * k, 1);
for (let i = 0; i < 130; i++) o.stroke(arc(r() * 600, r() * 600, -.35 + N() * .5, 70 + r() * 90, N()), { w: 22 + r() * 18, c: sc('#8fa9cf'), c2: sc('#b9c6da'), load: .35 + r() * .35, thick: .5 + r() * .5, pick: .5 }); o.dry(.5);
for (let i = 0; i < 46; i++) { const t = i / 46; o.stroke(arc(330 + r() * 270, 30 + r() * 260, -.5 + t + N() * .3, 110 + r() * 90, .5 + N() * .5), { w: 16 + r() * 12, c: sc('#5f8ac4'), c2: sc('#a9c1df'), load: .7 + r() * .4, thick: 1.3 + r(), pick: .6 }); }
for (let i = 0; i < 120; i++) { const x = 20 + r() * 300, y = 150 + r() * 400; o.stroke(arc(x, y, .25 + Math.sin(y * .03) * .6 + N() * .7, 34 + r() * 60, N() * 2.4), { w: 11 + r() * 17, c: sc('#e6dfcd', .6), c2: sc('#d3cfc4'), load: .9 + r() * .4, thick: 1.8 + r() * 2.2, pick: .45, lip: r() < .7 ? 1 : .2 }); }
for (let i = 0; i < 60; i++) { const x = 380 + r() * 210, y = 330 + r() * 260; o.stroke(arc(x, y, -1.3 + N() * .4, 40 + r() * 50, N()), { w: 7 + r() * 9, c: sc(r() < .6 ? '#1d4a34' : '#17233c'), c2: sc('#3f7a3c'), load: .9, thick: 1.6 + r() * 1.6, pick: .35 }); }
o.render(process.argv[2]);
