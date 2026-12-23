"""Puts the baked light parts together: offroad_hi (+ four wheel objects), offroad_mid, offroad_lo -> ../out/offroad.glb, and a picture of it."""
import sys, os; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, offroad_shape as S
from kit import unit
K.reset(); os.makedirs('../out/photos', exist_ok=True); px = {k: v.astype('f') / 255 for k, v in np.load('../w/bake.npz').items()}; Z = px['ao'].shape[0]
parts, glass = np.load('../w/lowuv.npy', allow_pickle=True); import texfix
back = px['nor'][..., 2] < .35                                               # the bake saw the back of something through an opening: make it plain dark
px['nor'][back] = (.5, .5, 1); px['col'][back] = .07; px['orm'][back] = (1, .7, 0); texfix.fix(px, parts)
ao = px['ao'][..., :1]; col = px['col'] * (.55 + .45 * ao); orm = np.concatenate([ao, px['orm'][..., 1:2], px['orm'][..., 2:3] * .45], 2)
def image(name, a, data, q=90):
    i = bpy.data.images.new(name, Z, Z, alpha=False); i.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; i.pixels.foreach_set(np.concatenate([a, np.ones((Z, Z, 1), 'f')], 2).astype('f').ravel()); p = os.path.abspath(f'../w/{name}.jpg'); i.file_format = 'JPEG'; i.filepath_raw = p; i.save(quality=q); j = bpy.data.images.load(p); j.name = name; j.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; j.pack(); j.filepath = j.filepath_raw = '//' + name + '.jpg'; return j
I = image('offroad_color', col, 0), image('offroad_normal', px['nor'], 1, 92), image('offroad_orm', orm, 1, 85)
m = bpy.data.materials.new('OffroadBody'); m.use_nodes = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new; tx = []
for i in I: n = t.nodes.new('ShaderNodeTexImage'); n.image = i; tx.append(n)
L(tx[0].outputs[0], p.inputs['Base Color']); nm = t.nodes.new('ShaderNodeNormalMap'); L(tx[1].outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal']); sp = t.nodes.new('ShaderNodeSeparateColor'); L(tx[2].outputs[0], sp.inputs[0]); L(sp.outputs[1], p.inputs['Roughness']); L(sp.outputs[2], p.inputs['Metallic']); m.use_backface_culling = True
g = bpy.data.materials.new('CarGlass'); g.use_nodes = True; q = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value = (.018, .022, .021, 1); q.inputs['Roughness'].default_value = .06; q.inputs['Alpha'].default_value = .62; g.surface_render_method = 'BLENDED'; g.use_backface_culling = True
parts, glass = np.load('../w/lowuv.npy', allow_pickle=True)
def corner(r, flip=False):
    P, T, uv, N = r['P'], r['T'].reshape(-1, 3), r['uv'].reshape(-1, 3, 2), r['N'].reshape(-1, 3, 3)
    if flip: P, T, uv, N = P * [-1, 1, 1], T[:, ::-1], uv[:, ::-1], N[:, ::-1] * [-1, 1, 1]
    return P, T, uv, N
def obj(name, rs, origin=(0, 0, 0), gl=False):
    """rs = list of (P,T,uv,N,isglass)"""
    n = 0; Ps, Ts, U, N, G = [], [], [], [], []
    for P, T, uv, nn, k in rs: Ps.append(P); Ts.append(T + n); U.append(uv); N.append(nn); G += [k] * len(T); n += len(P)
    P, T = np.concatenate(Ps) - origin, np.concatenate(Ts); me = bpy.data.meshes.new(name); me.from_pydata(K.B(P).tolist(), [], T.tolist()); me.materials.append(m)
    if any(G): me.materials.append(g)
    me.polygons.foreach_set('material_index', np.array(G, 'i')); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(U).astype('f').ravel()); me.shade_smooth(); me.normals_split_custom_set(K.B(unit(np.concatenate(N).reshape(-1, 3))).tolist()); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = K.B(np.array(origin)); return o
def turned(r, c, ang, ax):
    """copy of a tread third turned round its axle"""
    P, T, uv, N = corner(r); a, b = np.cos(ang), np.sin(ang); i, j = ax; R = np.eye(3); R[i, i], R[i, j], R[j, i], R[j, j] = a, -b, b, a; return (P - c) @ R.T + c, T, uv, N @ R.T
FL = np.array([.785, S.YW, S.ZF]); SPC = np.array([0, 1.045, -2.010]); body, wheel = [], []
for r in parts:
    if r['tag'] in ('WheelFL', 'Spare'):
        sp_ = r['tag'] == 'Spare'; c = SPC if sp_ else FL; ax = (0, 1) if sp_ else (1, 2); dst = body if sp_ else wheel
        for k in range(3 if r['kind'] == 'tread' else 1): dst.append((r['tag'] + r['kind'], (*turned(r, c, 2 * np.pi * k / 3, ax), 0)))
    else:
        body.append((r['tag'], (*corner(r), 0)))
        if r['mir']: body.append((r['tag'], (*corner(r, True), 0)))
for P, T, N in glass:
    r = dict(P=P, T=T, uv=np.zeros((len(T) * 3, 2)), N=N[T.ravel()]); body += [('glass', (*corner(r), 1)), ('glass', (*corner(r, True), 1))]
from simplify import simplify
from surf import normals
S.DETAIL = 0
def thin(tol):
    """body skin + floor + windows made lighter as one sheet; seams between texture patches stay edges, so nothing smears or cracks"""
    Ps, UV, K_ = [], [], []
    for r in parts:
        if r['tag'] in ('skin', 'floor'): P, T, uv, N = corner(r); Ps.append(P[T]); UV.append(uv); K_ += [0] * len(T)
    for P, T, N in glass: Ps.append(P[T]); UV.append(np.zeros((len(T), 3, 2))); K_ += [1] * len(T)
    A = np.concatenate(Ps).astype(float); U = np.concatenate(UV).astype(float); K_ = np.array(K_); _, i, v = np.unique(np.round(A.reshape(-1, 3), 4), axis=0, return_index=True, return_inverse=True); t = v.reshape(-1, 3); Q = A.reshape(-1, 3)[i]
    _, c = np.unique(np.round(np.concatenate([A.reshape(-1, 3), U.reshape(-1, 2), np.repeat(K_, 3)[:, None]], 1), 4), axis=0, return_inverse=True); c = c.reshape(-1, 3); g = np.arange(c.max() + 1)
    while True:
        h = g.copy(); m_ = g[c].min(1); [np.minimum.at(h, c[:, j], m_) for j in range(3)]
        if (h == g).all(): break
        g = h
    isl = g[c[:, 0]]; at = {}; own = [set() for _ in Q]; kind = {}
    for tr, uv, s_, k in zip(t, U, isl, K_):
        kind[s_] = k
        for a, b in zip(tr, uv): at[(s_, a)] = b; own[a].add(s_)
    seam = np.array([len(o) > 1 for o in own]); Q[np.abs(Q[:, 0]) < 1e-4, 0] = 0
    p, tt = simplify(S.body, Q, t, tol, lines=[lambda P: np.where(seam, 0., 1.)])
    ix = np.array([((Q - a)**2).sum(1).argmin() for a in p]); cen = Q[t].mean(1); N = normals(S.body, p); out = {0: ([], []), 1: ([], [])}
    for tr in tt:
        s_ = set.intersection(*[own[ix[a]] for a in tr])
        if len(s_) != 1: near_ = isl[((cen - p[tr].mean(0))**2).sum(1).argsort()[:6]]; s2 = [x for x in near_ if x in s_]; s_ = {s2[0]} if s2 else (s_ or {near_[0]})
        s_ = next(iter(s_)); uv = [at.get((s_, ix[a])) for a in tr]; uv = [x if x is not None else next(y for y in uv if y is not None) for x in uv] if any(x is not None for x in uv) else [np.zeros(2)] * 3; out[kind[s_]][0].append(tr); out[kind[s_]][1].append(uv)
    return [(dict(P=p, T=np.array(a), uv=np.array(b).reshape(-1, 2), N=N[np.array(a).ravel()]), k) for k, (a, b) in out.items()]
cnt = lambda o: len(o.data.polygons)
def wheels(suffix, parent=None):
    out = []; base = [x for _, x in wheel]
    for nme, sx, z in (('FL', 1, S.ZF), ('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)):
        rs = []
        for P, T, uv, N, k in base:
            P2 = P - FL
            if sx < 0: P2, T, uv, N = P2 * [-1, 1, 1], T[:, ::-1], uv[:, ::-1], N[:, ::-1] * [-1, 1, 1]
            rs.append((P2 + [sx * FL[0], S.YW, z], T, uv, N, 0))
        o = obj('offroad_wheel_' + nme + suffix, rs, (sx * FL[0], S.YW, z)); out.append(o)
        if parent: o.parent = parent
    return out
hi = obj('offroad_hi', [x for _, x in body]); wh = wheels('', hi); n_hi = cnt(hi) + sum(map(cnt, wh))
def dec(name, ratios, target, tol):
    sk = [(*corner(r, fl), k) for r, k in thin(tol) for fl in (False, True)]
    os_ = [obj('tmp', sk)]
    if tol > .01: o = os_[0]; md = o.modifiers.new('d', 'DECIMATE'); md.ratio = .46 if tol < .015 else .24; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    print(name, 'skin+glass', cnt(os_[0]))
    for tag in dict.fromkeys(t for t, _ in body + wheel):
        r = 0 if tag in ('skin', 'glass', 'floor') else ratios.get(tag, ratios['*'])
        if r <= 0: continue
        src = [x for t_, x in body if t_ == tag]
        if tag.startswith('WheelFL'):
            base = [x for t_, x in wheel if t_ == tag]; src = base
        o = obj('tmp', src); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
        if tag in ('skin', 'glass', 'bumper', 'flare', 'step'): md.use_symmetry = False
        # weld first, so the mesh can shrink across shading seams
        w = o.modifiers.new('w', 'WELD'); w.merge_threshold = .0004; o.modifiers.move(1, 0); bpy.context.view_layer.objects.active = o; o.select_set(True); [bpy.ops.object.modifier_apply(modifier=x) for x in ('w', 'd')]; o.select_set(False)
        if tag.startswith('WheelFL'):
            for sx, z in ((-1, S.ZF), (1, S.ZR), (-1, S.ZR)):
                c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c)
                v = np.empty(len(c.data.vertices) * 3, 'f'); c.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[:, 1] += S.ZF - z
                if sx < 0: v[:, 0] *= -1; c.data.flip_normals()
                c.data.vertices.foreach_set('co', v.ravel()); os_.append(c)
        os_.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join(); o = os_[0]; o.name = o.data.name = name; o.data.set_sharp_from_angle(angle=np.radians(50)) if hasattr(o.data, 'set_sharp_from_angle') else None; print(name, cnt(o)); return o
mid = dec('offroad_mid', {'*': .5, 'floor': .3, 'hook': 0, 'skin': .27, 'glass': .45, 'lining': .30, 'flare': .36, 'bumper': .22, 'mirror': .25, 'rack': .46, 'bar': 1, 'board': 1, 'cabin': 1, 'wiper': 0, 'carrier': 0, 'under': 0, 'flap': 0, 'tailhw': 0, 'plate': 1, 'snorkel': .5, 'step': .4, 'WheelFLdisc': .20, 'WheelFLinner': .16, 'WheelFLtread': .6, 'Sparedisc': .25, 'Sparetread': .6}, 2000, .012)
lo = dec('offroad_lo', {'*': 0, 'skin': .062, 'glass': .26, 'flare': .12, 'bumper': .07, 'mirror': .16, 'bar': 0, 'board': 1, 'WheelFLdisc': .10, 'WheelFLtread': .43, 'WheelFLinner': .12, 'Sparedisc': .08, 'Sparetread': .43}, 500, .018)
v = np.empty(len(lo.data.vertices) * 3, 'f'); lo.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); v[v[:, 2] > 1.84, 2] -= .055; lo.data.vertices.foreach_set('co', v.ravel())      # far away there is no rack: the boards lie on the roof
print('hi', n_hi, 'body', cnt(hi), 'wheel', cnt(wh[0]), 'mid', cnt(mid), 'lo', cnt(lo))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.export_scene.gltf(filepath=os.path.abspath('../out/offroad.glb'), export_format='GLB', export_image_format='JPEG', export_image_quality=88, export_yup=True, export_animations=False, use_selection=True, export_copyright=''); print('glb', os.path.getsize('../out/offroad.glb'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('../w/game.blend'), compress=True)
