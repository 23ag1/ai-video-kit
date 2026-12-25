#!/usr/bin/env python3
"""Post-generation imperfection pass (runs AFTER generation, like an upscaler). No film emulation.
usage: postfx.py in.png out.png '{"flash":0.6,"trails":0.7,"noise":0.5,"wb":"green","wb_amt":0.4,"focus":[x,y,r],"ca":3,"jpeg":18,"tilt":4,"crop":0.9}'
Each key is optional; pick 1-3 per shot with a reason (see MOTION_BRIEF.md)."""
import sys, json, io, numpy as np, cv2
from PIL import Image
src, dst, R = sys.argv[1], sys.argv[2], json.loads(sys.argv[3] if len(sys.argv) > 3 else '{}')
im = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255.0
h, w = im.shape[:2]; rng = np.random.default_rng(R.get('seed', 1))
lum = im.mean(2, keepdims=True)
if 'trails' in R:   # slow-sync flash: bright sources smear along a direction, subject stays sharp on top
    a = R['trails']; ang = np.deg2rad(R.get('trail_angle', 12)); L = int(w * 0.06 * a) | 1
    k = np.zeros((L, L), np.float32); c = L // 2
    for t in range(L): x = int(c + (t - c) * np.cos(ang)); y = int(c + (t - c) * np.sin(ang)); k[min(max(y,0),L-1), min(max(x,0),L-1)] = 1
    k /= k.sum(); bright = np.clip((im - 0.55) * 2.2, 0, 1)
    smear = cv2.filter2D(bright, -1, k); im = np.clip(im + smear * 0.9 * a, 0, 1)
if 'flash' in R:    # on-camera flash: blown centre/foreground, fast falloff into black
    a = R['flash']; yy, xx = np.mgrid[0:h, 0:w]; cx, cy = R.get('flash_c', [0.5, 0.45])
    d = np.sqrt(((xx / w - cx) * 1.2) ** 2 + ((yy / h - cy)) ** 2)
    fall = np.clip(1.35 - d * 2.1, 0, 1)[..., None]
    im = np.clip(im * (0.35 + 1.6 * a * fall) + a * 0.25 * fall ** 3, 0, 1)
    im = im * (1 - a * 0.55 * (1 - fall))
if 'focus' in R:    # missed focus: sharp disc at [x,y,r] (relative), everything else soft
    fx, fy, fr = R['focus']; yy, xx = np.mgrid[0:h, 0:w]
    m = np.clip(1 - (np.sqrt((xx / w - fx) ** 2 + (yy / h - fy) ** 2) - fr) / 0.12, 0, 1)[..., None]
    blur = cv2.GaussianBlur(im, (0, 0), R.get('blur', 6)); im = im * m + blur * (1 - m)
if 'wb' in R:       # wrong white balance cast
    a = R.get('wb_amt', 0.35); cast = {'green': [0.86, 1.06, 0.9], 'magenta': [1.08, 0.86, 1.06], 'cold': [0.85, 0.97, 1.15]}[R['wb']]
    im = np.clip(im * (1 - a + a * np.array(cast, np.float32)), 0, 1)
if 'ca' in R:       # chromatic aberration, growing toward edges
    s = R['ca']; M = lambda k: cv2.warpAffine(im[..., k], np.float32([[1 + k * 0, 0, 0], [0, 1, 0]]), (w, h))
    sc = lambda f: cv2.resize(cv2.resize(im[..., f], None, fx=1 + s / w * (1 if f == 0 else -1), fy=1 + s / h * (1 if f == 0 else -1)), (w, h))
    r = cv2.resize(im[..., 0], (int(w * (1 + s / 500)), int(h * (1 + s / 500)))); oy, ox = (r.shape[0] - h) // 2, (r.shape[1] - w) // 2
    b = cv2.resize(im[..., 2], (int(w * (1 - s / 500)), int(h * (1 - s / 500)))); B = cv2.copyMakeBorder(b, (h - b.shape[0]) // 2, h - b.shape[0] - (h - b.shape[0]) // 2, (w - b.shape[1]) // 2, w - b.shape[1] - (w - b.shape[1]) // 2, cv2.BORDER_REPLICATE)
    im = np.dstack([r[oy:oy + h, ox:ox + w], im[..., 1], B])
if 'noise' in R:    # cheap-sensor colour noise, strongest in shadows
    a = R['noise']; sh = np.clip(1 - im.mean(2, keepdims=True) * 1.6, 0.15, 1)
    n = rng.normal(0, 1, (h // 2, w // 2, 3)).astype(np.float32); n = cv2.resize(n, (w, h), interpolation=cv2.INTER_NEAREST)
    im = np.clip(im + n * 0.09 * a * sh, 0, 1)
if 'tilt' in R or 'crop' in R:   # crooked framing: rotate + zoom-crop so edges stay full
    ang = R.get('tilt', 0); z = 1 / R.get('crop', 1.0) + abs(ang) * 0.012; cx, cy = R.get('crop_c', [0.5, 0.5])
    M = cv2.getRotationMatrix2D((w * cx, h * cy), ang, z); im = cv2.warpAffine(im, M, (w, h), borderMode=cv2.BORDER_REFLECT)
out = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8))
if 'jpeg' in R:     # recompression: blocks + banding
    for q in ([R['jpeg']] * R.get('passes', 2)):
        b = io.BytesIO(); small = out.resize((int(w * 0.6), int(h * 0.6))); small.save(b, 'JPEG', quality=int(q)); out = Image.open(b).convert('RGB').resize((w, h), Image.NEAREST)
out.save(dst)
