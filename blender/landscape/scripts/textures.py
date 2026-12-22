"""Draws the small textures the landscape uses (Pillow + numpy, no outside images).  python textures.py
foliage.png 512 (alpha cut-out): 2x2 cells  0 conifer branch | 1 broad-leaf cluster / 2 birch-leaf cluster | 3 grass blades
bark.png 256 (left half brown-grey plates, right half birch), repeats upward.  grass.jpg 512, seamless both ways."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures'); os.makedirs(OUT, exist_ok=True)
R = random.Random(7); K = 4; C = 256*K
def cell(draw):
    im = Image.new('RGBA', (C, C), (0, 0, 0, 0)); draw(ImageDraw.Draw(im)); return im
def grey(v, w=0): return (int(min(255, v*(1+w))), int(min(255, v)), int(max(0, v*(1-1.6*w))), 255)
def leaf(d, x, y, a, L, W, v, w=0, n=7):
    P = []
    for i in range(n+1):
        t = i/n; r = W*math.sin(math.pi*t**.8); P.append((t*L, r))
    pts = P+[(p, -q) for p, q in P[::-1]]; c, s = math.cos(a), math.sin(a)
    d.polygon([(x+p*c-q*s, y+p*s+q*c) for p, q in pts], fill=grey(v, w))
    d.polygon([(x+p*c-q*s, y+p*s+q*c) for p, q in P+[(L, 0), (0, 0)]], fill=grey(v*.88, w))        # the half in shade
    d.line([(x, y), (x+L*.95*c, y+L*.95*s)], fill=grey(v*1.13, w), width=max(1, K//2))
def conifer(d):        # stem from the bottom middle to the top, twigs with needles both sides
    cx = C/2
    def twig(x, y, a, L, lay):
        n = int(L/(2.6*K)); c, s = math.cos(a), math.sin(a)
        d.line([(x, y), (x+L*c, y+L*s)], fill=(125, 105, 85, 255), width=int(1.6*K))
        for i in range(n):
            t = (i+.5)/n; px, py = x+L*t*c, y+L*t*s; l = K*(13-5*t)*R.uniform(.7, 1.2)
            for sg in (-1, 1):
                b = a+sg*R.uniform(.55, .95); v = R.uniform(120, 175)+45*t+18*lay
                d.line([(px, py), (px+l*math.cos(b), py+l*math.sin(b))], fill=grey(v, .03), width=int(1.5*K))
    for lay in (0, 1):
        for i in range(9):
            t = (i+.5*lay)/9.5; y = C*(.97-.86*t); L = C*(.47*(1-t)**.75*min(1, .55+t*2.5)+.03)
            for sg in (-1, 1): twig(cx, y, -math.pi/2+sg*(1.0-.25*t+R.uniform(-.08, .08)), L*R.uniform(.88, 1), lay)
        twig(cx, C*.98, -math.pi/2, C*.93, lay)
def broad(n, size, aspect, rad, spread):
    def f(d):
        for i in range(7):
            a = i/7*6.28+R.uniform(-.3, .3); d.line([(C/2, C/2), (C/2+C*.36*math.cos(a), C/2+C*.36*math.sin(a))], fill=(120, 100, 80, 255), width=2*K)
        for i in range(n):
            t = i/n; r = C*rad*math.sqrt(R.random())*(1-.18*t); a = R.uniform(0, 6.28)
            x, y = C/2+r*math.cos(a), C/2+r*math.sin(a); L = C*size*R.uniform(.8, 1.2)
            leaf(d, x-L/2*math.cos(a), y-L/2*math.sin(a), a+R.uniform(-spread, spread), L, L*aspect, 115+90*t+R.uniform(-18, 18), R.uniform(-.02, .06))
    return f
def blades(d):
    for i in range(80):
        t = i/80; q = R.uniform(-1, 1); x = C*(.5+.20*q); h = C*R.uniform(.5, .97)*(1-.45*abs(q)); w = C*.012*R.uniform(.7, 1.3); b = C*(.24*q*R.uniform(.3, 1.1)+R.uniform(-.05, .05))
        pts = [(x+b*u*u, C*.995-h*u, w*(1-u)**.6) for u in (0, .25, .5, .75, .9, 1)]
        for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
            d.polygon([(x0-w0, y0), (x0+w0, y0), (x1+w1, y1), (x1-w1, y1)], fill=grey((90+75*t)+75*(1-y1/C), .05))
atlas = Image.new('RGBA', (512, 512))
for i, f in enumerate((conifer, broad(130, .17, .27, .39, .9), broad(150, .115, .34, .40, 1.2), blades)):
    im = cell(f); a = np.asarray(im, float)/255; rgb, al = a[..., :3]*a[..., 3:], a[..., 3]      # shrink with premultiplied alpha
    sh = lambda x: np.asarray(Image.fromarray((x*255).astype('uint8')).resize((256, 256), Image.BOX), float)/255
    al = sh(al); rgb = np.stack([sh(rgb[..., k]) for k in range(3)], -1); mean = rgb.sum((0, 1))/al.sum()
    # colour bleeds past the edges so nothing gets a dark rim when it's shrunk
    B, BA = rgb.copy(), al.copy()
    for s in (1, 2, 4, 8, 16):
        g = lambda x: np.asarray(Image.fromarray(np.uint8(np.clip(x, 0, 1)*255)).filter(ImageFilter.GaussianBlur(s)), float)/255
        ga = g(al); m = (BA < .02) & (ga > .02); q = np.stack([g(rgb[..., k]) for k in range(3)], -1)/np.maximum(ga, .01)[..., None]
        B[m] = q[m]; BA[m] = 1
    B = np.where(BA[..., None] >= 1, B, np.where(al[..., None] > .02, rgb/np.maximum(al, .02)[..., None], mean))
    B = np.clip(B, 0, 1)**.62                       # light grey: each tree's own colour is multiplied in
    al = np.clip(al*1.25, 0, 1); al[0] = al[:, 0] = al[:, -1] = 0
    if i != 3: al[-1] = 0
    atlas.paste(Image.fromarray(np.uint8(np.clip(np.dstack([B, al]), 0, 1)*255), 'RGBA'), (256*(i % 2), 256*(i//2)))
# fewer grey steps: a much smaller file, no visible difference
q = np.asarray(atlas).copy(); q[..., :3] = q[..., :3]//6*6; q[..., 3] = np.minimum(255, np.round(q[..., 3]/17)*17); Image.fromarray(q).save(OUT+'/foliage.png', optimize=True)

rs = np.random.RandomState(3)
def noise(w, h, cx, cy):            # smooth seamless noise 0..1
    g = rs.rand(cy, cx); x = np.arange(w)/w*cx; y = np.arange(h)/h*cy; xi, yi = x.astype(int), y.astype(int); f = lambda t: t*t*(3-2*t)
    fx, fy = f(x-xi)[None], f(y-yi)[:, None]; G = lambda a, b: g[np.ix_((yi+a) % cy, (xi+b) % cx)]
    return (G(0, 0)*(1-fx)+G(0, 1)*fx)*(1-fy)+(G(1, 0)*(1-fx)+G(1, 1)*fx)*fy
W, H = 128, 256
warp = noise(W, H, 4, 8)*.9; u = (np.arange(W)/W*9)[None]+warp; ridge = np.abs((u % 1)-.5)*2
crack = np.abs(((np.arange(H)/H*11)[:, None]+noise(W, H, 8, 8)*2.5+np.floor(u)*.37) % 1-.5)*2
v = .42+.42*np.clip(ridge*2.2, 0, 1)*np.clip(crack*4+.35, 0, 1)+.16*(noise(W, H, 24, 48)-.5)
brown = np.dstack([v*1.03, v, v*.96])
v = .90+.08*(noise(W, H, 8, 12)-.5); b = np.dstack([v, v*.985, v*.95]); im = Image.fromarray(np.uint8(b*255)); d = ImageDraw.Draw(im)
for i in range(46):
    x, y, w, h = rs.randint(-10, W), rs.randint(4, H-6), rs.randint(6, 34), rs.randint(1, 4); d.ellipse([x, y, x+w, y+h], fill=(70, 64, 58) if rs.rand() < .6 else (150, 142, 132))
for i in range(3):
    x, y = rs.randint(10, W-20), rs.randint(20, H-20); d.polygon([(x, y), (x+9, y-14), (x+18, y), (x+9, y+5)], fill=(52, 48, 44))
bk = np.concatenate([np.uint8(np.clip(brown, 0, 1)*255), np.asarray(im.filter(ImageFilter.GaussianBlur(.6)))], 1); Image.fromarray(bk).save(OUT+'/bark.jpg', quality=85)

n = 512*2; base = .5*noise(n, n, 5, 5)+.3*noise(n, n, 11, 11)+.2*noise(n, n, 31, 31); lo, hi = np.array([104, 132, 74]), np.array([160, 186, 116])
im = Image.fromarray(np.uint8(lo+(hi-lo)*np.clip((base-.2)/.6, 0, 1)[..., None])); d = ImageDraw.Draw(im, 'RGBA')
for i in range(30000):
    x, y = R.uniform(0, n), R.uniform(0, n); a = R.uniform(0, 6.28); l = R.uniform(8, 24); q = R.random()
    c = (88, 116, 60, 105) if q < .42 else (166, 194, 118, 85) if q < .86 else (196, 192, 132, 80)
    for dx in (-n, 0, n):
        for dy in (-n, 0, n):
            if -30 < x+dx < n+30 and -30 < y+dy < n+30: d.line([(x+dx, y+dy), (x+dx+l*math.cos(a), y+dy+l*math.sin(a))], fill=c, width=2)
im.resize((512, 512), Image.LANCZOS).save(OUT+'/grass.jpg', quality=84)
