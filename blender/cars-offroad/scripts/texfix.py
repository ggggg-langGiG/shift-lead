"""Draws the panel gaps and window rubbers into the baked maps from their own formulas (a 5 mm gap is thinner than a texel, so the bake breaks it into dashes)."""
import numpy as np, offroad_shape as S
def raster(P, T, uv, Z):
    """(covered, position) of every texel of a part"""
    cov = np.zeros((Z, Z), bool); pos = np.zeros((Z, Z, 3), 'f')
    for t, q in zip(T.reshape(-1, 3), uv.reshape(-1, 3, 2) * Z - .5):
        lo = np.maximum(np.floor(q.min(0)).astype(int), 0); hi = np.minimum(np.ceil(q.max(0)).astype(int) + 1, Z); X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); a, b, c = q; d = (b[0]-a[0]) * (c[1]-a[1]) - (b[1]-a[1]) * (c[0]-a[0])
        if abs(d) < 1e-9: continue
        w1 = ((X-a[0]) * (c[1]-a[1]) - (Y-a[1]) * (c[0]-a[0])) / d; w2 = ((b[0]-a[0]) * (Y-a[1]) - (b[1]-a[1]) * (X-a[0])) / d; w0 = 1 - w1 - w2; k = np.minimum(np.minimum(w0, w1), w2) > -.02
        cov[Y[k], X[k]] = True; pos[Y[k], X[k]] = w0[k][:, None] * P[t[0]] + w1[k][:, None] * P[t[1]] + w2[k][:, None] * P[t[2]]
    return cov, pos
def spread(px, src, dst, n):
    src = src.copy(); dst = dst.copy()
    for _ in range(n):
        acc = np.zeros(src.shape); val = {k: 0. for k in px}
        for s in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = np.roll(src, s, (0, 1)); acc += m
            for k in px: val[k] = val[k] + np.roll(px[k], s, (0, 1)) * m[..., None]
        w = dst & (acc > 0)
        for k in px: px[k][w] = val[k][w] / acc[w][:, None]
        src |= w; dst &= ~w
def lines():
    s = open('offroad.py').read(); e = {'__name__': 'lines'}; exec(s[:s.index('ALLW = OR(')], e); return e
def fix(px, parts):
    Z = px['col'].shape[0]; every = np.zeros((Z, Z), bool); skin = every.copy(); pos = np.zeros((Z, Z, 3), 'f')
    for r in parts:
        c, p = raster(r['P'], r['T'], r['uv'], Z); every |= c
        if r['tag'] == 'skin': skin |= c; pos[c] = p[c]
    e = lines(); Q = pos[skin].astype(float); x, y, z = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]; sill = e['SILL'](Q); up = lambda k: np.where(sill > 0, np.abs(e[k](Q)), 9.); bf = e['BF'](Q); tg = e['TG'](Q)
    d = np.minimum.reduce([np.where(z > .5, np.abs(e['HOOD'](Q)), 9), up('DF'), up('DR'), np.where(z < -1.4, np.abs(tg), 9), np.where((z > 1.3) & (y < 1.04), np.abs(bf), 9), np.where(np.abs(z) < 1.45, np.abs(sill), 9), np.where((z > .7) & (y > 1.05), np.abs(e['COWL'](Q)), 9)])
    d[((np.abs(y - .735) < .036) | (np.abs(y - 1.075) < .036)) & ((np.abs(z - .785) < .06) | (np.abs(z + .100) < .06)) & (x > .7)] = 9
    w = np.minimum.reduce([e[k](Q) for k in ('W1', 'W2', 'W3', 'WS', 'RW')]); band = np.zeros((Z, Z), bool); band[skin] = (d < .014) | (w < .022)
    a = px['ao'][skin]; k = (x > .68) & (y > 1.69) & (y < 1.775); a[k] = np.maximum(a[k], .82); px['ao'][skin] = a
    spread(px, skin & ~band, band, 14); t = 1 / 170.
    ln = np.zeros((Z, Z, 1), 'f'); ln[skin, 0] = np.clip(1 - (d - .0015) / t, 0, 1) * .88; rb = np.zeros((Z, Z, 1), 'f'); rb[skin, 0] = np.clip((.0135 - w) / t + .5, 0, 1); al = np.maximum(ln, rb)
    px['col'] = px['col'] * (1 - al) + .085 * al; o = px['orm']; o[..., 1:2] = o[..., 1:2] * (1 - al) + .7 * al; o[..., 2:3] *= 1 - al
    spread(px, skin, ~every, 6); print('lines drawn', int(band.sum()), 'texels', round(float(skin.mean()), 2), 'skin share'); return skin
