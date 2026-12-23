import sys; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy, hatch_shape as S
from kit import rot, normals
K.reset(); K.asphalt(); K.stall(); K.sky()
G = K.glass
M = dict(Paint=K.pmat('Paint', (.074, .078, .083), .45, 0, 1, spec=.3), Cladding=K.pmat('Cladding', (.017, .017, .018), .55), GlossBlack=K.pmat('GlossBlack', (.006, .006, .007), .12, coat=.5), SatinSilver=K.pmat('SatinSilver', (.42, .43, .44), .34, 1), SatinDark=K.pmat('SatinDark', (.10, .105, .11), .35, .9), Chrome=K.pmat('Chrome', (.80, .81, .82), .09, 1), Steel=K.pmat('Steel', (.5, .5, .51), .3, 1),
 Black=K.pmat('Black', (.007, .007, .007), .8), CabinDark=K.pmat('CabinDark', (.022, .022, .024), .85), Seat=K.pmat('Seat', (.035, .034, .034), .6), LampBlack=K.pmat('LampBlack', (.012, .012, .013), .3), LampWhite=K.pmat('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .9)), LampRedInner=K.pmat('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=K.pmat('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .7)), LampClear=K.pmat('LampClear', (.75, .75, .76), .2, .4),
 MirrorGlass=K.pmat('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.62, .67, .65)), GlassDark=G('GlassDark', (.10, .105, .11)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)),
 Tyre=K.pmat('Tyre', (.018, .018, .0185), .78), RimFace=K.pmat('RimFace', (.075, .078, .084), .28, 1), RimLip=K.pmat('RimLip', (.32, .33, .345), .22, 1), SteelDark=K.pmat('SteelDark', (.30, .30, .31), .2, 1), RimDark=K.pmat('RimDark', (.018, .0185, .020), .4, .5), Disc=K.pmat('Disc', (.42, .42, .43), .32, 1), Caliper=K.pmat('Caliper', (.22, .012, .012), .35, 0))
def plate(name, txt, small):
    m = K.pmat(name, (.86, .87, .88), .35); return m
M['PlateF'] = M['PlateR'] = plate('Plate', 'HB 7316', '')
def group(key, items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    return K.add(f'{key[0]}_{key[1]}', np.concatenate(Ps), np.concatenate(Ts), M[key[1]], np.concatenate(Ns))
GLB = next((a[4:] for a in sys.argv if a.startswith('glb=')), None); LV = next((a[3:] for a in sys.argv if a.startswith('lv=')), 'hi'); sys.argv = [a for a in sys.argv if not a.startswith(('glb=', 'lv='))]
if GLB:
    bpy.ops.import_scene.gltf(filepath=__import__('os').path.abspath(GLB))
    for o in bpy.data.objects:
        if o.name.startswith(('hatchback', 'wheel_')): o.hide_render = not o.name.endswith('_' + LV)
else:
    d = {}
    for g, m, P, T, N in np.load('parts.npy', allow_pickle=True): d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
    for k, v in d.items(): group(k, v)
    W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True); XW = S.XW
    steer = 0.
    for zc in (S.ZF, S.ZR):
        for sx in (1, -1):
            w = {}; a = .35 + zc + sx * .5; R = rot('x', a)
            for m, P, T, N in W:
                P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
                if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
                w.setdefault((f'wheel{zc}{sx}', m), []).append((P + [XW * sx, S.YW, zc], T, N))
            for k, v in w.items(): group(k, v)
            from kit import fnorm
            P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group((f'cal{zc}{sx}', 'Caliper'), [(P + [XW * sx, S.YW, zc], T, fnorm(P, T))])
    # plate lettering (made-up number)
    def text(t, size, at, back, tilt=0, mat=None):
        c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt * (1 if back else 1), 0, 3.14159 if back else 0); c.materials.append(mat or K.pmat('Ink', (.02, .05, .16), .5))
    pf = [p for p in np.load('parts.npy', allow_pickle=True) if p[1] in ('PlateF', 'PlateR')]
    for p in pf:
        P = np.asarray(p[2], float); f = p[1] == 'PlateF'; c = P.mean(0); Zs = P[:, 2]
        if f: text('HB 7316', .078, c + [0, -.008, .0022], 0); text('WATER WORKS', .018, c + [0, .056, .0022], 0)
        else:
            t = P[P[:, 1] > c[1] + .06][:, 2].mean() - P[P[:, 1] < c[1] - .06][:, 2].mean(); ti = np.arctan2(t, .15); nn = np.array([0, np.sin(ti), -np.cos(ti)]); uu = np.array([0, np.cos(ti), np.sin(ti)])
            text('HB 7316', .078, c + nn * .0022 - uu * .008, 1, ti); text('WATER WORKS', .018, c + nn * .0022 + uu * .056, 1, ti)
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7)
K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84)); K.CAM.update(front=((4.25, 1.28, 5.95), (.04, .64, .18), 64), side=((11.5, 1.05, .03), (0, .68, .03), 86), rear=((4.4, 1.45, -5.95), (.04, .66, -.20), 64), corner=((3.1, .78, 3.9), (.72, .50, 1.55), 105), cornerr=((2.9, .95, -4.0), (.60, .66, -1.75), 100), lamp=((1.9, .95, 4.1), (.60, .62, 1.85), 125), wheel=((3.3, .50, 2.2), (.85, .36, 1.28), 110), mirror=((3.0, 1.35, 2.7), (.8, .92, .55), 85), glass=((2.4, 1.9, 4.6), (0, .95, .8), 80), nose=((0, .95, 8.5), (0, .68, 0), 105), tail=((0, 1.05, -8.5), (0, .70, 0), 105))
w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for v in sys.argv[2:]: K.shot(f'//../p_{v}.jpg' if 0 else __import__('os').path.abspath(f'p_{v}{"_" + LV if GLB else ""}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.6)
