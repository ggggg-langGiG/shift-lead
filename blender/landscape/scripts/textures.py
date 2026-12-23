"""Draws the small textures the landscape uses (Pillow + numpy, no outside images).  python textures.py
foliage.png 512: two needle branches, light grey, cut-out. grassblades.png 512: four grass tufts in their own colours, cut-out (tall / short / dry / thin).
bark.jpg 256, grass.jpg, forestfloor.jpg, stone.jpg + stone-normal.jpg 512: seamless tiles."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures'); os.makedirs(OUT, exist_ok=True)
R = random.Random(7); 
def grey(v, w=0): return (int(min(255, v*(1+w))), int(min(255, v)), int(max(0, v*(1-1.6*w))), 255)
def conifer(n, step, needle, fill):        # stem from the bottom middle to the top, twigs with needles both sides
    def f(d, W, H):
        cx = W/2; k = H/256
        def twig(x, y, a, L, lay):
            m = max(3, int(L/(step*k))); c, s = math.cos(a), math.sin(a)
            d.line([(x, y), (x+L*c, y+L*s)], fill=(125, 105, 85, 255), width=int(1.1*k))
            for i in range(m):
                t = (i+.5)/m; px, py = x+L*t*c, y+L*t*s; l = k*needle*(1-.35*t)*R.uniform(.7, 1.2)
                for sg in (-1, 1):
                    b = a+sg*R.uniform(.5, .95); v = R.uniform(112, 172)+48*t+20*lay
                    d.line([(px, py), (px+l*math.cos(b), py+l*math.sin(b))], fill=grey(v, .03), width=max(2, int(.75*k)))
        for lay in (0, 1):
            for i in range(n):
                t = (i+.5*lay)/(n+.5); y = H*(.97-.86*t); L = W*fill*((1-t)**.75*min(1, .55+t*2.5)+.06)
                for sg in (-1, 1): twig(cx, y, -math.pi/2+sg*(1.0-.25*t+R.uniform(-.1, .1)), L*R.uniform(.8, 1), lay)
            twig(cx, H*.98, -math.pi/2, H*.93, lay)
    return f
def tuft(n, hmin, spread, dry, seeds):       # grass: curved, tapering blades from a narrow foot, in their real colours
    def f(d, W, H):
        for i in range(n):
            t = i/n; q = R.uniform(-1, 1); x = W*(.5+.13*q); h = H*R.uniform(hmin, .97)*(1-.30*abs(q)); lean = W*(spread*q*R.uniform(.3, 1.15)+R.uniform(-.07, .07)); curl = R.uniform(1.6, 3.0); w = W*R.uniform(.0045, .0095); yel = R.random() < dry
            droop = h*R.uniform(0, .22)*abs(lean)/(W*.3); base = np.array([58, 76, 30]) if not yel else np.array([116, 100, 58]); tip = np.array([R.uniform(112, 150), R.uniform(148, 176), R.uniform(62, 86)]) if not yel else np.array([R.uniform(196, 222), R.uniform(178, 200), R.uniform(116, 140)])
            seed = seeds and R.random() < seeds; P = []; N = 14
            if seed: h = H*R.uniform(.82, .97); w *= .55; droop *= .5; tip = np.array([176, 164, 104])
            for j in range(N+1): u = j/N; P.append((x+lean*u**curl, H*.998-h*u+droop*u**4, w*(1-u)**.55+(.0012*W if u < 1 else 0)))
            shade = .62+.45*t
            for j in range(N):
                (x0, y0, w0), (x1, y1, w1) = P[j], P[j+1]; u = (j+.5)/N; c = (base+(tip-base)*min(1, u*1.35))*shade
                d.polygon([(x0-w0, y0), (x0, y0), (x1, y1), (x1-w1, y1)], fill=(*[int(min(255, v)) for v in c], 255)); d.polygon([(x0, y0), (x0+w0, y0), (x1+w1, y1), (x1, y1)], fill=(*[int(min(255, v*.82)) for v in c], 255))     # folded along the middle
            if seed:
                for j in range(26):
                    u = 1-.26*j/26; x1 = x+lean*u**curl; y1 = H*.998-h*u+droop*u**4; a = -math.pi/2+R.choice((-1, 1))*R.uniform(.2, .75); l = H*.030*(.6+.8*j/26); c = np.array([188, 164, 104])*R.uniform(.75, 1.1)
                    d.line([(x1, y1), (x1+l*math.cos(a), y1+l*math.sin(a))], fill=(*[int(v) for v in c], 255), width=int(W*.007))
    return f
def pack(cells, size, light):
    atlas = Image.new('RGBA', size)
    for f, W, H, w, h, at, foot in cells:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); f(ImageDraw.Draw(im), W, H); a = np.asarray(im, float)/255; rgb, al = a[..., :3]*a[..., 3:], a[..., 3]      # shrink with premultiplied alpha
        sh = lambda x: np.asarray(Image.fromarray((x*255).astype('uint8')).resize((w, h), Image.BOX), float)/255
        al = sh(al); rgb = np.stack([sh(rgb[..., k]) for k in range(3)], -1); mean = rgb.sum((0, 1))/al.sum(); B, BA = rgb.copy(), al.copy()
        for s in (1, 2, 4, 8, 16):          # colour bleeds past the edges so nothing gets a dark rim when it's shrunk
            g = lambda x: np.asarray(Image.fromarray(np.uint8(np.clip(x, 0, 1)*255)).filter(ImageFilter.GaussianBlur(s)), float)/255
            ga = g(al); m = (BA < .02) & (ga > .02); q = np.stack([g(rgb[..., k]) for k in range(3)], -1)/np.maximum(ga, .01)[..., None]; B[m] = q[m]; BA[m] = 1
        B = np.clip(np.where(BA[..., None] >= 1, B, np.where(al[..., None] > .02, rgb/np.maximum(al, .02)[..., None], mean)), 0, 1)**light
        al = np.clip(al*1.3, 0, 1); al[0] = al[:, 0] = al[:, -1] = 0
        if not foot: al[-1] = 0
        atlas.paste(Image.fromarray(np.uint8(np.clip(np.dstack([B, al]), 0, 1)*255), 'RGBA'), at)
    q = np.asarray(atlas).copy(); q[..., :3] = q[..., :3]//6*6; q[..., 3] = np.minimum(255, np.round(q[..., 3]/17)*17); return Image.fromarray(q)      # fewer steps: a smaller file
# needles are light grey: each tree's own green is multiplied in
pack([(conifer(13, 1.9, 8.5, .49), 1536, 2048, 256, 512, (0, 0), False), (conifer(9, 2.4, 12, .50), 1536, 2048, 256, 512, (256, 0), False)], (512, 512), .62).save(OUT+'/foliage.png', optimize=True)

rs = np.random.RandomState(3)
def noise(w, h, cx, cy):            # smooth seamless noise 0..1
    g = rs.rand(cy, cx); x = np.arange(w)/w*cx; y = np.arange(h)/h*cy; xi, yi = x.astype(int), y.astype(int); f = lambda t: t*t*(3-2*t)
    fx, fy = f(x-xi)[None], f(y-yi)[:, None]; G = lambda a, b: g[np.ix_((yi+a) % cy, (xi+b) % cx)]
    return (G(0, 0)*(1-fx)+G(0, 1)*fx)*(1-fy)+(G(1, 0)*(1-fx)+G(1, 1)*fx)*fy
W, H = 256, 256
warp = noise(W, H, 8, 8)*.9; u = (np.arange(W)/W*18)[None]+warp; ridge = np.abs((u % 1)-.5)*2
crack = np.abs(((np.arange(H)/H*11)[:, None]+noise(W, H, 16, 8)*2.5+np.floor(u)*.37) % 1-.5)*2
v = .42+.42*np.clip(ridge*2.2, 0, 1)*np.clip(crack*4+.35, 0, 1)+.16*(noise(W, H, 48, 48)-.5)
Image.fromarray(np.uint8(np.clip(np.dstack([v*1.03, v, v*.96]), 0, 1)*255)).save(OUT+'/bark.jpg', quality=85)
# grassblades.png, grass.jpg, forestfloor.jpg, stone.jpg and stone-normal.jpg come from turf.py, rocks_sculpt.py and finish_ground.py
