"""The compact's paint, dust, plates, hubcaps: one texture set drawn from the same formulas as the body.
python look.py [size]  ->  tex/<size>_{color,mr,normal}.png        charts(P,T,N,mat,grp) -> UVs for any part"""
import sys, os, numpy as np; sys.path.insert(0, '.')
import compact_shape as S
from compact_lines import *; from surf import step, normals, sdpoly, roundpoly
SZ = 1024
SIDE, TOP, FRT, REA = (8, 8, 986, 384, 290.), (8, 404, 510, 116, 150.), (530, 404, 246, 250, 290.), (786, 404, 188, 292, 220.)   # x,y,w,h, pixels per metre
WH, WHS = (8, 530, 240), (256, 530, 240); PLATE = (786, 706, 228, 114); STK = (530, 666, 200, 62); PRM = (8, 920, 84, 60); TREAD = (626, 740, 128, 60)
LS, LT, LF_, LR_ = (8, 780, 306, 120, 90.), (322, 780, 306, 70, 90.), (636, 806, 76, 120, 90.), (720, 826, 76, 120, 90.)          # small whole-car views for the farthest version
Z0, Y0, RWH = -1.66, .14, .272
FLAT = dict(BlackPlastic=(.034, .034, .035, .62, 0), GlossBlack=(.009, .009, .010, .22, 0), Black=(.008, .008, .008, .9, 0), CabinDark=(.020, .020, .021, .9, 0), CabinGrey=(.055, .056, .058, .8, 0), LampRed=(.42, .012, .012, .14, 0), LampRed3=(.36, .012, .012, .25, 0), LampAmber=(.85, .28, .03, .2, 0),
 LampAmberIn=(.80, .24, .025, .35, 0), LampRedInner=(.16, .006, .006, .4, 0), LampRedLit=(.62, .02, .02, .3, 0), LampClear=(.70, .70, .70, .3, 0), Reflector=(.86, .87, .88, .40, 1), Chrome=(.78, .79, .80, .12, 1), Steel=(.40, .40, .41, .38, 1), SatinDark=(.10, .10, .105, .4, .7), Seat=(.075, .080, .092, .92, 0), MirrorGlass=(.70, .74, .78, .06, 1),
 SteelRim=(.022, .022, .023, .5, .2), HubMid=(.10, .10, .105, .5, 0), Rubber=(.021, .021, .021, .88, 0), LoGlass=(.030, .036, .038, .12, 0))
NAMES = list(FLAT)
def sw(m): i = NAMES.index(m) if m in NAMES else 0; return 812 + 26 * (i % 8), 890 + 26 * (i // 8)
def hsh(i, j, k, s): v = np.sin(i * 127.1 + j * 311.7 + k * 74.7 + s * 19.19) * 43758.5453; return v - np.floor(v)
def noise(P, scale, seed=0, octs=4):
    out = 0; amp = .5; tot = 0
    for o in range(octs):
        q = P * scale * 2**o + 17.3 * (o + seed) + 100; i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); v = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): v = v + hsh(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed + o) * (t[..., 0] if a else 1 - t[..., 0]) * (t[..., 1] if b else 1 - t[..., 1]) * (t[..., 2] if c else 1 - t[..., 2])
        out = out + amp * v; tot += amp; amp *= .5
    return out / tot
mix = lambda a, b, t: a + (np.asarray(b) - a) * t[..., None]
def dust(P, N):
    y = P[..., 1]; q = S.rho(P[..., 2], y); n = noise(P, 7., 3); sill = 1 - step(.20, .44, y + .16 * (n - .5)); arch = (1 - step(.33, .47, q + .10 * (n - .5))) * (1 - step(.42, .60, y)); rear = step(-1.15, -1.5, P[..., 2]) * .55 * (1 - step(.35, .95, y + .2 * (n - .5)))
    d = np.maximum(np.maximum(sill * .50, arch * .34), rear * .5); streak = noise(P * [1, .25, 1], 45., 5, 2); return np.clip(d * (.62 + .75 * streak) + .05 * noise(P, 3., 8), 0, .8)
DUST = np.array([.225, .190, .145])
def paint(P, N):
    up = np.clip(N[..., 1], 0, 1); n = noise(P, 2.4, 1); fine = noise(P, 60., 2, 2); fade = np.clip(.16 + .62 * up**1.6 * (.55 + .9 * n) + .22 * (n - .45), 0, 1); c = mix(np.array([.255, .0100, .0090]), [.350, .046, .036], fade); c = c * (.965 + .07 * fine)[..., None]
    r = .30 + .22 * fade + .05 * (fine - .5); d = dust(P, N); return mix(c, DUST, d * .78), np.clip(r + .5 * d, 0, .95), 0 * r
def plastic(P, N):
    n = noise(P, 5., 4); g = noise(P, 160., 6, 1); c = mix(np.array([.030, .030, .031]), [.060, .059, .057], np.clip(.25 + .8 * (n - .3), 0, 1)) * (.9 + .2 * g)[..., None]; d = dust(P, N); return mix(c, DUST, d * .72), np.clip(.62 + .3 * d, 0, .95), 0 * n
def cast(p, d, n=60):
    for _ in range(n): p = p + (np.clip(S.body(p) * .8, -.01, .3)[:, None] * d)
    return p
def dome(r): return .016 * (1 - (r / .162)**2) + .0045 * np.exp(-((r - .148) / .008)**2) - .006 * np.exp(-((r - .052) / .010)**2) + .004 * step(.046, .036, r)
SQ = roundpoly([(.078, -.013), (.136, -.026), (.136, .026), (.078, .013)], .012, 6)
def slot(y, z): r = np.hypot(y, z); t = np.arctan2(y, z); w = 2 * np.pi / 8; t = (t + w / 2) % w - w / 2; return sdpoly(SQ, (r * np.cos(t)).ravel(), (r * np.sin(t)).ravel()).reshape(r.shape)
def build(size):
    from PIL import Image, ImageDraw, ImageFont
    k = size // SZ; C = np.zeros((size, size, 3)); C[:] = .03; R = np.full((size, size), .8); M = np.zeros((size, size)); NM = np.zeros((size, size, 3)); NM[..., 2] = 1
    def rect(b, pad=3): x, y, w, h = [int(v * k) for v in b[:4]]; p = pad * k; return slice(y - p, y + h + p), slice(x - p, x + w + p), (np.arange(-p, w + p) + .5) / k, (np.arange(-p, h + p) + .5) / k
    up = lambda a, hw: np.stack([np.asarray(Image.fromarray(a[..., i].astype('f')).resize((hw[1], hw[0]), Image.BICUBIC)) for i in range(a.shape[-1])], -1)
    def chart(b, kind, lo=False):
        ys, xs, u, v = rect(b, 2 if lo else 3); s = b[4]; st = max(1, 4 * k if not lo else k); uu = np.linspace(u[0], u[-1], len(u) // st + 1); vv = np.linspace(v[0], v[-1], len(v) // st + 1); U, V = np.meshgrid(uu / s, vv / s); a = U.ravel(); c = V.ravel(); o = np.ones_like(a)
        if kind == 'side': p, d = np.stack([o * 1.1, Y0 + b[3] / s - c, Z0 + a], 1), [-1, 0, 0]
        elif kind == 'top': p, d = np.stack([c, o * 1.8, Z0 + a], 1), [0, -1, 0]
        elif kind == 'front': p, d = np.stack([a, Y0 + b[3] / s - c, o * 2.0], 1), [0, 0, -1]
        else: p, d = np.stack([a, Y0 + b[3] / s - c, o * -2.0], 1), [0, 0, 1]
        q = cast(p, np.array(d, float)); ax = {'side': 0, 'top': 1}.get(kind, 2); bad = np.abs(S.body(q)) > .01; q[bad, ax] = {'side': .70, 'top': .8, 'front': 1.3, 'rear': -1.3}[kind]; n = normals(S.body, q)
        P = up(q.reshape(*U.shape, 3), (len(v), len(u))); N = up(n.reshape(*U.shape, 3), (len(v), len(u))); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
        # exact in-plane coordinates
        E, F = np.meshgrid(u / s, v / s)
        if kind == 'side': P[..., 2] = Z0 + E; P[..., 1] = Y0 + b[3] / s - F
        elif kind == 'top': P[..., 0] = F; P[..., 2] = Z0 + E
        else: P[..., 0] = E; P[..., 1] = Y0 + b[3] / s - F
        c0, r0, m0 = paint(P, N); c1, r1, m1 = plastic(P, N); Q = P.reshape(-1, 3); L = CLAD(Q) < .0035
        if kind == 'side': L |= (ST(-.315, .722)(Q) < .001) | (ST(-.622, -.347)(Q) < .001)
        if kind == 'rear': L |= STR(Q) < .001
        L = L.reshape(E.shape); c0[L] = c1[L]; r0[L] = r1[L]
        def col(g, m):
            w = np.clip(.5 - g(Q).reshape(E.shape) * s * k, 0, 1); c0[:] = mix(c0, FLAT[m][:3], w); r0[:] = r0 + (FLAT[m][3] - r0) * w
        if not lo and size == SZ:                                    # shut lines, window trim and openings: under the separate panels close up, seen on the middle version
            ln = lambda g, clip=None, w=.0027: col((lambda P: np.abs(g(P)) - w) if clip is None else (lambda P: np.maximum(np.abs(g(P)) - w, clip(P))), 'Black')
            if kind == 'side': ln(DF); col(DLOX, 'GlossBlack'); col(DLO, 'LoGlass'); col(LFX, 'GlossBlack'); ln(BF, lambda P: .8 - Z(P)); ln(BR, lambda P: Z(P) + .8); col(lambda P: np.maximum(LRX(P), Z(P) + 1.0), 'GlossBlack'); col(lambda P: np.maximum(np.abs(Z(P) + .205) - .085, np.abs(Y(P) - S.YH) - .012), 'Black')
            if kind == 'top': ln(HOOD); col(WSX, 'GlossBlack'); col(WS, 'LoGlass'); col(COWL, 'BlackPlastic'); ln(TG)
            if kind == 'front': ln(HOOD); ln(BF); col(LFX, 'GlossBlack'); col(NOS, 'Black'); col(IN, 'Black'); col(IND, 'LampAmber')
            if kind == 'rear': ln(TG); ln(BR); col(lambda P: RW(P) - .012, 'GlossBlack'); col(RW, 'LoGlass'); col(LRX, 'GlossBlack')
        if lo:
            if kind == 'side': col(DLOX, 'GlossBlack'); col(DLO, 'LoGlass'); col(lambda P: -HOLE(P), 'Black'); col(LFX, 'LampClear'); col(lambda P: np.maximum(LRX(P), Z(P) + 1.2), 'LampRed'); col(lambda P: np.maximum(np.abs(DF(P)) - .004, DLOX(P) * -1), 'Black'); col(lambda P: np.maximum(np.abs(Z(P) + .205) - .085, np.abs(Y(P) - S.YH) - .014), 'Black')
            if kind == 'top': col(WSX, 'LoGlass'); col(COWL, 'BlackPlastic'); col(RW, 'LoGlass')
            if kind == 'front': col(WSX, 'LoGlass'); col(COWL, 'BlackPlastic'); col(LFX, 'GlossBlack'); col(LF, 'LampClear'); col(NOS, 'Black'); col(IN, 'Black'); col(IND, 'LampAmber'); col(lambda P: np.maximum(X(P) - .152, np.abs(Y(P) - .505) - .076), 'LampClear')
            if kind == 'rear': col(lambda P: RW(P) - .012, 'LoGlass'); col(LRX, 'LampRed'); col(lambda P: np.maximum(X(P) - .152, np.abs(Y(P) - .69) - .076), 'LampClear'); col(lambda P: np.maximum(X(P) - .16, np.abs(Y(P) - .838) - .02), 'Black')
        C[ys, xs], R[ys, xs], M[ys, xs] = c0, r0, m0
    for b, n in ((SIDE, 'side'), (TOP, 'top'), (FRT, 'front'), (REA, 'rear')): chart(b, n)
    for b, n in ((LS, 'side'), (LT, 'top'), (LF_, 'front'), (LR_, 'rear')): chart(b, n, True)
    bold = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; bold = bold if os.path.exists(bold) else None; font = lambda s: ImageFont.truetype(bold, int(s)) if bold else ImageFont.load_default(int(s))
    lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055)**2.4)
    def pic(b, draw, rough):
        q = 4; w, h = int(b[2] * k * q), int(b[3] * k * q); im = Image.new('RGB', (w, h), (255, 255, 255)); draw(ImageDraw.Draw(im), w, h); a = lin(np.asarray(im.resize((w // q, h // q), Image.LANCZOS), float) / 255); ys, xs, _, _ = rect(b, 0); C[ys, xs] = a; R[ys, xs] = rough
    def plate(d, w, h):
        d.rectangle((0, 0, w, h), fill=(222, 222, 214)); d.rounded_rectangle((w * .015, h * .03, w * .985, h * .97), h * .08, outline=(38, 84, 60), width=int(h * .025)); d.text((w / 2, h * .155), 'RIVERTON COUNTY', font=font(h * .125), fill=(38, 84, 60), anchor='mm'); d.text((w / 2, h * .555), 'KTB 318', font=font(h * .40), fill=(30, 66, 48), anchor='mm'); d.text((w / 2, h * .895), 'WATER WORKS', font=font(h * .095), fill=(38, 84, 60), anchor='mm')
        for x in (.12, .88): d.ellipse((w * x - h * .04, h * .10, w * x + h * .04, h * .18), fill=(120, 120, 116))
    pic(PLATE, plate, .45)
    def stick(d, w, h): d.rectangle((0, 0, w, h), fill=(226, 205, 150)); d.rectangle((0, h * .80, w, h), fill=(40, 98, 110)); d.text((w / 2, h * .42), 'SMALL CAR CLUB', font=font(h * .31), fill=(40, 60, 70), anchor='mm')
    pic(STK, stick, .6)
    def perm(d, w, h): d.rectangle((0, 0, w, h), fill=(28, 74, 132)); d.text((w / 2, h * .28), 'LOT B', font=font(h * .30), fill=(240, 240, 240), anchor='mm'); d.text((w / 2, h * .68), '118', font=font(h * .44), fill=(250, 214, 60), anchor='mm')
    pic(PRM, perm, .5)
    # wheel faces: hubcap to r .168, tyre side beyond; the second one has kissed a kerb
    q = 3; n = 240 * k; tw = Image.new('L', (int(2 * np.pi * .225 * n / (2 * RWH) * q), int(.030 * n / (2 * RWH) * q)), 0); td = ImageDraw.Draw(tw)
    for i, t in enumerate(('TOWNLINE', '155/70 R13', 'TOWNLINE', 'TUBELESS')): td.text((tw.width * (i + .5) / 4, tw.height / 2), t, font=font(tw.height * .72), fill=255, anchor='mm')
    tw = np.asarray(tw, float) / 255
    for b, scuffed in ((WH, 0), (WHS, 1)):
        ys, xs, u, v = rect((*b, b[2])); E, F = np.meshgrid((u / b[2] * 2 - 1) * RWH, (1 - v / b[2] * 2) * RWH); r = np.hypot(E, F); ang = np.arctan2(F, E); P = np.stack([0 * E + .3 * scuffed, F, E], -1); hf = .5 * dome(np.minimum(r, .162)); sl = slot(F, E); hf = hf - .011 * step(.0005, -.0042, sl)
        for i in range(8): t = 2 * np.pi * (i + .5) / 8; dd = np.hypot(E - .064 * np.cos(t), F - .064 * np.sin(t)); hf = hf + .0034 * step(.0072, .0052, dd)
        hf = np.where(r > .1655, 0, hf); g = noise(P, 9., 11); fin = noise(P, 260., 12, 2); c = np.array([.255, .26, .265]) * (.88 + .16 * g + .06 * fin)[..., None]; dirt = np.clip(1.6 * noise(P, 26., 13) - .55, 0, 1) * step(.05, .16, r) * .55 + .35 * step(.140, .165, r); c = mix(c, DUST * .55, np.clip(dirt, 0, .7)); ro = .42 + .25 * dirt
        c = c * (1 - .55 * np.exp(-np.maximum(sl, 0) / .0022))[..., None]; w = sl < -.0015; c[w] = .012; ro[w] = .8; mid = r < .0262; c[mid] = np.array([.09, .09, .095]) * (.9 + .2 * g[mid])[..., None]; rg = np.abs(r - .0272) < .0010; c[rg] = .03
        if scuffed:
            a0 = np.exp(-((ang - .70) / .80)**4); sc = noise(np.stack([r * 3.2, 0 * r, ang * .10], -1), 60., 21, 3); arc = a0 * step(.110, .140, r) * step(.42, .50, sc + .10 * step(.14, .165, r)); lone = np.exp(-((r - .118 - .05 * (ang - .55)**2) / .0011)**2) * np.exp(-((ang - .48) / .34)**4) + np.exp(-((r - .104 - .035 * (ang - .7)) / .0009)**2) * np.exp(-((ang - .80) / .22)**4)
            gouge = np.clip(arc + lone, 0, 1) * (r < .165) * (sl > .001); c = mix(c, [.045, .043, .040], np.clip(gouge * 1.2, 0, .95)); white = a0 * step(.55, .66, noise(np.stack([r * 6, 0 * r, ang * .2], -1), 70., 22, 2)) * step(.13, .155, r) * (r < .165) * (sl > .001); c = mix(c, [.62, .62, .60], white * .9); ro = ro + .35 * gouge; hf = hf - .0009 * gouge
        tyre = r > .1665; tc = np.array([.020, .020, .020]) * (.85 + .4 * noise(P, 40., 14))[..., None]; ti = ((ang / (2 * np.pi)) % 1); tr = (r - .212) / .026; ix = np.clip((ti * tw.shape[1]).astype(int), 0, tw.shape[1] - 1); iy = np.clip(((1 - tr) * tw.shape[0]).astype(int), 0, tw.shape[0] - 1); let = np.where((tr > 0) & (tr < 1), tw[iy, ix], 0)
        dd = np.clip(.10 + .55 * step(.225, .265, r) * noise(P, 14., 15), 0, .6); tc = mix(tc, DUST * .7, dd); tc = tc * (1 + .8 * let)[..., None]; tc = tc * (1 - .75 * np.exp(-(r - .1665) / .003))[..., None]; c[tyre] = tc[tyre]; ro = np.where(tyre, .86, ro); hf = np.where(tyre, .0008 * let + .0010 * np.exp(-((r - .206) / .0012)**2) + .0010 * np.exp(-((r - .244) / .0012)**2), hf)
        px = 2 * RWH / n; gy, gx = np.gradient(hf, px); nn = np.stack([-gx * .8, gy * .8, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True); C[ys, xs], R[ys, xs], NM[ys, xs] = c, ro, nn
    ys, xs, u, v = rect(TREAD); E, F = np.meshgrid(u, v); gr = np.minimum(np.abs((F - 15) % 60 - 3), np.abs((F - 39) % 60 - 3)) < 2.2; bl = ((E + 6 * np.sin(F / 9)) % 16) < 2.6; C[ys, xs] = np.where((gr | bl)[..., None], .006, .026); R[ys, xs] = .92
    for m, x in FLAT.items():
        a, b = sw(m); w = (slice((b - 11) * k, (b + 11) * k), slice((a - 11) * k, (a + 11) * k)); C[w], R[w], M[w] = x[:3], x[3], x[4]
    if size == SZ: M *= .45                          # the game has little to mirror: full metal would go black there
    os.makedirs('tex', exist_ok=True); srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 0, 1)**(1 / 2.4) - .055); u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype('u1')
    Image.fromarray(u8(srgb(C))).save(f'tex/{size}_color.png'); Image.fromarray(u8(np.stack([np.ones_like(R), R, M], -1))).save(f'tex/{size}_mr.png'); Image.fromarray(u8(NM * .5 + .5)).save(f'tex/{size}_normal.png')
# ---- UVs
def uvpix(b, a, c): return np.stack([b[0] + a, b[1] + c], -1)
def body_uv(P, N3, lo=False):
    """P: triangles x 3 x 3, N3: face normals. Each triangle goes to the view that sees it best"""
    A = (LS, LT, LF_, LR_) if lo else (SIDE, TOP, FRT, REA); x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; uv = np.zeros((*x.shape, 2)); ny, nz = N3[:, 1], N3[:, 2]; top = (ny > .60) & (y.mean(1) > .6); fr = ~top & (nz > .66) & ((y.max(1) < .99) | lo); re = ~top & (nz < -.66); si = ~(top | fr | re)
    for w, b, a, c in ((si, A[0], z - Z0, Y0 + A[0][3] / A[0][4] - y), (top, A[1], z - Z0, x), (fr, A[2], x, Y0 + A[2][3] / A[2][4] - y), (re, A[3], x, Y0 + A[3][3] / A[3][4] - y)): uv[w] = uvpix(b, a[w] * b[4], c[w] * b[4])
    return uv
def wheel_uv(P, scuffed): b = WHS if scuffed else WH; return uvpix(b, (P[..., 2] / RWH * .5 + .5) * b[2], (.5 - P[..., 1] / RWH * .5) * b[2])
def finish(uv): return np.stack([uv[..., 0] / SZ, 1 - uv[..., 1] / SZ], -1)
if __name__ == '__main__':
    from PIL import Image
    sz = int(sys.argv[1]) if len(sys.argv) > 1 else 1024; build(sz)
    for k in ('color', 'mr'): Image.open(f'tex/{sz}_{k}.png').save(f'tex/{sz}_{k}.jpg', quality=92, subsampling=0)
    if len(sys.argv) < 2 or sys.argv[1] == '1024':       # the game's files
        from PIL import Image
        for k in ('color', 'mr'): Image.open(f'tex/1024_{k}.png').save(f'tex/compact_{k}.jpg', quality=88, subsampling=0)
        Image.open('tex/1024_normal.png').quantize(255).convert('RGB').save('tex/compact_normal.png', optimize=True)
        g = np.zeros((4, 16, 4), 'u1')
        for i, c in enumerate(((.10, .13, .12, .30), (.9, .92, .95, .13), (.40, .008, .010, .72), (.75, .22, .02, .72))): g[:, i * 4:i * 4 + 4] = [int(255 * (1.055 * v**(1 / 2.4) - .055)) for v in c[:3]] + [int(255 * c[3])]
        Image.fromarray(g).save('tex/compact_glass.png')
