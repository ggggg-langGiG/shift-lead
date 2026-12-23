import sys; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy, sport_shape as S
from kit import rot, normals
K.reset(); K.asphalt(); K.stall(); K.sky()
G = K.glass
M = dict(Paint=K.pmat('Paint', (.66, .345, .003), .32, .12, 1, spec=.5), Cladding=K.pmat('Cladding', (.017, .017, .018), .55), GlossBlack=K.pmat('GlossBlack', (.006, .006, .007), .12, coat=.5), SatinSilver=K.pmat('SatinSilver', (.42, .43, .44), .34, 1), SatinDark=K.pmat('SatinDark', (.10, .105, .11), .35, .9), Chrome=K.pmat('Chrome', (.80, .81, .82), .09, 1), Steel=K.pmat('Steel', (.5, .5, .51), .3, 1),
 Black=K.pmat('Black', (.007, .007, .007), .8), CabinDark=K.pmat('CabinDark', (.022, .022, .024), .85), Seat=K.pmat('Seat', (.25, .105, .040), .5), LampBlack=K.pmat('LampBlack', (.012, .012, .013), .3), LampWhite=K.pmat('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .9)), LampRedInner=K.pmat('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=K.pmat('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .7)), LampClear=K.pmat('LampClear', (.75, .75, .76), .2, .4),
 MirrorGlass=K.pmat('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.55, .60, .59)), GlassDark=G('GlassDark', (.10, .105, .11)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)),
 Tyre=K.pmat('Tyre', (.018, .018, .0185), .78), RimFace=K.pmat('RimFace', (.55, .56, .58), .24, 1), RimDark=K.pmat('RimDark', (.03, .031, .034), .35, .6), Disc=K.pmat('Disc', (.42, .42, .43), .32, 1), Caliper=K.pmat('Caliper', (.42, .012, .010), .3, .0, .6))
def plate(name, txt, small):
    m = K.pmat(name, (.86, .87, .88), .35); return m
M['PlateF'] = M['PlateR'] = plate('Plate', 'WKND 7', '')
def group(key, items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    return K.add(f'{key[0]}_{key[1]}', np.concatenate(Ps), np.concatenate(Ts), M[key[1]], np.concatenate(Ns))
d = {}
for g, m, P, T, N in np.load('parts0.npy', allow_pickle=True): d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
for k, v in d.items(): group(k, v)
W = np.load('wheel0.npy', allow_pickle=True); cal = np.load('caliper0.npy', allow_pickle=True); XF, XB = .757, .780
steer = 0.
for zc in (S.ZF, S.ZR):
    XW = XF if zc > 0 else XB
    for sx in (1, -1):
        w = {}; a = .35 + zc + sx * .5; R = rot('x', a)
        for m, P, T, N, _ in W:
            P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
            if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
            w.setdefault((f'wheel{zc}{sx}', m), []).append((P + [XW * sx, S.YW, zc], T, N))
        for k, v in w.items(): group(k, v)
        from kit import fnorm
        P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group((f'cal{zc}{sx}', 'Caliper'), [(P + [XW * sx, S.YW, zc], T, fnorm(P, T))])
# plate lettering (made-up number)
def text(t, size, at, back, tilt=0, mat=None):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt * (1 if back else 1), 0, 3.14159 if back else 0); c.materials.append(mat or K.pmat('Ink', (.02, .05, .16), .5))
pf = [p for p in np.load('parts0.npy', allow_pickle=True) if p[1] in ('PlateF', 'PlateR')]
for p in pf:
    P = np.asarray(p[2], float); f = p[1] == 'PlateF'; c = P.mean(0); Zs = P[:, 2]
    if f: text('WKND 7', .070, c + [0, -.008, .0022], 0); text('WATER WORKS', .018, c + [0, .056, .0022], 0)
    else:
        t = P[P[:, 1] > c[1] + .06][:, 2].mean() - P[P[:, 1] < c[1] - .06][:, 2].mean(); ti = np.arctan2(t, .15); nn = np.array([0, np.sin(ti), -np.cos(ti)]); uu = np.array([0, np.cos(ti), np.sin(ti)])
        text('WKND 7', .070, c + nn * .0022 - uu * .008, 1, ti); text('WATER WORKS', .018, c + nn * .0022 + uu * .056, 1, ti)
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7)
K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84)); import cams; K.CAM.update(cams.C)
w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for v in sys.argv[2:]: K.shot(__import__('os').path.abspath(f'p_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.38)
