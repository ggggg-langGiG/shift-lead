import sys, os; sys.path.insert(0, '.')
import numpy as np, scene as K, bpy, coupe_shape as S
from kit import rot, fnorm
K.reset(); K.asphalt(); K.stall(); K.sky()
G = K.glass; p = K.pmat
M = dict(Paint=p('Paint', (.47, .048, .002), .42, .30, 1, spec=.12), StripeBlack=p('StripeBlack', (.012, .012, .013), .50, spec=.35), SatinBlack=p('SatinBlack', (.014, .014, .015), .48), GlossBlack=p('GlossBlack', (.006, .006, .007), .12, coat=.5), SatinDark=p('SatinDark', (.10, .105, .11), .35, .9), Chrome=p('Chrome', (.60, .61, .62), .12, 1), Steel=p('Steel', (.5, .5, .51), .3, 1),
 Black=p('Black', (.007, .007, .007), .8), CabinDark=p('CabinDark', (.022, .022, .024), .85), Seat=p('Seat', (.030, .030, .031), .6), Stitch=p('Stitch', (.38, .05, .005), .6), LampBlack=p('LampBlack', (.012, .012, .013), .3), LampWhite=p('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .9)), LampRedInner=p('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=p('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .8)), LampClear=p('LampClear', (.75, .75, .76), .2, .4),
 MirrorGlass=p('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.62, .67, .65)), GlassDark=G('GlassDark', (.22, .23, .24)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)),
 Tyre=p('Tyre', (.018, .018, .0185), .78), RimFace=p('RimFace', (.050, .051, .055), .30, .85), RimEdge=p('RimEdge', (.50, .51, .53), .22, 1), RimDark=p('RimDark', (.016, .016, .018), .38, .5), Disc=p('Disc', (.42, .42, .43), .32, 1), Caliper=p('Caliper', (.47, .048, .002), .35, 0, .6))
M['PlateF'] = M['PlateR'] = p('Plate', (.86, .87, .88), .35)
def dust(m, col=(.13, .115, .10), hi=.42, amt=.40):
    """road dust that thins out upwards"""
    t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; L = t.links.new; g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0])
    r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = .14; r.inputs[2].default_value = hi; r.inputs[3].default_value = 1; r.inputs[4].default_value = 0; L(s.outputs[2], r.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 7; n.inputs['Detail'].default_value = 6; L(g.outputs['Position'], n.inputs[0]); a = N('ShaderNodeMath'); a.operation = 'MULTIPLY'; L(r.outputs[0], a.inputs[0]); L(n.outputs[0], a.inputs[1]); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = amt * 1.6; L(a.outputs[0], q.inputs[0])
    d = N('ShaderNodeBsdfPrincipled'); d.inputs['Base Color'].default_value = (*col, 1); d.inputs['Roughness'].default_value = .95; d.inputs['Specular IOR Level'].default_value = .1; mx = N('ShaderNodeMixShader'); o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); L(q.outputs[0], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(d.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
dust(M['Paint']); dust(M['SatinBlack'], hi=.30, amt=.22); dust(M['Tyre'], hi=.7, amt=.22)
def group(key, items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    return K.add(f'{key[0]}_{key[1]}', np.concatenate(Ps), np.concatenate(Ts), M[key[1]], np.concatenate(Ns))
parts = np.load(os.environ.get('PARTS', 'parts.npy'), allow_pickle=True); d = {}
for g, m, P, T, N in parts: d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
for k, v in d.items(): group(k, v)
W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True)
for i, zc in enumerate((S.ZF, S.ZR)):
    for sx in (1, -1):
        w = {}; R = rot('x', .30 + zc * .7 + sx * .5); XW = S.XW[i]
        for a, m, P, T, N in W:
            if a != i: continue
            P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
            if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
            w.setdefault((f'wheel{i}{sx}', m), []).append((P + [XW * sx, S.YW, zc], T, N))
        for k, v in w.items(): group(k, v)
        P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = (P @ rot('x', 1.5 if zc > 0 else -1.5).T + [cal[2 + i], 0, 0]) * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group((f'cal{i}{sx}', 'Caliper'), [(P + [XW * sx, S.YW, zc], T, fnorm(P, T))])
def text(t, size, at, back, tilt=0):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt, 0, 3.14159 if back else 0); c.materials.append(p('Ink', (.02, .05, .16), .5))
TXT = ('CPR 88', 'WATER WORKS')
for q in parts:
    if q[1] == 'PlateF': c = np.asarray(q[2], float).mean(0); text(TXT[0], .070, c + [0, -.007, .0022], 0); text(TXT[1], .016, c + [0, .050, .0022], 0)
    if q[1] == 'PlateR':
        P = np.asarray(q[2], float); c = P.mean(0); up = P[P[:, 1] > c[1] + .05].mean(0) - P[P[:, 1] < c[1] - .05].mean(0); ti = np.arctan2(up[2], up[1]); nn = np.array([0, np.sin(ti), -np.cos(ti)]); uu = np.array([0, np.cos(ti), np.sin(ti)])
        text(TXT[0], .070, c + nn * .0022 - uu * .007, 1, ti); text(TXT[1], .016, c + nn * .0022 + uu * .050, 1, ti)
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
CAM = dict(front=((4.4, 1.30, 6.1), (.04, .60, .22), 66), side=((11.5, 1.0, .1), (0, .62, 0), 84), rear=((4.5, 1.45, -6.1), (.04, .62, -.22), 66), nose=((0, .9, 9), (0, .6, 0), 100), tail=((0, 1., -9), (0, .6, 0), 100), top=((3.5, 6, 5), (0, .6, 0), 66), wheel=((2.9, .62, 3.55), (.76, .44, 1.62), 84),
 lamp=((1.9, .95, 4.3), (.62, .62, 1.95), 120), tailc=((1.9, 1.0, -4.8), (.5, .60, -2.0), 90), glass=((2.6, 1.9, 4.2), (.1, .92, .45), 84), quarter=((3.9, 1.3, -3.2), (.6, .85, -.9), 90), corner=((3.2, .7, .2), (.85, .5, .65), 90), rwheel=((3.6, .6, -2.6), (.85, .38, -1.15), 105))
if __name__ == '__main__':
    w, h, spp = [int(a) for a in sys.argv[1].split('x')]
    for v in sys.argv[2:]: K.shot(os.path.abspath(f'p_{v}.jpg'), *CAM[v], w=w, h=h, spp=spp, exp=.6)
