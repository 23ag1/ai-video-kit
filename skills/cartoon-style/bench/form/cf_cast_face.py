"""Round 6: large-form face shading. The face normals are mixed with the normals of one smooth ellipsoid (as cf_designed2's head), so the toon ramp
cuts the face into a few big shapes (far side, under the nose, under the lower lip, under the chin) instead of blotches on forehead and cheeks.
smooth_face(ctx, K, N, k) -> new per-vertex normals; nose, lips and chin keep most of their own structure."""
import numpy as np

import cf_base as B

S, G = B.S, B.G
K_FACE = 0.70


def smooth_face(ctx, K, N, k=K_FACE):
    hv, hn, H, z0, wp = ctx["hv"], ctx["hn"], ctx["H"], ctx["z0"], ctx["wp"]
    X, Y, W = hv[:, 0] / H, hv[:, 1] / H, (hv[:, 2] - z0) / H
    zone = (W > 0.30) & (W < 0.75)
    yc = 0.5 * (Y[zone].min() + Y[zone].max())
    rx, ry, rz, wc = float(np.abs(X[zone]).max()) * 1.02, 0.5 * float(Y[zone].max() - Y[zone].min()), 0.56, 0.50
    ne = np.stack([X / rx ** 2, (Y - yc) / ry ** 2, (W - wc) / rz ** 2], 1)
    ne = ne / np.maximum(np.linalg.norm(ne, axis=1, keepdims=True), 1e-9)
    nw, wm = float(wp.zmap(K["warp"]["nose"])), float(wp.zmap(B.MOUTH_W0))
    ax = np.abs(X)
    w = S(0.05, -0.30, hn[:, 1]) * (1 - S(0.36, 0.48, ax)) * S(0.0, 0.10, W) * (1 - S(0.82, 0.96, W))
    w = w * (1 - 0.70 * np.exp(-0.5 * ((X / 0.10) ** 2 + ((W - nw) / 0.10) ** 2)))                 # nose keeps its own planes
    w = w * (1 - 0.55 * np.exp(-0.5 * ((X / 0.13) ** 2 + ((W - (wm - 0.03)) / 0.055) ** 2)))        # lips and the shade under the lower lip
    w = w * (1 - 0.45 * np.exp(-0.5 * ((X / 0.13) ** 2 + ((W - 0.03) / 0.06) ** 2)))                # chin
    zone = S(0.05, -0.30, hn[:, 1]) * (1 - S(0.36, 0.48, ax)) * S(0.0, 0.10, W) * (1 - S(0.82, 0.96, W))
    ec = wp.eye()
    ge = np.maximum(*[np.exp(-0.5 * (((X - sg * abs(ec[0])) / 0.12) ** 2 + ((W - ec[2]) / 0.09) ** 2)) for sg in (1, -1)])
    w = np.maximum(k * w, 0.92 * zone * ge)                                                         # eye sockets and brows: almost the smooth form (no dark rings under the eyes)
    w = w[:, None]
    out = (1 - w) * N + w * ne
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
