"""Step 3 (Pillow): packs the pictures into treefar.png (512) and paints treeline.png, the far tree line.  python farpics.py <folder>"""
import sys, os, json, random
import numpy as np
from PIL import Image, ImageFilter
D = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures'); size = json.load(open(D+'/size.json'))
BOX = {'pine-a': (0, 0, 128, 256), 'pine-b': (128, 0, 248, 256), 'pine-tall': (248, 0, 336, 256), 'pine-slim': (336, 0, 418, 256), 'spruce': (418, 0, 512, 256),
       'pine-young': (0, 256, 150, 512), 'sapling': (150, 256, 268, 512), 'bush-a': (268, 256, 512, 392), 'bush-b': (268, 392, 512, 512)}
def bleed(a):
    rgb, al = a[..., :3]*a[..., 3:], a[..., 3]; B, BA = a[..., :3].copy(), (al > .35).astype(float)
    g = lambda x, s: np.asarray(Image.fromarray(np.uint8(np.clip(x, 0, 1)*255)).filter(ImageFilter.GaussianBlur(s)), float)/255
    for s in (1.5, 3, 6, 12, 24):
        ga = g(al, s); m = (BA < 1) & (ga > .03); q = np.stack([g(rgb[..., k], s) for k in range(3)], -1)/np.maximum(ga, .01)[..., None]; B[m] = q[m]; BA[m] = 1
    B[BA < 1] = rgb.sum((0, 1))/al.sum(); return B
atlas = np.zeros((512, 512, 4)); rects = {}; pics = {}
for k, (x0, y0, x1, y1) in BOX.items():
    im = Image.open(f'{D}/{k}.png').convert('RGBA'); pics[k] = im; w, h = x1-x0-6, y1-y0-4
    a = np.asarray(im, float)/255; p = Image.fromarray(np.uint8(np.dstack([a[..., :3]*a[..., 3:], a[..., 3]])*255)).resize((w, h), Image.BOX); a = np.asarray(p, float)/255
    c = np.zeros((y1-y0, x1-x0, 4)); c[4:, 3:-3] = np.dstack([a[..., :3]/np.maximum(a[..., 3:], .004), a[..., 3]]); c = np.clip(c, 0, 1); al = np.clip(c[..., 3]*1.15, 0, 1); al[:2] = al[:, 0] = al[:, -1] = 0
    atlas[y0:y1, x0:x1] = np.dstack([bleed(c), al]); rects[k] = [(x0+3)/512, 1-y1/512, (x1-3)/512, 1-(y0+4)/512]
lum = atlas[..., :3].max(-1, keepdims=True); atlas[..., :3] = np.clip(atlas[..., :3]*np.clip((lum-.5)*1.25+.40, .05, 1)/np.maximum(lum, .02), 0, 1)    # a bit darker, more contrast: matches the near trees at a distance
q = np.uint8(atlas*255); q[..., :3] = q[..., :3]//6*6; q[..., 3] = np.minimum(255, np.round(q[..., 3]/17)*17); Image.fromarray(q).save(OUT+'/treefar.png', optimize=True); json.dump(rects, open(OUT+'/treefar.json', 'w'))
# the tree line: 40 m of treetops, 28 m tall, seamless left-right, in its final colours (drawn without light, as in the game)
W, H, K = 512, 256, 2; R = random.Random(11); im = Image.new('RGBA', (W*K, H*K), (0, 0, 0, 0)); pxm = W*K/40; back = np.array([58, 88, 70])
for lay, (n, lift, dim) in enumerate(((19, 13.5, .55), (21, 8, .75), (23, 2.5, .95), (20, -5, 1.0))):
    for i in range(n):
        k = R.choice(['pine-a', 'pine-b', 'pine-tall', 'pine-slim', 'spruce', 'spruce', 'pine-a']); w, h = size[k]; s = R.uniform(.62, 1.08)*13.5/h; p = pics[k].resize((int(w*s*pxm*1.05), int(h*s*pxm)), Image.BOX); a = np.asarray(p, float)
        t = np.array(R.choice([(56, 92, 60), (50, 84, 56), (64, 98, 62), (44, 76, 52)]))*R.uniform(.88, 1.1)/195; rgb = a[..., :3]*t*dim+back*(1-dim)*.9
        rgb *= (.72+.38*np.linspace(1, 0, a.shape[0]))[:, None, None]; p = Image.fromarray(np.uint8(np.clip(np.dstack([rgb, np.where(a[..., 3] > 90, 255, 0)]), 0, 255)))
        x = int((i+R.uniform(-.35, .35))/n*W*K); y = int(H*K-(lift*pxm*28/28*(H*K/28)/pxm)-p.height*(H*K/28)/pxm); p = p.resize((p.width, int(p.height*(H*K/28)/pxm)), Image.NEAREST)
        for dx in (-W*K, 0, W*K): im.alpha_composite(p, (max(0, x+dx-p.width//2), max(0, y)), (max(0, -(x+dx-p.width//2)), max(0, -y))) if -p.width//2 < x+dx < W*K+p.width//2 else None
    a = np.asarray(im).copy()                       # solid below each row of tops
    row = int(H*K-(lift+4.5)*(H*K/28)); f = a[max(0, row):]; m = f[..., 3] < 200; f[m] = (*(back*(.50+.1*lay)).astype(int), 255); im = Image.fromarray(a)
a = np.asarray(im, float)/255; p = Image.fromarray(np.uint8(np.dstack([a[..., :3]*a[..., 3:], a[..., 3]])*255)).resize((W, H), Image.BOX); a = np.asarray(p, float)/255; a = np.dstack([a[..., :3]/np.maximum(a[..., 3:], .004), a[..., 3]]); a = np.clip(a, 0, 1)
a = np.dstack([bleed(a), a[..., 3]]); a[:4, :, 3] = 0; a = np.uint8(a*255); a[..., :3] = a[..., :3]//4*4; Image.fromarray(a).save(OUT+'/treeline.png', optimize=True)
