"""Arm only, shaded, no renderer.  WHO=x armview.py out.png scale x|y clip:t:azimuth ...   (x = elbow to fingertips, y = hand)"""
import sys; sys.path.append('../pylib')
import rigdef as R
from rigdef import *
from PIL import Image, ImageDraw
from snapras import ras
D = np.load(SHAPE+'arm.npz'); v, f = D['v'], D['f']; w = weights(v, 'arm'); S = float(sys.argv[2]); hand = sys.argv[3] == 'y'; ims = []
H = int((27 if hand else 56)*S); W = int((24 if hand else float(__import__('os').environ.get('WD', 27)))*S)
for a in sys.argv[4:]:
    n, t, az = a.split(':'); el = 0
    if '_' in az: az, el = az.split('_')
    q = R.CLIPS[n][0](float(t)); G, T = q.fk(); hb = T['LeftHand']; tp = hb+G['LeftHand']@(HD*18); c = hb*.45+tp*.55 if hand else T['LeftForeArm']*.52+tp*.48
    m = rx(float(el))@ry(-float(az)); p = (skin(v, w, q)-c)@m.T; fn = np.cross(p[f[:,1]]-p[f[:,0]], p[f[:,2]]-p[f[:,0]]); vn = np.zeros_like(p)
    for i in range(3): np.add.at(vn, f[:,i], fn)
    vn /= np.linalg.norm(vn,axis=1,keepdims=True)+1e-12; nn = vn[f].mean(1); s = np.where(fn[:,2] < 0, .2, np.clip(.22+.85*np.clip(nn@nrm([-.6,.45,.55]),0,1)+.12*nn[:,0], .1, 1.1))
    Z = np.full((H,W), -1e9); I = np.full((H,W,3), 60.); ras(np.c_[p[:,0]*S+W/2, H/2-p[:,1]*S, p[:,2]], f, s, np.array([214.,170,148]), Z, I)
    im = Image.fromarray(np.clip(I,0,255).astype(np.uint8)); ImageDraw.Draw(im).text((5,5), a, fill=(255,255,255)); ims.append(im)
o = Image.new('RGB', (W*len(ims), H))
for i, im in enumerate(ims): o.paste(im, (i*W, 0))
o.save(sys.argv[1])
