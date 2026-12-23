"""Finishes the raw pictures from turf.py and rocks_sculpt.py: all five pictures 512 px.   python finish_ground.py"""
import os
import numpy as np
from PIL import Image, ImageFilter
R = os.path.dirname(os.path.abspath(__file__)); RAW, OUT = os.path.join(R, '..', 'raw'), os.path.join(R, '..', 'textures')
def blur(a, s):        # seamless blur
    n = a.shape[0]; f = np.fft.fftfreq(n)[:, None]**2+np.fft.fftfreq(n)[None]**2; return np.fft.ifft2(np.fft.fft2(a, axes=(0, 1))*np.exp(-2*np.pi**2*s*s*f)[..., None], axes=(0, 1)).real
def tile(name, out, size, mean, contrast, q):
    if not os.path.exists(f'{RAW}/{name}.png'): return
    a = np.asarray(Image.open(f'{RAW}/{name}.png').convert('RGB'), float)/255; n = a.shape[0]; low = blur(a, n/22); a = a*(.25+.75*a.mean((0, 1))/low)      # no light or dark places that would give the tile away
    a = blur(a, n/size*.38); a = np.asarray(Image.fromarray(np.uint8(np.clip(a, 0, 1)*255)).resize((size, size), Image.BOX), float)/255; m = a.mean((0, 1)); a = (a-m)*contrast*(np.array(mean)/m)**.5+mean; a = np.clip(a, .02, 1); Image.fromarray(np.uint8(a*255+.5)).save(f'{OUT}/{out}', quality=q); print(out, os.path.getsize(f'{OUT}/{out}')//1024, 'kB', a.mean((0, 1)).round(3))
tile('grass', 'grass.jpg', 512, (.385, .435, .245), 1.2, 80); tile('floor', 'forestfloor.jpg', 512, (.62, .57, .51), 1.2, 80)
C = 256; atlas = np.zeros((2*C, 2*C, 4))
for n, at in (('tall', (0, 0)), ('short', (0, 1)), ('dry', (1, 0)), ('thin', (1, 1))):
    a = np.asarray(Image.open(f'{RAW}/tuft-{n}.png').convert('RGBA'), float)/255; h, w = a.shape[:2]; pm = np.dstack([a[..., :3]*a[..., 3:], a[..., 3]]); s = C
    pm = np.dstack([np.asarray(Image.fromarray(np.float32(pm[..., k])).resize((s, s), Image.BOX)) for k in range(4)]); al = pm[..., 3]; rgb = pm[..., :3]/np.maximum(al, 1e-3)[..., None]; done = al > .25; acc = np.where(done[..., None], rgb, 0); wt = done.astype(float)
    for r in (1, 2, 4, 8, 16, 32, 64):        # colour carried past the edges, no dark rims from far away
        g = blur(np.dstack([acc, wt]), r); m = ~done & (g[..., 3] > .01); q = g[..., :3]/np.maximum(g[..., 3], 1e-3)[..., None]; acc[m] = q[m]; wt[m] = 1; done |= m
    al = np.clip(al*1.55, 0, 1); al[0] = 0; al[:, 0] = al[:, -1] = 0; atlas[at[0]*C:at[0]*C+C, at[1]*C:at[1]*C+C] = np.dstack([acc, al])
q = Image.fromarray(np.uint8(np.clip(atlas, 0, 1)*255), 'RGBA'); a = np.asarray(q).copy(); a[..., :3] = a[..., :3]//10*10+5; hard = a[..., 3]; a[..., 3] = np.round(hard/51.)*51; a[a[..., 3] == 0, :3] = a[a[..., 3] == 0, :3]//30*30+15; Image.fromarray(a).save(f'{OUT}/grassblades.png', optimize=True)
if os.path.exists(f'{OUT}/stone.png'):
    c = np.asarray(Image.open(f'{OUT}/stone.png').convert('RGB'), float); black = c.sum(2) < 4; c[black] = c[~black].mean(0); Image.fromarray(np.uint8(c)).resize((512, 512), Image.BOX).filter(ImageFilter.UnsharpMask(1, 60, 0)).save(f'{OUT}/stone.jpg', quality=88); Image.open(f'{OUT}/stone-normal.png').convert('RGB').resize((512, 512), Image.BOX).save(f'{OUT}/stone-normal.jpg', quality=86)
print({f: os.path.getsize(f'{OUT}/{f}')//1024 for f in sorted(os.listdir(OUT))})
