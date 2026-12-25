"""Usage: compose.py OUT_DIR N_SEEDS TOP WORD [WORD...]  -> OUT_DIR/WORD_k.svg/.png, OUT_DIR/sheet.png"""
import os
import sys
import zlib
import numpy as np
from PIL import Image
from scipy.spatial.distance import cdist
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
from engine import HAIR, Stroke, U, curvature, fair, layout, render, resample, STEP


def ellipse(c, a, b, tilt, egg, skew, grow, th0, sweep, n=None):
    """Clockwise, slightly uneven spiral on the page."""
    n = n or int(sweep * a / 5)
    t = np.linspace(0, sweep, max(n, 40))
    th = th0 + t
    k = 1 + grow * t / (2 * np.pi)
    x = a * k * np.cos(th) + skew * b * k * np.sin(th)
    y = b * k * np.sin(th) * (1 + egg * np.cos(th))
    ct, st = np.cos(tilt), np.sin(tilt)
    return np.asarray(c, float) + np.c_[ct * x - st * y, st * x + ct * y]


def attach(stroke, spec, lead, weight, at_start=False, ccw=False):
    """Grow an oval out of a stroke by integrating curvature, so the joint has no kink at all.
    Returns the new stroke and how far the oval sits from its nominal centre."""
    p0 = stroke.p[0] if at_start else stroke.p[-1]
    d = stroke.tangent(at_start)
    e = resample(ellipse(**spec))
    h = np.unwrap(np.arctan2(*np.diff(e, axis=0).T[::-1]))
    kappa = np.diff(h) / STEP
    h0 = np.arctan2(d[1], d[0])
    delta = (h[0] - h0 + np.pi) % (2 * np.pi) - np.pi
    if ccw:  # the same oval mirrored: it keeps the stroke's heading and turns the other way
        kappa, delta = -kappa, 0.0
    m = max(int(lead / STEP), 8)
    x = np.linspace(0, 1, m)
    amp = (delta - STEP * (kappa[0] * (3 * x ** 2 - 2 * x ** 3)).sum()) / (STEP * (np.sin(np.pi * x) ** 2).sum())
    ramp = kappa[0] * (3 * x ** 2 - 2 * x ** 3) + (0 if ccw else amp) * np.sin(np.pi * x) ** 2
    heading = h0 + np.r_[0, np.cumsum(np.r_[ramp, kappa]) * STEP]
    pts = p0 + np.r_[[[0, 0]], np.cumsum(np.c_[np.cos(heading), np.sin(heading)] * STEP, axis=0)]
    return stroke.extended(pts, weight, at_start), pts[m + 1] - e[0]


def heading_th0(d, turn, spec):
    """Ellipse parameter whose clockwise tangent is d turned `turn` rad clockwise."""
    ct, st = np.cos(turn), np.sin(turn)
    D = np.array([ct * d[0] - st * d[1], st * d[0] + ct * d[1]])
    cl, sl = np.cos(spec["tilt"]), np.sin(spec["tilt"])
    lx, ly = cl * D[0] + sl * D[1], -sl * D[0] + cl * D[1]
    return np.arctan2(-lx / spec["a"], ly / spec["b"])


# Composition schemes, each taken from a reference: (name, aimed width/height of the whole figure)
ARCHES = (("classic", 2.5), ("slant", 2.0), ("wrap", 1.9), ("top", 2.1), ("rise", 2.3))
NO_CUT = "GJY"  # their descender is the letter, so the big stroke cannot be replaced


def propose(rng, word, base, ncap, authored=False, arch="classic"):
    """One random arrangement within a composition scheme."""
    low = np.vstack([s.p for s in base[ncap:]])
    x0, x1 = low[:, 0].min(), low[:, 0].max()
    span = x1 - x0
    u = rng.uniform

    def oval(stroke, at_start, turn, a, lo, hi, grow, sweep, lead, tilt=(-.3, -.1)):
        spec = dict(c=np.zeros(2), a=a, b=a / u(lo, hi), tilt=u(*tilt), egg=u(-.22, .22), skew=u(-.25, .25),
                    grow=u(*grow), sweep=u(*sweep))
        spec["th0"] = heading_th0(stroke.tangent(at_start), u(*turn), spec)
        return dict(spec=spec, lead=u(*lead))

    plan = {"arch": arch}
    if len(word) > 2:
        last = base[-1]
        hanging = last.tangent()[1] > .3  # a descender: the tail leaves it heading down
        turn = (.4, .65) if hanging else (.55, .9)
        lead = (420, 820) if hanging else (140, 300)
        if arch == "wrap":  # Devotion, Godspeed: one big line goes round the whole word
            plan["tail"] = oval(last, False, turn, max(span * u(.6, .85), u(420, 640)), 2.0, 3.0, (.04, .2), (6.2, 7.6), lead)
        elif arch in ("rise", "slant") and not hanging:  # Aeternum, Nostalgia: the tail lifts and curls over the word's end
            plan["tail"] = oval(last, False, turn, u(130, 300), 1.9, 3.2, (-.1, .05), (2.6, 3.9), (260, 620), (-.62, -.3))
            plan["tail"]["ccw"] = True
        else:
            plan["tail"] = oval(last, False, turn, max(span * u(.38, .8), u(330, 620)), 3.4, 5.4, (-.16, .08), (4.6, 7.4), lead)
    if authored:
        owner = flourish_owner(base, ncap)
        cut = next((j for j, q in enumerate(base[owner].p) if q[1] > -10), None) if word[0] not in NO_CUT else None
        if cut:
            stub = base[owner].copy()
            stub.p = stub.p[:cut]
            if arch == "slant":  # Nostalgia: a long oval lying along the writing slant
                big = oval(stub, False, (.3, .6), u(300, 520), 2.4, 3.6, (-.14, .06), (4.4, 6.3), (340, 680), (-.62, -.34))
            else:
                big = oval(stub, False, (.3, .6), max(span * u(.36, .62), u(300, 460)), 2.4, 3.8, (-.14, .06), (4.4, 6.3), (340, 680), (-.34, -.1))
            plan["cap_low"] = dict(owner=owner, cut=cut, **big)
        else:  # the capital's descender is the letter: its line just carries on and fades
            plan["cap_in"] = dict(owner=owner, **oval(base[owner], False, (.1, .5), u(170, 340), 2.4, 4.0, (-.15, .02), (3.0, 5.6), (160, 320)))
        if arch == "top":  # Godspeed, Loyalty: a flat oval from the top of the capital, over the word
            plan["cap_top"] = oval(base[0], True, (-.1, .5), max(span * u(.34, .58), 240), 3.6, 5.6, (.02, .16), (3.6, 5.6), (120, 300))
    elif ncap == 0 and arch == "top":
        plan["arch"] = "classic"
    return plan, x0, x1


def flourish_owner(base, ncap):
    """The capital's stroke that reaches furthest left and ends free."""
    ends = [i for i in range(ncap) if base[i].taper[1]] or list(range(ncap))
    return min(ends, key=lambda i: base[i].p[:, 0].min())


def faired(s):
    c = s.copy()
    c.p = fair(s.p, 2e5, 40.0)
    return c


def build(base, ncap, plan, authored=False):
    """All strokes, plus each flourish's own points with a little of the stroke it leaves."""
    out = [s.copy() for s in base]
    ovals = {}
    grown = None
    if "cap_low" in plan:
        c = plan["cap_low"]
        grown = c["owner"]
        s = out[grown]
        s.hair = HAIR
        s.p, s.k = s.p[:c["cut"]], s.k[:c["cut"]]
        n = len(s.p)
        out[grown], _ = attach(s, c["spec"], c["lead"], .85)
        ovals["cap_low"] = out[grown].p[max(n - 12, 0):]
    if "cap_top" in plan:
        n = len(out[0].p)
        out[0], _ = attach(out[0], plan["cap_top"]["spec"], plan["cap_top"]["lead"], .55, at_start=True)
        ovals["cap_top"] = out[0].p[:len(out[0].p) - n + 12]
    if "cap_in" in plan:
        c = plan["cap_in"]
        grown = c["owner"]
        out[grown].hair = HAIR
        n = len(out[grown].p)
        out[grown], _ = attach(out[grown], c["spec"], c["lead"], .4)
        ovals["cap_in"] = out[grown].p[max(n - 12, 0):]
    if "tail" in plan:
        t = plan["tail"]
        n = len(out[-1].p)
        out[-1], _ = attach(out[-1], t["spec"], t["lead"], .7, ccw=t.get("ccw", False))
        ovals["tail"] = out[-1].p[max(n - 12, 0):]
    if authored:
        rest = [s.p for j, s in enumerate(out[:ncap]) if j != grown]
        if rest:
            ovals["cap_shape"] = np.vstack(rest)
    if "tail" in plan:
        n = len(ovals["tail"])
        out[-1] = faired(out[-1])
        ovals["tail"] = out[-1].p[-n:]
        if base[-1].tangent()[1] > .3:  # leaving a straight descender: the join itself must be even
            ovals["tail_join"] = out[-1].p[-(n + 130):]
    return out, ovals


def line_quality(p, step=6):
    """(curvature sign changes, tightest radius). A good flourish turns one way, without kinks."""
    q = p[::step]
    d = np.diff(q, axis=0)
    ang = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    kappa = np.diff(ang) / (STEP * step)
    big = kappa[np.abs(kappa) > .0012]
    flips = int((np.sign(big[1:]) != np.sign(big[:-1])).sum()) if len(big) > 1 else 0
    return flips, 1 / max(np.abs(kappa).max(), 1e-6)


def unnatural(p):
    """True when a line bends the way a hand does not.
    Elbow: a local burst of curvature that turns little. A real oval end turns far more than that.
    Wave: the line turns one way, then the other, then back."""
    if len(p) < 60:
        return False
    k = curvature(p, 15)
    a = np.abs(k)
    turn = np.cumsum(k) * STEP
    w = 150  # samples either side, 300 units
    for i in np.where((a[1:-1] > a[:-2]) & (a[1:-1] >= a[2:]) & (a[1:-1] > 1 / 700))[0] + 1:
        half = a[i] / 2
        l, r = i, i
        while l > 0 and a[l] > half and np.sign(k[l]) == np.sign(k[i]):
            l -= 1
        while r < len(a) - 1 and a[r] > half and np.sign(k[r]) == np.sign(k[i]):
            r += 1
        flank = min(a[max(i - w, 0):i + 1].min(), a[i:i + w + 1].min())
        if abs(turn[r] - turn[l]) < np.radians(95) and a[i] > 2.5 * max(flank, 1e-4):
            return True
    lobes = []  # total turn of each same-signed run
    sign = np.sign(k)
    start = 0
    for i in np.where(np.diff(sign) != 0)[0]:
        lobes.append(turn[i] - turn[start])
        start = i
    lobes.append(turn[-1] - turn[start])
    big = [x for x in lobes if abs(x) > np.radians(6)]
    return sum(np.sign(x) != np.sign(y) for x, y in zip(big, big[1:])) > 1


def crossings(a, b):
    """Angles (deg) at which two polylines cross."""
    p, r = a[:-1], np.diff(a, axis=0)
    q, s = b[:-1], np.diff(b, axis=0)
    den = r[:, 0, None] * s[:, 1] - r[:, 1, None] * s[:, 0]
    dx = q[:, 0] - p[:, 0, None]
    dy = q[:, 1] - p[:, 1, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (dx * s[:, 1] - dy * s[:, 0]) / den
        v = (dx * r[:, 1, None] - dy * r[:, 0, None]) / den
    i, j = np.where((t >= 0) & (t < 1) & (v >= 0) & (v < 1))
    ang = np.abs(np.arctan2(den[i, j], (r[i] * s[j]).sum(1)))
    thick = (r[i] @ U > .75 * np.linalg.norm(r[i], axis=1)) & (s[j] @ U > .75 * np.linalg.norm(s[j], axis=1))
    return np.degrees(np.minimum(ang, np.pi - ang)), int(thick.sum())


def score(base, ovals, x0, x1, arch="classic"):
    """Higher is better; each term is one thing a good flourished composition does."""
    span = x1 - x0
    s = 0.0
    for name, p in ovals.items():
        if name == "cap_shape":
            continue
        if name == "tail_join":
            if unnatural(p):
                return -100.0, 0
            continue
        flips, radius = line_quality(p)
        if flips > 1 or radius < (18 if name in ("tail", "cap_in") else 9):
            return -100.0, 0
        if unnatural(p):
            return -100.0, 0
        s -= 1.2 * flips
        if name in ("tail", "cap_in", "cap_low"):  # a line must not run back along itself as a double
            q = p[::8]
            t = np.gradient(q, axis=0)
            t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
            near = (cdist(q, q) < (30 if arch == "wrap" else 52)) & (np.abs(t @ t.T) > .9)
            if np.triu(near, 12).any():
                return -100.0, 0
    tails = {k: v[::4] for k, v in ovals.items() if k != "tail_join"}
    names = list(tails)
    links, linked = 0, set()
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            ang, thick = crossings(tails[n1], tails[n2])
            if len(ang):
                links += 1
                linked |= {n1, n2}
            # penmen's rules: lines cross openly, near a right angle, and two shades never cross
            s += .35 * (ang >= 35).sum() - 1.6 * (ang < 20).sum() - 6 * thick
            d = cdist(tails[n1], tails[n2])
            t1 = np.gradient(tails[n1], axis=0)
            t2 = np.gradient(tails[n2], axis=0)
            t1 /= np.linalg.norm(t1, axis=1, keepdims=True) + 1e-9
            t2 /= np.linalg.norm(t2, axis=1, keepdims=True) + 1e-9
            s -= .05 * ((d < 20) & (np.abs(t1 @ t2.T) > .97)).sum()  # two lines running together
    if links < (1 if "cap_shape" in ovals else 2) and len(names) > 1:
        s -= 12
    s += 3 * min(links, 4)
    s -= 8 * sum(n in tails and n not in linked for n in ("tail", "cap_low", "cap_top"))
    if "tail" in ovals and arch in ("classic", "top", "wrap"):  # the tail should carry under the word, not hang off its end
        t = ovals["tail"]
        s += 4 * min(1, max(0, min(x1, t[:, 0].max()) - max(x0, t[:, 0].min())) / (span * .7))
    allp = np.vstack([b.p for b in base] + list(ovals.values()))[::3]
    lo, hi = allp.min(0), allp.max(0)
    W, H = hi - lo
    s -= 5 * abs(np.log((W / H) / dict(ARCHES)[arch]))
    s -= 9 * max(0, W / span - 2.0) + 7 * max(0, 1.45 - W / span)
    s -= 9 * abs(((x0 + x1) / 2 - lo[0]) / W - .58) + 9 * abs((-50 - lo[1]) / H - .5)
    gx = ((allp[:, 0] - lo[0]) / W * 11.99).astype(int)
    gy = ((allp[:, 1] - lo[1]) / H * 4.99).astype(int)
    s += 9 * len(set(zip(gx, gy))) / 60
    flour = np.vstack(list(ovals.values()) or [np.zeros((1, 2))])[::3]
    inband = (flour[:, 0] > x0) & (flour[:, 0] < x1) & (flour[:, 1] > -105) & (flour[:, 1] < 5)
    s -= 5 * max(0, inband.sum() * 6 / span - .9)  # hairlines may cross the word, not bury it
    sizes = [np.ptp(v[:, 0]) for v in ovals.values()] or [1]
    s += 1.5 * min(1, max(sizes) / max(min(sizes), 1) - 1)
    return s, links


def main():
    out, n, top = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    os.makedirs(out, exist_ok=True)
    rows = []
    for word in sys.argv[4:]:
        base, dots, ncap, authored = layout(word)
        best = {}
        for seed in range(n):
            arch = ARCHES[seed % len(ARCHES)][0]
            plan, x0, x1 = propose(np.random.default_rng(seed), word, base, ncap, authored, arch)
            _, ov = build(base, ncap, plan, authored)
            sc, _ = score(base, ov, x0, x1, plan["arch"])
            if sc > -50 and (arch not in best or sc > best[arch][0]):
                best[arch] = (float(sc), seed)
        names = sorted(best, key=lambda a: -best[a][0])
        if not names:
            raise SystemExit(f"No composition passed for {word!r}; try more seeds")
        strong = [a for a in names if best[a][0] >= best[names[0]][0] - 14]  # a weak scheme never comes first
        turn = zlib.crc32(word.encode()) % len(strong)  # among the strong ones, the first differs from word to word
        order = strong[turn:] + strong[:turn] + names[len(strong):]
        print(word, " ".join(f"{a}:{best[a][0]:.1f}" for a in order))
        ims = []
        for k, arch in enumerate(order[:top]):
            plan, *_ = propose(np.random.default_rng(best[arch][1]), word, base, ncap, authored, arch)
            st, _ = build(base, ncap, plan, authored)
            ims.append(render(st, dots, f"{out}/{word}_{k}"))
        rows += ims
    cols, cw, ch, pad = 3, 510, 235, 10
    sheet = Image.new("L", (cw * cols, (ch + pad) * ((len(rows) + cols - 1) // cols)), 255)
    for i, im in enumerate(rows):
        r = min((cw - pad) / im.width, ch / im.height)
        sheet.paste(im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS), ((i % cols) * cw, (i // cols) * (ch + pad)))
    sheet.save(out + "/sheet.png")
    print(sheet.size)


main()
