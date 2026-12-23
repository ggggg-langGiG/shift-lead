"""pictures: oshoot.py 600x380x16 front side ..."""
import sys, os; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy, offroad_shape as S, mats
from kit import rot, fnorm
K.reset(); K.asphalt(); K.stall(); K.sky(); M = mats.make()
def group(key, items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    return K.add(f'{key[0]}_{key[1]}', np.concatenate(Ps), np.concatenate(Ts), M[key[1]], np.concatenate(Ns))
A = lambda P, T, N: (np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)); parts = np.load('../w/parts.npy', allow_pickle=True); d = {}
for g, m, P, T, N, _ in parts:
    if np.abs(np.asarray(P, float)).max() > 3 or not np.isfinite(np.asarray(P, float)).all(): print('BAD', g, m, len(P)); continue
    d.setdefault((g, m), []).append(A(P, T, N))
for k, v in d.items(): group(k, v)
W = [(m, *A(P, T, N)) for m, P, T, N in np.load('../w/wheel.npy', allow_pickle=True)]; cal = np.load('../w/caliper.npy', allow_pickle=True)
XW = .785
def wheel(name, R, t, s=1):
    w = {}
    for m, P, T, N in W:
        P, N = P @ rot('x', .7 * len(name) + t[2] * 2).T, N @ rot('x', .7 * len(name) + t[2] * 2).T
        if s < 0: P, N, T = P * [-1, 1, 1], N * [-1, 1, 1], T[:, ::-1]
        w.setdefault((name, m), []).append((P @ R.T + t, T, N @ R.T))
    for k, v in w.items(): group(k, v)
for zc, a in ((S.ZF, 'F'), (S.ZR, 'R')):
    for sx, b in ((1, 'L'), (-1, 'R')):
        wheel('Wheel' + a + b, np.eye(3), np.array([XW * sx, S.YW, zc]), sx); P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group(('cal' + a + b, 'Caliper'), [(P + [XW * sx, S.YW, zc], T, fnorm(P, T))])
wheel('Spare', rot('y', np.pi / 2), np.array([0, 1.045, -2.010]))
def text(t, size, at, back, tilt=0):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708, 0, 3.14159 if back else 0); c.materials.append(M['Ink'])
for y, z, b in ((.602, 2.022, 0), (.564, -2.012, 1)): text('MUD 318', .066, (0, y - .008, z), b); text('WATER WORKS', .018, (0, y + .056, z), b)
if __name__ == '__main__':
    K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
    K.CAM.update(front=((4.6, 1.5, 6.5), (.03, .88, .12), 62), side=((11.5, 1.25, .1), (0, .93, -.03), 86), rear=((4.6, 1.75, -6.4), (.03, .88, -.18), 62), close=((3.0, 1.12, 4.0), (.62, .72, 1.55), 78), lamp=((1.9, 1.05, 4.6), (.5, .82, 1.9), 110), roof=((2.6, 3.4, 3.4), (0, 1.6, -.3), 62), tail=((1.8, 1.4, -5.2), (.15, .95, -1.9), 72), door=((4.6, 1.6, .9), (.8, 1.0, -.05), 80), right=((-4.8, 1.7, 5.2), (0, .95, .3), 70), nose=((0, 1.15, 9), (0, .95, 0), 105))
    w, h, spp = [int(a) for a in sys.argv[1].split('x')]
    for v in sys.argv[2:]: K.shot(os.path.abspath(f'../w/p_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.6)
