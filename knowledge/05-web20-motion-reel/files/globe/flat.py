# Hook 2 v12 opening: the puzzle laid FLAT. Equirectangular unwrap of the photo-globe's front hemisphere (S px/rad), colour from the 2x owner photo
# (base.png where the cleaned/inpainted base differs), piece labels from labels.png → flat.png, flatlab.png, flat.json (per-piece bbox).
import numpy as np, json, cv2
from PIL import Image
D = '~/films/showcase/assets/wikiglobe'
m = json.load(open(f'{D}/v8/pieces.json')); CX, CY, R = m['CX'], m['CY'], m['R']
S = 800.0; N = int(np.ceil(S * np.pi)) // 2 * 2
ref = np.asarray(Image.open(f'{D}/owner_ref_globe.png').convert('RGBA')).astype(np.float32)
base = np.asarray(Image.open(f'{D}/v8/base.png').convert('RGBA')).astype(np.float32)
lab = np.asarray(Image.open(f'{D}/v8/labels.png').convert('RGBA'))[..., 0]
base2 = cv2.resize(base, (ref.shape[1], ref.shape[0]), interpolation=cv2.INTER_LANCZOS4)
diff = cv2.GaussianBlur(np.abs(ref[..., :3] - base2[..., :3]).mean(2), (0, 0), 3)
use_base = (diff > 18).astype(np.float32)[..., None]
src = ref * (1 - use_base) + base2 * use_base; src[..., 3] = base2[..., 3]
j, i = np.mgrid[0:N, 0:N].astype(np.float32)
lon = (i + .5 - N / 2) / S; lat = -(j + .5 - N / 2) / S
x = np.cos(lat) * np.sin(lon); y = np.sin(lat); ok = (np.abs(lon) < np.pi / 2) & (np.abs(lat) < np.pi / 2)
px = CX + x * R; py = CY - y * R
col = cv2.remap(src, (2 * px + .5 - .5).astype(np.float32), (2 * py + .5 - .5).astype(np.float32), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
col = np.clip(col, 0, 255); col[~ok] = 0
L = cv2.remap(lab, px.astype(np.float32), py.astype(np.float32), cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0); L[~ok] = 0; L[col[..., 3] < 8] = 0
Image.fromarray(col.astype(np.uint8), 'RGBA').save(f'{D}/v8/flat.png')
Image.fromarray(np.dstack([L, L * 0, L * 0, np.full_like(L, 255)]).astype(np.uint8), 'RGBA').save(f'{D}/v8/flatlab.png')
box = {}
for p in m['pieces']:
    ys, xs = np.nonzero(L == p['id'])
    if len(xs): box[p['id']] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
json.dump(dict(S=S, N=N, box=box), open(f'{D}/v8/flat.json', 'w'))
print(N, len(box))
