# The four small tiling pictures (chain, its normal map, fence mesh, worn floor paint + hatch) into src/.   python3 make_textures.py   (needs numpy + Pillow)
import numpy as np, os
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'); os.makedirs(D, exist_ok=True)
enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)          # linear light -> picture value
def soft(a, k):                                                  # a small wrapping blur
    for _ in range(k): a = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + 2 * a) / 4; a = (np.roll(a, 1, 1) + np.roll(a, -1, 1) + 2 * a) / 4
    return a
def save(a, f): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(os.path.join(D, f), optimize=True)
# --- flat-top chain: 8 plates of 37.5 mm in .3 m along (u), the .32 m belt width across (v)
W, H, SS = 256, 256, 4; u, v = np.meshgrid((np.arange(W * SS) + .5) / (W * SS) * 8, (np.arange(H * SS) + .5) / (H * SS))
f = u % 1; h = np.zeros_like(f); hinge = np.zeros_like(f)
def knuckle(vv):                                                # each plate has fingers reaching into the next one
    return ((np.abs(v - .5) < .25) & (np.floor((v - .25) / .1) % 2 == 0))
edge = np.where(knuckle(v), .14, 0.0)                           # where this plate's gap sits
d = np.minimum((f - edge) % 1, (edge - f) % 1) * 37.5           # mm from the gap
h = np.clip(d / 1.3, 0, 1) ** .6
pin = (np.abs(v - .5) < .31) & (np.abs(((f + .43) % 1) - .5) < .07)
side = np.clip(np.minimum(v, 1 - v) * 320 / 3.0, 0, 1) ** .7; h = h * side
vg = np.abs((np.abs(v - .5) < .25) * ((v - .25) / .1 % 1 - .5)); fg = (vg > .47) & (f < .14); h = np.where(fg, h * .35, h)
small = lambda a: np.asarray(Image.fromarray(a.astype('float32')).resize((W, H), Image.BOX))
h2 = small(h); rng = np.random.default_rng(4)
br = np.asarray(Image.fromarray(rng.random((H, W)).astype('float32')).resize((W, H))); br = np.stack([np.convolve(np.r_[r, r], np.ones(30) / 30, 'same')[W // 2:W // 2 + W] for r in br])
c = (.10 + .66 * h2 * (1 - .30 * small((f - .14) % 1))) * (1 + (br - .5) * .5)
save(np.stack([enc(c), enc(c * 1.02), enc(c * 1.035)], -1), 'chain.png')
hh = soft(h2, 1)
gx = np.roll(hh, -1, 1) - np.roll(hh, 1, 1); gy = np.roll(hh, -1, 0) - np.roll(hh, 1, 0); n = np.stack([-gx * .9, gy * .9, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
save(n * .5 + .5, 'chain_n.png')
# --- welded mesh: 4 x 4 cells of 50 mm in .2 m
n = 128; k = np.arange(n) % 32; w = ((k < 2)).astype(float); a = np.maximum(w[None, :], w[:, None]) * .62
g = np.array([0x9a, 0xa3, 0xab]) / 255; save(np.dstack([np.broadcast_to(enc(g), (n, n, 3)), a]), 'mesh.png')
# --- worn paint: near white, a few chips and thin scuffs; 1.1 m a repeat
n = 256; q = np.zeros((n, n))
for s, am in ((9, .2), (23, .45), (48, .4)):
    t = np.asarray(Image.fromarray(np.tile(rng.random((s, s)), (3, 3)).astype('float32')).resize((3 * n, 3 * n), Image.BICUBIC))[n:2 * n, n:2 * n]; q += am * t
fine = soft(rng.random((n, n)), 3); q2 = q + (fine - .5) * .9
al = 1 - np.clip((q2 - np.quantile(q2, .988)) / .07, 0, 1) * .75; l = .86 + .14 * np.clip(1 - (q - q.min()) / (q.max() - q.min()), 0, 1)
P = np.dstack([enc(l)] * 3 + [al]); save(P, 'paint.png')
yy, xx = np.meshgrid(np.arange(n), np.arange(n), indexing='ij'); band = (((xx + yy) / n * 2) % 1 < .5)
y = np.array([0xff, 0xc2, 0x1a]) / 255; save(np.dstack([enc(l[..., None] * y), al * band]), 'hatch.png')
