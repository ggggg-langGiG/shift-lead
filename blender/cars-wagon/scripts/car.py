"""Materials of the wagon, and putting the built parts in the scene."""
import numpy as np, bpy, scene as K, wagon_shape as S
from kit import rot, fnorm
XW = .757
MASK = {}      # material -> (dust, coat roughness) sockets, for the baked maps
def dusty(name, base, rough, metal=0, coat=0, spec=.5, roof=False, top=.46, amt=.85):
    """a plain material with road dust low down (and a tired clear coat on the roof)"""
    m = K.pmat(name, base, rough, metal, coat, spec=spec); t = m.node_tree; N = t.nodes.new; L = t.links.new; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    def math(op, a, b, c=None):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = op == 'MULTIPLY_ADD'
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if hasattr(v, 'links'): L(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0]); z = s.outputs[2]
    a = N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 5; a.inputs['Detail'].default_value = 7; a.inputs['Roughness'].default_value = .65; L(g.outputs['Position'], a.inputs[0])
    d = math('MULTIPLY_ADD', z, -1 / (top - .14), top / (top - .14)); d = math('MULTIPLY', d, d); n = math('MULTIPLY_ADD', a.outputs[0], 2.4, -.55); d = math('MULTIPLY', d, n); d = math('MULTIPLY_ADD', d, amt, 0)
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; L(d, mx.inputs[0]); mx.inputs[6].default_value = (*base, 1); mx.inputs[7].default_value = (.20, .165, .125, 1); L(mx.outputs[2], p.inputs['Base Color'])
    L(math('MULTIPLY_ADD', d, .85 - rough, rough), p.inputs['Roughness'])
    if coat:
        L(math('MULTIPLY', math('MULTIPLY_ADD', d, -1.25, 1.), coat), p.inputs['Coat Weight'])
        if roof:
            q = N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'], q.inputs[0]); up = math('MULTIPLY_ADD', q.outputs[2], 2.2, -1.2); hi = math('MULTIPLY_ADD', z, 5., -6.2); r = math('MULTIPLY', up, hi)
            b = N('ShaderNodeTexNoise'); b.inputs['Scale'].default_value = 2.6; b.inputs['Detail'].default_value = 5; L(g.outputs['Position'], b.inputs[0]); r = math('MULTIPLY', r, math('MULTIPLY_ADD', b.outputs[0], 1.5, -.05)); L(math('MULTIPLY_ADD', r, .34, .022), p.inputs['Coat Roughness'])
            r2 = N('ShaderNodeMix'); r2.data_type = 'RGBA'; L(math('MULTIPLY', r, .30), r2.inputs[0]); L(mx.outputs[2], r2.inputs[6]); r2.inputs[7].default_value = (.16, .07, .07, 1); L(r2.outputs[2], p.inputs['Base Color'])
    MASK[name] = (d, p.inputs['Coat Roughness'].links[0].from_socket if roof else None)
    return m
def mats():
    M, p, G = {}, K.pmat, K.glass
    M['Paint'] = dusty('Paint', (.062, .0018, .0062), .42, .30, 1, .15, True); M['Cladding'] = dusty('Cladding', (.030, .030, .031), .60, top=.46); M['Bumpstrip'] = p('Bumpstrip', (.060, .061, .063), .55)
    M['SatinBlack'] = p('SatinBlack', (.012, .012, .013), .38); M['GlossBlack'] = p('GlossBlack', (.006, .006, .007), .12, coat=.5); M['SatinSilver'] = p('SatinSilver', (.42, .43, .44), .36, 1); M['SatinDark'] = p('SatinDark', (.05, .052, .055), .42, .6); M['Chrome'] = p('Chrome', (.80, .81, .82), .09, 1); M['Steel'] = p('Steel', (.42, .41, .40), .35, 1)
    M['Black'] = p('Black', (.007, .007, .007), .8); M['CabinDark'] = p('CabinDark', (.045, .043, .041), .85); M['Seat'] = p('Seat', (.13, .115, .098), .85)
    M['LampBlack'] = p('LampBlack', (.10, .10, .105), .35, .7); M['LampSilver'] = p('LampSilver', (.55, .56, .57), .30, 1); M['LampChrome'] = p('LampChrome', (.88, .89, .90), .10, 1); M['LampAmber'] = p('LampAmber', (.80, .26, .02), .30, .35); M['LampRedInner'] = p('LampRedInner', (.62, .10, .09), .25, .6); M['MirrorGlass'] = p('MirrorGlass', (.85, .87, .9), .02, 1)
    M['Glass'] = G('Glass', (.60, .66, .63)); M['GlassDark'] = G('GlassDark', (.42, .47, .45)); M['LampGlass'] = G('LampGlass', (.93, .95, .96)); M['LensGlass'] = G('LensGlass', (.75, .82, .92)); M['LampRed'] = G('LampRed', (.60, .022, .025)); M['LampAmberGlass'] = G('LampAmberGlass', (.90, .38, .05))
    M['Tyre'] = dusty('Tyre', (.018, .018, .0185), .78, top=.62, amt=.13); M['RimFace'] = p('RimFace', (.50, .51, .53), .27, 1); M['RimSide'] = p('RimSide', (.26, .265, .275), .4, .9); M['RimDark'] = p('RimDark', (.05, .051, .054), .45, .6); M['Disc'] = p('Disc', (.34, .33, .32), .34, 1); M['Caliper'] = p('Caliper', (.13, .13, .135), .5, .4)
    M['Plate'] = p('Plate', (.80, .81, .80), .35); M['Ink'] = p('Ink', (.02, .05, .14), .5); M['Sticker'] = p('Sticker', (.74, .62, .16), .5); M['StickerInk'] = p('StickerInk', (.03, .03, .035), .5); return M
def join(items):
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in items: Ps.append(np.asarray(P, float)); Ts.append(np.asarray(T, int) + n); Ns.append(np.asarray(N, float)); n += len(P)
    return np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns)
def group(name, mat, items, M): P, T, N = join(items); return K.add(name, P, T, M[mat], N)
def wheels():
    """{wheel name: (centre, {material: [parts round 0]})}, calipers under 'cal'"""
    W = np.load('wheel.npy', allow_pickle=True); cal = np.load('caliper.npy', allow_pickle=True); out = {}
    for zc, fr in ((S.ZF, 'F'), (S.ZR, 'R')):
        for sx, sd in ((1, 'L'), (-1, 'R')):
            w = {}; R = rot('x', .35 + zc + sx * .5)
            for m, P, T, N in W:
                P = np.asarray(P, float) @ R.T; N = np.asarray(N, float) @ R.T; T = np.asarray(T, int)
                if sx < 0: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
                w.setdefault(m, []).append((P, T, N))
            P, T = np.asarray(cal[0], float), np.asarray(cal[1], int); P = P @ rot('x', 1.5 if zc > 0 else -1.5).T * [sx, 1, 1]; T = T if sx > 0 else T[:, ::-1]
            out[f'wheel_{fr}{sd}'] = (np.array([XW * sx, S.RW, zc]), w, (P, T, fnorm(P, T)))
    return out
def load():
    M = mats(); d = {}
    for g, m, P, T, N in np.load('parts.npy', allow_pickle=True): d.setdefault((g, m), []).append((P, T, N))
    for (g, m), v in d.items(): group(f'{g}_{m}', m, v, M)
    for k, (c, w, cal) in wheels().items():
        for m, v in w.items(): group(f'{k}_{m}', m, [(P + c, T, N) for P, T, N in v], M)
        group(k + '_Caliper', 'Caliper', [(cal[0] + c, cal[1], cal[2])], M)
    return M
