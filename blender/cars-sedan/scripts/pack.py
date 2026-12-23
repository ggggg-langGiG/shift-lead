"""t_*.npy -> sedan_color.jpg, sedan_normal.jpg, sedan_orm.jpg (game look: the bright coat of the big render is folded into roughness/metal)"""
import numpy as np; from PIL import Image, ImageFilter
import re; src = open('look.py').read()
L = lambda n: np.load(f't_{n}.npy')[::-1].astype(float)      # rows from the top
col, orm, ao, nor = L('col'), L('orm'), L('ao'), L('normal'); hit = (np.abs(nor[..., :3]).sum(-1) > .05); c = col[..., :3].copy(); r = orm[..., 1].copy(); m = orm[..., 2].copy(); lit = orm[..., 0] > .5; a = np.clip(ao[..., 0], 0, 1)
SWV = dict(Paint=((.166, .201, .241), .36, .76), Cladding=((.03, .03, .031), .6, 0), GlossBlack=((.008, .008, .009), .2, 0), SatinDark=((.04, .041, .043), .45, .3), Chrome=((.80, .81, .82), .16, .45), Black=((.010, .010, .010), .95, 0), CabinDark=((.034, .034, .036), .9, 0), Seat=((.13, .125, .118), .8, 0), Steel=((.45, .45, .46), .35, .8), RimDark=((.09, .092, .096), .45, .5), Permit=((.80, .55, .06), .5, 0), RimFace=((.56, .57, .59), .3, .8), MirrorGlass=((.55, .60, .66), .05, .9), Disc=((.34, .34, .35), .4, .7), Caliper=((.2, .2, .21), .4, .5), Tyre=((.02, .02, .021), .85, 0))
def fill(x0, y0, x1, y1, v, rr, mm): s = ~hit[y0:y1, x0:x1]; c[y0:y1, x0:x1][s] = v; r[y0:y1, x0:x1][s] = rr; m[y0:y1, x0:x1][s] = mm; a[y0:y1, x0:x1][s] = 1; hit[y0:y1, x0:x1] = True
fill(766, 0, 1024, 258, (.022, .022, .023), .7, .2)                          # the dark between the spokes, for the far versions
for i, (n, (v, rr, mm)) in enumerate(SWV.items()):
    x, y = 524 + 62 * (i % 8), 856 + 82 * (i // 8); c[y-2:y+78, x-2:x+58] = v; r[y-2:y+78, x-2:x+58] = rr; m[y-2:y+78, x-2:x+58] = mm; a[y-2:y+78, x-2:x+58] = 1; hit[y-2:y+78, x-2:x+58] = True; nor[y-2:y+78, x-2:x+58, :3] = (.5, .5, 1)
nor[~(np.abs(nor[..., :3]).sum(-1) > .05), :3] = (.5, .5, 1); c[~hit] = SWV['Paint'][0]; a[~hit] = 1; r[~hit] = .4; m[~hit] = .3
rc = np.zeros_like(hit); rc[470:640, 674:1000] = True; k = rc & (c[..., 0] > .3) & (c[..., 1] > .08); c[k] *= (.62, .10, .10)
q = np.clip((r - .36) / .54, 0, 1); painted = (r > .345) & (np.abs(m - .76 * (1 - q)) < .04) & (m > .02); r = np.where(painted, .27 + q * .6, r); m = np.where(painted, .42 * (1 - q), np.minimum(m, .85))      # clean and dusty paint alike
a2 = np.where(lit, 1, .30 + .70 * np.clip(a * 1.08, 0, 1)); c = c * a2[..., None]; c[lit] = np.minimum(c[lit] * 1.15, 1)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9)**(1 / 2.4) - .055)
im = lambda x, f, q, s=None: (lambda i: (i.resize((s, s), Image.LANCZOS) if s else i).save(f, quality=q, subsampling=0))(Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype('u1')))
im(srgb(c), 'sedan_color.jpg', 90); im(nor[..., :3], 'sedan_normal.jpg', 90); im(np.stack([a, r, m], -1), 'sedan_orm.jpg', 85, 512)
Image.fromarray((np.clip(np.concatenate([srgb(c), nor[..., :3]], 1), 0, 1) * 255).astype('u1')).resize((1600, 800)).save('atlas.jpg', quality=85)
