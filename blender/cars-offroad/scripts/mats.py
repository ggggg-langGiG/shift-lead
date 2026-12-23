"""Materials of the off-roader, with dried mud that thins out with height and fans out behind the wheels."""
import bpy, scene as K, offroad_shape as S
def mud(m, amount=1., top=.98, wheel=None):
    """mix dried mud into a material's colour, roughness and coat. wheel=(y, r) for things that turn: mud by radius"""
    t = m.node_tree; N = t.nodes.new; L = t.links.new; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    def mt(op, a, b=0., c=0., cl=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = cl
        for i, v in enumerate((a, b, c)):
            if i >= len(n.inputs): break
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'], s.inputs[0]); x, yb, z = s.outputs; y = z; zz = mt('MULTIPLY', yb, -1.)
    def noise(sc, det=6., rough=.6, st=None):
        n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rough; v = g.outputs['Position']
        if st: mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; L(v, mp.inputs[0]); v = mp.outputs[0]
        L(v, n.inputs[0]); return n.outputs[0]
    big, fine, spk = noise(3.2), noise(26., 5., .65), noise(75., 3., .55)
    h = mt('DIVIDE', mt('SUBTRACT', top, y), top - .40, cl=True); h = mt('POWER', h, 1.7)                      # more toward the ground
    sp = None                                                                                      # thrown up behind each wheel
    for zc in (S.ZF, S.ZR):
        a = mt('DIVIDE', mt('SUBTRACT', zz, zc - .52), .30); b = mt('DIVIDE', mt('SUBTRACT', y, .56), .26); e = mt('SUBTRACT', 1., mt('SQRT', mt('ADD', mt('MULTIPLY', a, a), mt('MULTIPLY', b, b))), cl=True); sp = e if sp is None else mt('MAXIMUM', sp, e)
    lev = mt('ADD', mt('MULTIPLY', h, .80), mt('MULTIPLY', sp, .55)); v = mt('ADD', mt('MULTIPLY', big, .55), mt('MULTIPLY', fine, .45))
    k = mt('MULTIPLY', mt('SUBTRACT', mt('ADD', lev, mt('MULTIPLY', mt('SUBTRACT', v, .5), 1.5)), .36), 2.6, cl=True)      # caked patches
    film = mt('MULTIPLY', mt('ADD', lev, .02), mt('ADD', .30, mt('MULTIPLY', fine, .55)), cl=True)                        # thin dust film
    dots = mt('MULTIPLY', mt('SUBTRACT', mt('ADD', spk, mt('MULTIPLY', lev, .26)), .735), 14., cl=True)
    k = mt('MULTIPLY', mt('MAXIMUM', mt('MULTIPLY', k, .82), mt('MAXIMUM', film, mt('MULTIPLY', dots, .75))), amount, cl=True)
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[0].color = (.105, .072, .042, 1); r.color_ramp.elements[1].position = .7; r.color_ramp.elements[1].color = (.215, .160, .102, 1); L(v, r.inputs[0])
    mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; ci = [i for i in mx.inputs if i.type == 'RGBA']; ci[0].default_value = I['Base Color'].default_value; L(r.outputs[0], ci[1]); L(k, mx.inputs[0]); L([o for o in mx.outputs if o.type == 'RGBA'][0], I['Base Color'])
    L(mt('ADD', mt('MULTIPLY', I['Roughness'].default_value, mt('SUBTRACT', 1., k)), mt('MULTIPLY', k, .92)), I['Roughness'])
    for nm in ('Metallic', 'Coat Weight'):
        if I[nm].default_value > 0: L(mt('MULTIPLY', I[nm].default_value, mt('SUBTRACT', 1., k)), I[nm])
    return m
def make():
    p, G = K.pmat, K.glass
    M = dict(Paint=p('Paint', (.012, .034, .0125), .5, 0, 1, spec=.2), Cladding=p('Cladding', (.018, .018, .019), .58), Rubber=p('Rubber', (.011, .011, .011), .7), GlossBlack=p('GlossBlack', (.008, .008, .009), .2, coat=.4), SatinSilver=p('SatinSilver', (.34, .34, .34), .42, 1), SatinDark=p('SatinDark', (.075, .078, .08), .40, .8), SteelBlack=p('SteelBlack', (.020, .020, .021), .42, .25), Steel=p('Steel', (.34, .34, .34), .38, 1),
      Chrome=p('Chrome', (.80, .81, .82), .09, 1), LampChrome=p('LampChrome', (.55, .56, .57), .22, 1), Black=p('Black', (.008, .008, .008), .85), CabinDark=p('CabinDark', (.045, .043, .040), .85), Seat=p('Seat', (.20, .145, .090), .7), LampBlack=p('LampBlack', (.012, .012, .013), .32), LampWhite=p('LampWhite', (.9, .92, .95), .3, emit=(1, 1, 1, .9)), LampRedInner=p('LampRedInner', (.10, .004, .006), .25, .3), LampRedLit=p('LampRedLit', (.75, .02, .02), .3, emit=(1, .02, .02, .55)), LampClear=p('LampClear', (.75, .75, .76), .2, .4), LampAmber=p('LampAmber', (.75, .20, .015), .25, coat=.6),
      MirrorGlass=p('MirrorGlass', (.85, .87, .9), .02, 1), HookOrange=p('HookOrange', (.62, .095, .012), .42, coat=.3), BoardOrange=p('BoardOrange', (.50, .105, .015), .62), PlateF=p('Plate', (.80, .80, .78), .4), Glass=G('Glass', (.60, .66, .63)), GlassDark=G('GlassDark', (.34, .37, .355)), LampGlass=G('LampGlass', (.95, .96, .97)), LensGlass=G('LensGlass', (.75, .82, .92)), LampRed=G('LampRed', (.62, .03, .035)),
      Tyre=p('Tyre', (.019, .0185, .018), .85), RimFace=p('RimFace', (.105, .107, .110), .36, .85), RimDark=p('RimDark', (.022, .022, .024), .45, .5), Disc=p('Disc', (.36, .36, .36), .35, 1), Caliper=p('Caliper', (.13, .13, .135), .45, .5), Ink=p('Ink', (.03, .09, .045), .5)); M['PlateR'] = M['PlateF']
    for k, a, top in (('Paint', 1., .98), ('Cladding', .50, .90), ('SteelBlack', .45, .86), ('SatinSilver', 1., .9), ('Steel', .6, .9), ('Tyre', .52, .95), ('RimFace', .55, .95), ('RimDark', .7, 1.0), ('Disc', .4, 1.0), ('Black', .7, .85), ('HookOrange', .5, .95), ('PlateF', .45, .85), ('BoardOrange', .0, .9)):
        if a: mud(M[k], a, top)
    return M
