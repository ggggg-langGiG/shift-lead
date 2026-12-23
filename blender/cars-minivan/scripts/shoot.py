import sys; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy, van_shape as S
from kit import rot, normals
K.reset(); K.asphalt(); K.stall(); K.sky()
G = K.glass
M = dict(Paint=K.pmat('Paint', (.52, .415, .29), .33, .75, 1), Cladding=K.pmat('Cladding', (.017, .017, .018), .55), GlossBlack=K.pmat('GlossBlack', (.006, .006, .007), .12, coat=.5), SatinSilver=K.pmat('SatinSilver', (.42, .43, .44), .34, 1), SatinDark=K.pmat('SatinDark', (.10, .105, .11), .35, .9), Chrome=K.pmat('Chrome', (.80, .81, .82), .09, 1), Steel=K.pmat('Steel', (.5, .5, .51), .3, 1),
 Black=K.pmat('Black', (.007, .007, .007), .8), CabinDark=K.pmat('CabinDark', (.022, .022, .024), .85), Seat=K.pmat('Seat', (.30, .265, .22), .75), LampBlack=K.pmat('LampBlack', (.012, .012, .013), .3), LampWhite=K.pmat('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .7)), LampRedInner=K.pmat('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=K.pmat('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .7)), LampClear=K.pmat('LampClear', (.75, .75, .76), .2, .4),
 MirrorGlass=K.pmat('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.84, .88, .87)), GlassDark=G('GlassDark', (.60, .63, .63)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)),
 Shade=K.pmat('Shade', (.10, .34, .40), .8), ShadeTrim=K.pmat('ShadeTrim', (.75, .66, .30), .6), ChildSeat=K.pmat('ChildSeat', (.10, .16, .30), .7), ChildPad=K.pmat('ChildPad', (.42, .42, .42), .85), DecalWhite=K.pmat('DecalWhite', (.82, .82, .80), .45), Amber=K.pmat('Amber', (.60, .20, .02), .3),
 Tyre=K.pmat('Tyre', (.018, .018, .0185), .78), RimFace=K.pmat('RimFace', (.55, .56, .58), .24, 1), RimDark=K.pmat('RimDark', (.03, .031, .034), .35, .6), Disc=K.pmat('Disc', (.42, .42, .43), .32, 1), Caliper=K.pmat('Caliper', (.16, .165, .17), .4, .5))
def dust(m, y0, y1, amt, col=(.30, .25, .19)):
    """dry road dust: thick at the bottom, gone at y1, blotchy"""
    t = m.node_tree; N = t.nodes.new; L = t.links.new; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0])
    r = N('ShaderNodeMapRange'); r.inputs[1].default_value = y1; r.inputs[2].default_value = y0; L(s.outputs[2], r.inputs[0]); q = N('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 6; q.inputs['Detail'].default_value = 7; L(g.outputs['Position'], q.inputs[0])
    a = N('ShaderNodeMath'); a.operation = 'POWER'; a.inputs[1].default_value = 1.8; L(r.outputs[0], a.inputs[0]); b = N('ShaderNodeMath'); b.operation = 'MULTIPLY'; L(a.outputs[0], b.inputs[0]); L(q.outputs[0], b.inputs[1]); c = N('ShaderNodeMath'); c.operation = 'MULTIPLY'; c.inputs[1].default_value = 2 * amt; c.use_clamp = True; L(b.outputs[0], c.inputs[0])
    for name, v in (('Base Color', (*col, 1)), ('Roughness', .9), ('Metallic', 0.), ('Coat Weight', 0.)):
        i = p.inputs[name]; x = N('ShaderNodeMix'); x.data_type = 'RGBA' if name == 'Base Color' else 'FLOAT'; k = 6 if name == 'Base Color' else 2; x.inputs[k].default_value = i.default_value; x.inputs[k + 1].default_value = v; L(c.outputs[0], x.inputs[0]); L(x.outputs[2 if name == 'Base Color' else 0], i)
dust(M['Paint'], .28, .68, .5); dust(M['Cladding'], .10, .50, .28); dust(M['Tyre'], -.1, .75, .20); dust(M['RimFace'], .0, .8, .25)
def plate(name, txt, small):
    m = K.pmat(name, (.86, .87, .88), .35); return m
M['PlateF'] = M['PlateR'] = plate('Plate', 'KJ 7316', '')
def group(key, items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    return K.add(f'{key[0]}_{key[1]}', np.concatenate(Ps), np.concatenate(Ts), M[key[1]], np.concatenate(Ns))
d = {}
for g, m, P, T, N in np.load('parts.npy', allow_pickle=True): d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
for k, v in d.items(): group(k, v)
W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True); XW = .782
steer = 0.
for zc in (S.ZF, S.ZR):
    for sx in (1, -1):
        w = {}; a = .35 + zc + sx * .5; R = rot('x', a)
        for m, P, T, N in W:
            P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
            if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
            w.setdefault((f'wheel{zc}{sx}', m), []).append((P + [XW * sx, S.RW, zc], T, N))
        for k, v in w.items(): group(k, v)
        from kit import fnorm
        P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group((f'cal{zc}{sx}', 'Caliper'), [(P + [XW * sx, S.RW, zc], T, fnorm(P, T))])
# plate lettering (made-up number)
def text(t, size, at, back, tilt=0, mat=None):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt * (1 if back else 1), 0, 3.14159 if back else 0); c.materials.append(mat or K.pmat('Ink', (.02, .05, .16), .5))
pf = [p for p in np.load('parts.npy', allow_pickle=True) if p[1] in ('PlateF', 'PlateR')]
for p in pf:
    P = np.asarray(p[2], float); f = p[1] == 'PlateF'; c = P.mean(0); Zs = P[:, 2]
    if f: text('KJ 7316', .078, c + [0, -.008, .0022], 0); text('WATER WORKS', .018, c + [0, .056, .0022], 0)
    else:
        t = P[P[:, 1] > c[1] + .06][:, 2].mean() - P[P[:, 1] < c[1] - .06][:, 2].mean(); ti = np.arctan2(t, .15); nn = np.array([0, np.sin(ti), -np.cos(ti)]); uu = np.array([0, np.cos(ti), np.sin(ti)])
        text('KJ 7316', .078, c + nn * .0022 - uu * .008, 1, ti); text('WATER WORKS', .018, c + nn * .0022 + uu * .056, 1, ti)
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7)
K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84)); K.CAM.update(corner=((3.4, .9, 1.9), (.9, .50, .85), 120), cornerr=((3.4, .9, -.2), (.9, .55, -.85), 120), quarter=((4.6, 1.5, -3.2), (.6, 1.3, -1.6), 110), lamp=((2.2, 1.15, 4.4), (.68, .83, 2.05), 125), plates=((.6, .9, 6), (0, .7, 2.2), 125), platesr=((.6, .9, -6), (0, .8, -2.2), 125), wheel=((3.1, .72, 3.6), (.80, .56, 1.75), 85), mirror=((3.2, 1.5, 3.0), (.8, 1.05, .6), 85), tailc=((2.0, 1.1, -5.0), (.45, .85, -2.2), 85), glass=((2.5, 2.2, 5), (0, 1.1, .9), 80))
K.CAM.update(nosec=((1.6, 1.0, 5), (.35, .66, 2.0), 105), door=((4.5, 1.3, .6), (.9, .85, -.3), 80), qtr=((4.4, 1.6, -2.6), (.7, 1.25, -1.2), 75), interior=((3.4, 1.75, 1.6), (.3, 1.05, -.45), 75), cat=((-.5, 1.4, -4.6), (-.42, 1.2, -2.2), 130), ding=((3.6, 1.0, .5), (.9, .75, -.6), 110), dash=((2.6, 1.9, 4), (.2, 1.1, .6), 90))
w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for v in sys.argv[2:]: K.shot(f'//../p_{v}.jpg' if 0 else __import__('os').path.abspath(f'p_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.6)
