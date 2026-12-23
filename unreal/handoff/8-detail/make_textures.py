"""Sharper versions of the plant's own pictures. Same names, same layout, same tile size; no AI, no outside pictures.
   blender -b --factory-startup --python make_textures.py          writes textures/ here, reads build/full and shift-lead only
From a finer source file:  brushed steel (512 px sources, the .glb held 128 or 256), the eye's white (2048, was 1024).
Drawn again, larger, from the recipe that made it (same random numbers, so every mark is where it was):
  concrete floor and wall, floor paint, lane chain, rack upright, Rejects label."""
import bpy, numpy as np, os, re, json, struct, zlib
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(H + '/../..'); OLD = R + '/build/full/textures/'; B = R + '/shift-lead/blender/'; O = H + '/textures/'
os.makedirs(O, exist_ok=True)
def load(f):
    im = bpy.data.images.load(f); w, h = im.size; a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)[::-1].astype(float) * 255
def save(n, a):
    a = np.clip(a + .5, 0, 255).astype('u1'); h, w, c = a.shape; f = np.zeros((h, w * c + 1), 'u1'); f[:, 0] = 2; f[:, 1:] = np.diff(np.concatenate([np.zeros((1, w, c), 'u1'), a]).astype('i2'), axis=0).astype('u1').reshape(h, -1)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(O + n + '.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + ch(b'IDAT', zlib.compress(f.tobytes(), 9)) + ch(b'IEND', b''))
def down(a, n): k = a.shape[0] // n; j = a.shape[1] // max(1, a.shape[1] // k); return a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
def report(n, new, old):      # shrunk to the old size, is it still the same picture?
    d = down(new, old.shape[0])[..., :3]; q = old[..., :3]; c = np.corrcoef((d - d.mean()).ravel(), (q - q.mean()).ravel())[0, 1]
    print(f'SL {n:26s} {old.shape[1]}x{old.shape[0]} -> {new.shape[1]}x{new.shape[0]}  mean {q.mean():.1f} -> {d.mean():.1f}  contrast {q.std():.2f} -> {d.std():.2f}  alike {c:.3f}')
pics = [f[:-4] for f in sorted(os.listdir(OLD))]; which = lambda pat: [n for n in pics if re.search(pat, n)]
# ---------------------------------------------------------------- finer source files
for n in which(r'rush'):
    old = load(OLD + n + '.png'); best = None
    for s in ('building/textures/brushed-steel.png', 'cabinets/textures/brushed-steel.png'):
        a = load(B + s)[..., :3]; d = down(a, old.shape[0]); c = np.corrcoef(d.ravel() - d.mean(), old[..., :3].ravel() - old[..., :3].mean())[0, 1]
        if best is None or c > best[0]: best = (c, a, s)
    c, a, s = best
    if c < .5: a = a - a.mean((0, 1)) + old[..., :3].mean((0, 1)); print('SL', n, 'has no finer version of its own: the plant steel, at its brightness')
    save(n, a); report(n, a, old)
for n in which('eye_white'): a = load(B + 'building/textures/eye-white.jpg')[..., :3]; save(n, a); report(n, a, load(OLD + n + '.png'))
# ---------------------------------------------------------------- concrete: building/scripts/make_textures.py at 4x. K = new pixels per old pixel
N, K = 512, 4; M = N * K
def noise(seed, cell):        # the recipe's own noise, evaluated between its pixels
    r = np.random.default_rng(seed).standard_normal((N, N)); f = np.fft.fftfreq(N)[:, None] ** 2 + np.fft.fftfreq(N)[None] ** 2; F = np.fft.fft2(r) * np.exp(-f * (cell * np.pi) ** 2); s = np.fft.ifft2(F).real.std()
    G = np.zeros((M, M), complex); i = np.fft.fftfreq(N, 1 / N).astype(int); G[np.ix_(i % M, i % M)] = F; ph = np.exp(-2j * np.pi * np.fft.fftfreq(M) * (K - 1) / 2); return np.fft.ifft2(G * ph[:, None] * ph[None]).real * K * K / s
def grain(seed, cell):        # the same grain at the new pixel size
    r = np.random.default_rng(seed).standard_normal((M, M)); f = np.fft.fftfreq(M)[:, None] ** 2 + np.fft.fftfreq(M)[None] ** 2; x = np.fft.ifft2(np.fft.fft2(r) * np.exp(-f * (cell * np.pi) ** 2)).real; return x / x.std()
def paint(im, x0, y0, x1, y1, dist, fill, soft):      # dist(x, y) in old pixels, below 0 inside; wraps round the edges
    X = np.arange(int(np.floor(x0 * K)) - 6, int(np.ceil(x1 * K)) + 7); Y = np.arange(int(np.floor(y0 * K)) - 6, int(np.ceil(y1 * K)) + 7)
    c = np.clip(.5 - dist((X[None] + .5) / K, (Y[:, None] + .5) / K) / soft, 0, 1); ix = np.ix_(Y % M, X % M); im[ix] = im[ix] * (1 - c) + fill * c
hyp = np.hypot; rng = np.random.default_rng(4)
base = 147 + noise(1, 60) * 3.2 + noise(2, 18) * 2.2 + noise(3, 2.2) * 2.6 + grain(103, 2.2) * 1.5; im = np.full((M, M), 128.)
P = rng.uniform(8, N - 8, (150, 2)); disc = lambda x, y, r: (lambda u, v: hyp(u - x, v - y) - r)
for x, y in P: r = rng.uniform(.5, 1.4); paint(im, x - r, y - r, x + r, y + r, disc(x, y, r + .2), int(rng.uniform(70, 105)), .6)
for x in (N / 4, 3 * N / 4):
    for y in (N / 4, 3 * N / 4): paint(im, x - 5, y - 5, x + 5, y + 5, disc(x, y, 5.3), 142, .5); paint(im, x - 3, y - 3, x + 3, y + 3, disc(x, y, 2.7), 62, .5)
g = base + (im - 128) * .55; w = np.clip(np.stack([g, g + 2.4, g + .6], -1) / 255, 0, 1); wall = 255 * np.where(w < .0031308, w * 12.92, 1.055 * w ** (1 / 2.4) - .055)
g = 127 + noise(11, 60) * 2.4 + noise(12, 22) * 2.6 + noise(13, 2) * 2.6 + grain(113, 2) * 1.5; im = np.zeros((M, M))
def arc(cx, cy, r, a0, a1):
    a0, a1 = np.radians(a0), np.radians(a1); m, h = (a0 + a1) / 2, (a1 - a0) / 2
    return lambda x, y: np.maximum(np.abs(hyp(x - cx, y - cy) - (r - 3.5)) - 3.5, (np.abs((np.arctan2(y - cy, x - cx) - m + np.pi) % (2 * np.pi) - np.pi) - h) * r)
for k in range(5):            # tyre marks. Each is drawn nine times in the recipe (wrapping) with its own length; the copies that touch the tile count
    x, y, r = rng.uniform(N, 2 * N), rng.uniform(N, 2 * N), rng.uniform(90, 260); a = rng.uniform(0, 360)
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            e = rng.uniform(40, 41) + 30; t = np.radians(np.linspace(a, a + e, 40)); px, py = x + ox + r * np.cos(t), y + oy + r * np.sin(t)
            if ((px > N - 9) & (px < 2 * N + 9) & (py > N - 9) & (py < 2 * N + 9)).any(): X = (np.arange(M)[None] + .5) / K + N; Y = (np.arange(M)[:, None] + .5) / K + N; c = np.clip(.5 - arc(x + ox, y + oy, r, a, a + e)(X, Y) / 1.6, 0, 1); im = im * (1 - c) + 15 * c
for k in range(110):          # scratches: the recipe's thinnest line was 8 mm; 4 mm here
    x, y, a, l = rng.uniform(N, 2 * N), rng.uniform(N, 2 * N), rng.uniform(0, 6.3), rng.uniform(4, 18); c, s = np.cos(a), np.sin(a)
    def seg(u, v, x=x, y=y, c=c, s=s, l=l): t = np.clip((u - x) * c + (v - y) * s, 0, l); return hyp(u - x - t * c, v - y - t * s) - .25
    paint(im, min(x, x + c * l) - 1, min(y, y + s * l) - 1, max(x, x + c * l) + 1, max(y, y + s * l) + 1, seg, 26, .5)
g = g - im * .8; floor = np.stack([g - 1.5, g + 1, g + 2], -1)
for pat, a in ((r'concrete_floor|_floor$', floor), (r'_wall$', wall)):
    for n in which(pat): save(n, a); report(n, a, load(OLD + n + '.png'))
# ---------------------------------------------------------------- floor paint: conveyors/scripts/make_textures.py at 4x
enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)
def soft(a, k):
    for _ in range(k): a = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + 2 * a) / 4; a = (np.roll(a, 1, 1) + np.roll(a, -1, 1) + 2 * a) / 4
    return a
def cubic(a, n):              # smooth wrapping enlargement, as Pillow's BICUBIC
    def one(a):
        s = a.shape[0]; x = (np.arange(n) + .5) * s / n - .5; i = np.floor(x).astype(int); out = 0; A = -.5
        for j in range(-1, 3):
            t = np.abs(x - i - j); q = np.where(t < 1, (A + 2) * t ** 3 - (A + 3) * t ** 2 + 1, np.where(t < 2, A * t ** 3 - 5 * A * t ** 2 + 8 * A * t - 4 * A, 0)); out = out + a[(i + j) % s] * q[:, None]
        return out
    return one(one(a).T).T
n0, n1 = 256, 1024; rng = np.random.default_rng(4); rng.random((256, 256)); q = sum(am * cubic(rng.random((s, s)), n1) for s, am in ((9, .2), (23, .45), (48, .4)))
q2 = q + (cubic(soft(rng.random((n0, n0)), 3), n1) - .5) * .9; al = 1 - np.clip((q2 - np.quantile(q2, .988)) / .07, 0, 1) * .75; l = .86 + .14 * np.clip(1 - (q - q.min()) / (q.max() - q.min()), 0, 1)
for n in which('_paint$'):
    old = load(OLD + n + '.png'); a = np.dstack([enc(l)] * 3 + [al]) * 255; save(n, a); report(n, a, old); print('SL    chips, alike', round(np.corrcoef(down(a, 256)[..., 3].ravel(), old[..., 3].ravel())[0, 1], 3))
# ---------------------------------------------------------------- lane chain: js/parts.js chainTex, 128 -> 1024, drawn at 2048 and shrunk
hexa = lambda s: np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float); Z = 16; C = np.zeros((128 * Z, 128 * Z, 3)) + hexa('53585d')
def rect(x, y, w, h, c): C[round(max(0, y) * Z):round((y + h) * Z), round(max(0, x) * Z):round((x + w) * Z)] = c
for k in range(8):
    x = k * 16; t = ((np.arange(13 * Z) + .5) / Z + 1) / 16; rect(x + 1, 5, 13, 118, np.stack([np.interp(t, (0, .6, 1), [hexa(h)[i] for h in ('cdd2d6', 'b2b8bd', '8e959b')]) for i in range(3)], -1)[None])
    for y in (128 * .28, 128 * .72): rect(x + 11, y - 11, 4, 22, hexa('42474c'))
rect(0, 0, 128, 5, hexa('34383c')); rect(0, 123, 128, 5, hexa('34383c')); C = down(C, 1024)
for n in which(r'chain(_00[123])?$'): save(n, C); report(n, C, load(OLD + n + '.png'))
# ---------------------------------------------------------------- rack upright: warehouse/make_textures.py, which drew it at 256 x 512 and stored 64 x 128
Z = 4; y, x = np.meshgrid((np.arange(512 * Z) + .5) / Z, (np.arange(256 * Z) + .5) / Z, indexing='ij'); C = np.zeros((512 * Z, 256 * Z, 3)) + hexa('8aa898')
for cx in (.2 * 256, .8 * 256):
    for cy in (128, 384): d = hyp(x - cx, y - cy); a = np.degrees(np.arctan2(y - cy, x - cx)); C[d < 28] = hexa('7a9787'); C[d < 24] = hexa('1f2422'); C[(d < 24) & (d > 20) & (a > 20) & (a < 160)] = hexa('a9c4b5')
C = down(C, 512)
for n in which('upright'): save(n, C); report(n, C, load(OLD + n + '.png'))
# ---------------------------------------------------------------- Rejects label: the same word in the font it asks for (Arial bold), fitted to the old letters' place
for n in which('rejects_label'):
    old = load(OLD + n + '.png')[..., :3]; dark = old.mean(-1) < 130; X = np.where(dark.any(0))[0]; Y = np.where(dark.any(1))[0]; W, HH = 1024, 256
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'REJECTS'; cu.font = bpy.data.fonts.load('C:/Windows/Fonts/arialbd.ttf'); cu.resolution_u = 24; o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o)
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); V = np.array([v.co[:2] for v in me.vertices]); lo, hi = V.min(0), V.max(0); s = W / 256
    V = np.stack([(X[0] + (V[:, 0] - lo[0]) / (hi[0] - lo[0]) * (X[-1] + 1 - X[0])) * s, (Y[0] + (hi[1] - V[:, 1]) / (hi[1] - lo[1]) * (Y[-1] + 1 - Y[0])) * s], -1); S = 2; m = np.zeros((HH * S, W * S), bool)
    for t in me.loop_triangles:
        p = V[list(t.vertices)] * S; a, b = np.floor(p.min(0)).astype(int), np.ceil(p.max(0)).astype(int) + 1; gx, gy = np.meshgrid(np.arange(a[0], b[0]) + .5, np.arange(a[1], b[1]) + .5); e = [(p[(i + 1) % 3, 0] - p[i, 0]) * (gy - p[i, 1]) - (p[(i + 1) % 3, 1] - p[i, 1]) * (gx - p[i, 0]) for i in range(3)]
        m[a[1]:b[1], a[0]:b[0]] |= ((e[0] >= 0) & (e[1] >= 0) & (e[2] >= 0)) | ((e[0] <= 0) & (e[1] <= 0) & (e[2] <= 0))
    c = down(m[..., None].astype(float), HH); a = hexa('f2f2f2') * (1 - c) + hexa('1d1d1d') * c; save(n, a); report(n, a, old)
print('SL files', len(os.listdir(O)), 'bytes', sum(os.path.getsize(O + f) for f in os.listdir(O)))
