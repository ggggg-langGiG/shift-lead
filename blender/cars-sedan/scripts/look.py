"""Materials of the detailed car, plate lettering, assembly from parts.npy"""
import numpy as np, scene as K, bpy, sedan_shape as S
from kit import rot, fnorm
XW = .737; NUM, SMALL = 'KD 7315', 'WATER WORKS'
def dusty(m, y0, y1, amount, col=(.27, .245, .21)):
    """road dust: fades out upward from y1 to y0, blotchy; heavier low down"""
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; L = t.links.new
    g = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Object'], s.inputs[0]); r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHERSTEP'; r.inputs[1].default_value = y1; r.inputs[2].default_value = y0; r.inputs[3].default_value = amount; r.inputs[4].default_value = 0
    a = N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 5; a.inputs['Detail'].default_value = 7; a.inputs['Roughness'].default_value = .65; L(g.outputs['Object'], a.inputs[0]); b = N('ShaderNodeMapRange'); b.inputs[1].default_value = .3; b.inputs[2].default_value = .7; b.inputs[3].default_value = .25; b.inputs[4].default_value = 1; L(a.outputs[0], b.inputs[0])
    L(s.outputs[2], r.inputs[0]); q = N('ShaderNodeMath'); q.operation = 'MULTIPLY'; L(r.outputs[0], q.inputs[0]); L(b.outputs[0], q.inputs[1]); q.name = 'DUST'
    base = tuple(p.inputs['Base Color'].default_value)[:3]; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*base, 1); mx.inputs[7].default_value = (*col, 1); L(q.outputs[0], mx.inputs[0]); L(mx.outputs[2], p.inputs['Base Color'])
    for k, v in (('Roughness', .9), ('Metallic', 0), ('Coat Weight', 0)):
        f = N('ShaderNodeMapRange'); f.inputs[3].default_value = p.inputs[k].default_value; f.inputs[4].default_value = v; L(q.outputs[0], f.inputs[0]); L(f.outputs[0], p.inputs[k])
    return m
def materials():
    G, p = K.glass, K.pmat
    M = dict(Paint=dusty(p('Paint', (.166, .201, .241), .36, .76, 1, spec=.4), .48, .13, .95), Cladding=dusty(p('Cladding', (.018, .018, .019), .58), .34, .15, .4), GlossBlack=p('GlossBlack', (.006, .006, .007), .14, coat=.5), SatinSilver=p('SatinSilver', (.42, .43, .44), .34, 1), SatinDark=p('SatinDark', (.10, .105, .11), .35, .9), Chrome=p('Chrome', (.78, .79, .80), .10, 1), Steel=p('Steel', (.5, .5, .51), .3, 1),
     Black=p('Black', (.007, .007, .007), .8), CabinDark=p('CabinDark', (.034, .034, .036), .85), Seat=p('Seat', (.13, .125, .118), .75), LampBlack=p('LampBlack', (.05, .052, .055), .3, .5), LampWhite=p('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .55)), LampAmber=p('LampAmber', (.62, .20, .02), .25), LampRedInner=p('LampRedInner', (.16, .006, .008), .25, .3), LampRedLit=p('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .5)), LampClear=p('LampClear', (.75, .75, .76), .2, .4),
     MirrorGlass=p('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.66, .71, .69)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.66, .035, .04)), Permit=p('Permit', (.80, .55, .06), .5), Plate=p('Plate', (.86, .87, .88), .35),
     Tyre=dusty(p('Tyre', (.019, .019, .0195), .80), .70, -.30, .28), RimFace=p('RimFace', (.56, .57, .59), .26, 1), RimDark=p('RimDark', (.10, .102, .106), .38, .7), Disc=p('Disc', (.42, .42, .43), .32, 1), Caliper=p('Caliper', (.20, .205, .21), .4, .5))
    M['PlateF'] = M['PlateR'] = M['Plate']; return M
def text(t, size, at, back, tilt, par):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .0008; c.resolution_u = 3; o = bpy.data.objects.new('PlateText', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt, 0, 3.14159 if back else 0); c.materials.append(K.pmat('Ink', (.02, .05, .16), .5)); o.parent = par; return o
def build():
    """body parts under 'sedan', wheels as four empties at the axles"""
    M = materials(); E = {}
    def empty(n, at=(0, 0, 0), par=None): o = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.parent = par; E[n] = o; return o
    root = empty('sedan'); d = {}
    def join(name, mat, items, par):
        n = 0; Ps, Ts, Ns = [], [], []
        for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
        return K.add(name, np.concatenate(Ps), np.concatenate(Ts), M[mat], np.concatenate(Ns), par)
    raw = np.load('parts.npy', allow_pickle=True)
    for g, m, P, T, N in raw: d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
    for (g, m), v in d.items(): join(f'{g}_{m}', m, v, root)
    W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True)
    w, done = {}, {}
    for m, P, T, N in W: w.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
    for zc, zn in ((S.ZF, 'F'), (S.ZR, 'R')):
        for sx, sn in ((1, 'L'), (-1, 'R')):
            e = empty(f'Wheel{zn}{sn}', (XW * sx, S.YW, zc), root); e.rotation_euler = (.35 + zc + sx * .5, 0, 0 if sx > 0 else np.pi)
            for m, v in w.items():                          # one mesh per material, shared by all four wheels
                if m in done: o = bpy.data.objects.new(f'Wheel{zn}{sn}_{m}', done[m]); bpy.context.scene.collection.objects.link(o); o.parent = e
                else: done[m] = join(f'Wheel{zn}{sn}_{m}', m, v, e).data
            P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; join(f'Caliper{zn}{sn}', 'Caliper', [(P + [XW * sx, S.YW, zc], T, fnorm(P, T))], root)
    for p in raw:
        if p[1] in ('PlateF', 'PlateR'):
            P = np.asarray(p[2], float); c = P.mean(0)
            if p[1] == 'PlateF': text(NUM, .076, c + [0, -.008, .0022], 0, 0, root); text(SMALL, .018, c + [0, .055, .0022], 0, 0, root)
            else:
                t = P[P[:, 1] > c[1] + .05][:, 2].mean() - P[P[:, 1] < c[1] - .05][:, 2].mean(); ti = np.arctan2(t, .145); nn = np.array([0, np.sin(ti), -np.cos(ti)]); uu = np.array([0, np.cos(ti), np.sin(ti)])
                text(NUM, .076, c + nn * .0022 - uu * .008, 1, ti, root); text(SMALL, .018, c + nn * .0022 + uu * .055, 1, ti, root)
    return root, E, M
