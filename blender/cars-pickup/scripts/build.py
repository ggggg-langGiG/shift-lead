"""Loads parts.npy into Blender: materials (with mud and scrapes), wheels, lettering."""
import numpy as np, scene as K, bpy, os, pickup_shape as S
from kit import rot, fnorm, step
def link(m, muddy=1., scrape=False):
    """a layer of dried mud over a plain material, driven by the point value 'mud' broken up with noise"""
    t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; L = t.links.new; I = p.inputs
    def math(op, a, b=0., c=0.):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    pos = N('ShaderNodeTexCoord').outputs['Object']; at = N('ShaderNodeAttribute'); at.attribute_name = 'mud'
    def noise(s, d=5, r=.6): n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r; L(pos, n.inputs[0]); return n.outputs[0]
    n1, n2 = noise(7), noise(55, 4, .7); k = math('MULTIPLY_ADD', at.outputs['Fac'], 1.0, math('MULTIPLY_ADD', n1, .75, math('MULTIPLY_ADD', n2, .9, -.86)))
    r = N('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs['From Min'].default_value = .40; r.inputs['From Max'].default_value = .78; L(k, r.inputs['Value']); solid = r.outputs[0]
    film = math('MINIMUM', math('MULTIPLY', at.outputs['Fac'], math('MULTIPLY_ADD', n1, .55, .10)), .45); fac = math('MULTIPLY', math('MAXIMUM', solid, film), muddy)
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(fac, mx.inputs[0]); base = I['Base Color'].default_value[:]; mx.inputs[6].default_value = base; c = N('ShaderNodeMix'); c.data_type = 'RGBA'; c.inputs[6].default_value = (.115, .078, .048, 1); c.inputs[7].default_value = (.235, .170, .112, 1); L(n2, c.inputs[0]); L(c.outputs[2], mx.inputs[7])
    mr = math('MAXIMUM', math('MULTIPLY', fac, .92), I['Roughness'].default_value); L(math('MULTIPLY', math('SUBTRACT', 1., fac), I['Coat Weight'].default_value), I['Coat Weight']); L(math('MULTIPLY', math('SUBTRACT', 1., fac), I['Metallic'].default_value), I['Metallic']); col = mx.outputs[2]
    if scrape:
        a2 = N('ShaderNodeAttribute'); a2.attribute_name = 'scrape'; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (4, 14, 85); L(pos, mp.inputs[0]); ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.; ns.inputs['Detail'].default_value = 4; L(mp.outputs[0], ns.inputs[0])
        r2 = N('ShaderNodeMapRange'); r2.inputs['From Min'].default_value = .60; r2.inputs['From Max'].default_value = .68; L(math('MULTIPLY_ADD', a2.outputs['Fac'], .385, math('MULTIPLY', ns.outputs[0], .72)), r2.inputs['Value']); sf = r2.outputs[0]
        m2 = N('ShaderNodeMix'); m2.data_type = 'RGBA'; L(math('MULTIPLY', sf, .85), m2.inputs[0]); L(col, m2.inputs[6]); m2.inputs[7].default_value = (.13, .060, .032, 1); col = m2.outputs[2]; mr = math('MAXIMUM', mr, math('MULTIPLY', sf, .7))
    L(col, I['Base Color']); L(mr, I['Roughness']); return m
def mats():
    p, G = K.pmat, K.glass
    M = dict(Paint=p('Paint', (.56, .57, .565), .45, 0, 1, spec=.3), Cladding=p('Cladding', (.019, .019, .020), .58), GlossBlack=p('GlossBlack', (.007, .007, .008), .12, coat=.5), SatinSilver=p('SatinSilver', (.42, .43, .44), .34, 1), SatinDark=p('SatinDark', (.075, .078, .082), .38, .85), Chrome=p('Chrome', (.78, .79, .80), .10, 1), Steel=p('Steel', (.42, .42, .43), .34, 1), SteelBumper=p('SteelBumper', (.50, .505, .51), .25, 1), TreadPlate=p('TreadPlate', (.52, .53, .54), .33, 1),
     FrameBlack=p('FrameBlack', (.012, .012, .012), .6), Black=p('Black', (.007, .007, .007), .85), BedLiner=p('BedLiner', (.016, .016, .017), .72), CabinDark=p('CabinDark', (.026, .026, .028), .85), Seat=p('Seat', (.050, .048, .046), .65), HookRed=p('HookRed', (.42, .018, .012), .4), LampBlack=p('LampBlack', (.012, .012, .013), .3), LampWhite=p('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .9)), LampAmber=p('LampAmber', (.55, .16, .015), .35), LampRedInner=p('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=p('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .7)), LampClear=p('LampClear', (.75, .75, .76), .2, .4),
     LampReverse=p('LampReverse', (.55, .40, .40), .2, .3), MirrorGlass=p('MirrorGlass', (.85, .87, .9), .02, 1), Glass=G('Glass', (.50, .55, .53)), LampGlass=G('LampGlass', (.96, .97, .98)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)), LampAmberLens=p('LampAmberLens', (.62, .17, .012), .15, coat=1), PlateF=p('Plate', (.86, .87, .88), .35), PlateR=p('Plate', (.86, .87, .88), .35),
     Tyre=p('Tyre', (.021, .021, .0215), .80), RimFace=p('RimFace', (.36, .37, .385), .30, 1), RimDark=p('RimDark', (.022, .023, .025), .4, .5), Disc=p('Disc', (.42, .42, .43), .32, 1), Caliper=p('Caliper', (.16, .165, .17), .4, .5), Ink=p('Ink', (.02, .05, .16), .5), Decal=p('Decal', (.03, .032, .036), .45))
    for k in ('Paint', 'Cladding', 'SteelBumper', 'Tyre', 'RimFace', 'RimDark', 'Black', 'FrameBlack', 'SatinDark', 'Steel', 'GlossBlack'): link(M[k], .8 if k != 'GlossBlack' else .5, k == 'SteelBumper')
    return M
def mudat(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; m = .66 * np.clip((.93 - y) / .46, 0, 1)**1.15
    for zc in (S.ZF, S.ZR):
        d = zc - .40 - z; m = np.maximum(m, .80 * step(-.10, .10, d) * np.exp(-np.maximum(d - .05, 0) / .50) * np.clip((1.02 - .28 * np.clip(d, 0, 1) - y) / .34, 0, 1))      # thrown up behind each wheel
        q = np.hypot(z - zc, y - S.YW); m = np.maximum(m, .62 * np.exp(-np.maximum(q - S.RA, 0) / .055))
    m *= step(.45, .75, x) * .75 + .25; b = (z < -2.45); m[b] = np.maximum(m[b], .50 * np.clip((.98 - y[b]) / .45, 0, 1)); f = z > 2.0; m[f] *= .72; return m
def scrat(P): d = P - np.array([.86, .60, -2.70]); return np.exp(-((d[:, 0] / .17)**2 + (d[:, 1] / .13)**2 + (d[:, 2] / .20)**2))
def attr(o, name, v): a = o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', v.astype('f'))
def clean(P, T, N):
    """no collapsed or doubled triangles (Blender crashes on them when it sets normals)"""
    k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T = T[k]; _, i = np.unique(np.sort(T, 1), axis=0, return_index=True); T = T[np.sort(i)]
    u = np.unique(T); m = np.full(len(P), -1); m[u] = np.arange(len(u)); return P[u], m[T], N[u]
def group(M, name, mat, items, mud=None):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    P, T, N = clean(np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns)); o = K.add(name, P, T, M[mat], N); attr(o, 'mud', mudat(P) if mud is None else mud(P)); 
    if mat == 'SteelBumper': attr(o, 'scrape', scrat(P))
    return o
def text(M, t, size, at, rz=0, tilt=0, mat='Ink', shear=0, ext=.0008):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = ext; c.shear = shear; c.resolution_u = 4; o = bpy.data.objects.new('Lettering', c); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); o.rotation_euler = (1.5708 - tilt, 0, rz); c.materials.append(M[mat]); return o
def load(wheels=True):
    M = mats(); d = {}; out = {}
    for g, m, P, T, N in np.load('parts.npy', allow_pickle=True): d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
    for (g, m), v in d.items(): out[(g, m)] = group(M, f'{g}_{m}', m, v)
    text(M, 'WK 7315', .074, [0, .598, 2.4320 + .0132 - .0132 + .0165]); text(M, 'RIVER COUNTY', .017, [0, .660, 2.4485]); text(M, 'WK 7315', .074, [0, .582, -2.7235], np.pi); text(M, 'RIVER COUNTY', .017, [0, .636, -2.7235], np.pi)
    if not wheels: return M, out
    W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True)
    for tag, zc, sx in (('FL', S.ZF, 1), ('FR', S.ZF, -1), ('RL', S.ZR, 1), ('RR', S.ZR, -1)):
        w = {}; R = rot('x', .35 + zc + sx * .5)
        for m, P, T, N in W:
            P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
            if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
            w.setdefault(m, []).append((P + [S.XW * sx, .376, zc], T, N))
        def wm(P, zc=zc): r = np.hypot(P[:, 1] - .376, P[:, 2] - zc); return np.where(r > .23, .26 + .30 * np.exp(-((r - .335) / .05)**2), .20 + .22 * step(.10, .21, r))
        for m, v in w.items(): out[('wheel_' + tag, m)] = group(M, f'wheel_{tag}_{m}', m, v, wm)
        P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]; group(M, f'caliper_{tag}', 'Caliper', [(P + [S.XW * sx, .376, zc], T, fnorm(P, T))])
    return M, out
def studio():
    K.asphalt(); K.stall(); K.sky(); K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
CAM = dict(front=((5.15, 1.55, 7.35), (.05, .86, .12), 62), side=((12.6, 1.25, -.13), (0, .88, -.13), 76), rear=((5.0, 2.05, -7.1), (.05, .82, -.35), 61), close=((3.4, 1.12, 4.1), (.76, .70, 1.86), 88), nose=((0, 1.1, 9), (0, .85, 0), 85), tail=((0, 1.5, -9), (0, .85, 0), 85), top=((3.6, 5.2, -5.6), (0, .8, -.6), 62), bedc=((1.9, 2.4, -4.3), (0, 1.0, -1.6), 62), bump=((2.0, .95, -4.6), (.62, .66, -2.6), 95), mirror=((3.4, 1.6, 2.9), (.8, 1.25, .6), 80), wheel=((3.2, .5, 2.4), (.85, .38, 1.47), 110), gap=((4.6, 1.3, -1.6), (.8, 1.0, -1.1), 110), lamp=((1.6, 1.2, 4.6), (.5, .86, 2.3), 105))
