"""bakes the detailed coupe onto smooth charts: colour, normal, roughness+metal, shade -> tex/*.png"""
import sys; sys.path.insert(0, '.'); import shoot as D, bpy, numpy as np, scene as K, coupe_shape as S, os
from surf import *; from lines import *; from atlas import *; from kit import quads
os.makedirs('tex', exist_ok=True); sc = bpy.context.scene
OUT = {'Glass', 'GlassDark', 'LampGlass', 'LampRed', 'PlateText', 'Seat', 'Stitch', 'MirrorGlass'}
for o in list(sc.objects):
    m = o.data.materials[0].name if o.type in ('MESH', 'FONT', 'CURVE') and o.data.materials else ''
    if o.type in ('LIGHT', 'CAMERA') or o.name.startswith('Pic') or m in OUT or o.type != 'MESH' or m == 'Plate' or o.name.startswith('cal'): bpy.data.objects.remove(o)
wh = [o for o in sc.objects if o.name.startswith('wheel01_')]
for o in list(sc.objects):
    if o.name.startswith('wheel') and o not in wh: bpy.data.objects.remove(o)
hi = [o for o in sc.objects if o not in wh]
# game look per material: colour (linear), roughness, metal
L = dict(Paint=((.45, .046, .003), .26, .0), StripeBlack=((.014, .014, .015), .62, 0), SatinBlack=((.016, .016, .017), .6, 0), GlossBlack=((.007, .007, .008), .22, 0), SatinDark=((.10, .105, .11), .4, .3), Chrome=((.60, .61, .62), .2, .5), Steel=((.4, .4, .41), .35, .4), Black=((.006, .006, .006), .9, 0), CabinDark=((.004, .004, .004), .9, 0), LampBlack=((.012, .012, .013), .25, 0), LampWhite=((.95, .97, 1), .3, 0), LampRedInner=((.075, .003, .004), .2, 0), LampRedLit=((.80, .02, .015), .25, 0), LampClear=((.32, .32, .33), .2, 0), LensGlass=((.24, .27, .32), .10, .2), Tyre=((.020, .020, .021), .88, 0), RimFace=((.050, .051, .055), .38, .35), RimEdge=((.48, .49, .51), .28, .4), RimDark=((.014, .014, .015), .45, .2), Disc=((.30, .30, .31), .4, .4))
mats = {}
for n, (c, r, me) in L.items():
    m = bpy.data.materials[n]; t = m.node_tree; o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); mats[n] = (m, t, o, None)
dustf = {n: next(q for q in mats[n][1].nodes if q.type == 'MIX_SHADER').inputs[0].links[0].from_socket for n in ('Paint', 'SatinBlack', 'Tyre')}
def mode(k):
    for n, (m, t, o, b) in mats.items():
        N = t.nodes.new; e = N('ShaderNodeEmission'); c, r, me = L[n]
        if k == 'ao': a = N('ShaderNodeAmbientOcclusion'); a.samples = 16; a.inputs['Distance'].default_value = .10; t.links.new(a.outputs['Color'], e.inputs[0])
        else:
            v = c if k == 'col' else (1, r, me); d = (.13, .115, .10) if k == 'col' else (1, .92, 0); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (*v, 1); x.inputs[7].default_value = (*d, 1); x.inputs[0].default_value = 0
            if n in dustf: t.links.new(dustf[n], x.inputs[0])
            t.links.new(x.outputs[2], e.inputs[0])
        t.links.new(e.outputs[0], o.inputs[0])
# ---- targets
P, T = mesh(S.body, *S.BOX, .03); P, T, _ = cut(S.body, P, T, HOLE, 'neg'); N = normals(S.body, P); fn = N[T].mean(1); tg = []
for i, nm in enumerate(NAMES):
    s = np.stack([np.abs(fn[:, 0]), np.abs(fn[:, 1]) * (fn[:, 1] > -.2), fn[:, 2], -fn[:, 2]], 1); k = (s[:, i] > .38) & (s[:, i] > s.max(1) * .55); t = T[k]
    q, j = np.unique(t, return_inverse=True); Q = P[q]; t = j.reshape(-1, 3); px, py = CH[nm](Q); tg.append((nm, Q, t, N[q], np.stack([px, py], 1) / A))
r = np.array([.0, .06, .13, .2, .26, .3030]); a = np.linspace(0, 2 * np.pi, 48, endpoint=False); w0 = np.array([S.XW[0] + .105, S.YW, S.ZF]); Q = np.stack([np.zeros((6, 48)), r[:, None] * np.sin(a), r[:, None] * np.cos(a)], -1).reshape(-1, 3); t = quads(6, 48, False, True)
nn = np.cross(Q[t[60, 1]] - Q[t[60, 0]], Q[t[60, 2]] - Q[t[60, 0]]); t = t if nn[0] > 0 else t[:, ::-1]; tw = ('wheel', Q + w0, t, np.tile([1., 0, 0], (len(Q), 1)), np.stack([WC[0] - Q[:, 2] * WK, WC[1] + Q[:, 1] * WK], 1) / A)
def target(n, Q, t, nn, uv):
    m = bpy.data.materials.new('T' + n); m.use_nodes = True; o = K.add('T' + n, Q, t, m, nn); u = o.data.uv_layers.new(name='UV'); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', li); u.data.foreach_set('uv', uv[li].astype('f').ravel())
    for v in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_shadow'): setattr(o, v, False)
    return o
TG = [target(*x) for x in tg]; TW = target(*tw); sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
def bake(name, typ, spp, col=False):
    img = bpy.data.images.new(name, A, A, float_buffer=True, is_data=True); img.pixels.foreach_set(np.tile(np.array([.5, .5, 1, 0] if typ == 'NORMAL' else [0, 0, 0, 0], 'f'), A * A)); sc.cycles.samples = spp
    for i, o in enumerate(TG + [TW]):
        n = o.data.materials[0].node_tree.nodes; q = n.get('IM') or n.new('ShaderNodeTexImage'); q.name = 'IM'; q.image = img; n.active = q; bpy.ops.object.select_all(action='DESELECT'); src = wh if o is TW else hi
        for h in hi: h.hide_render = o is TW
        for h in wh: h.hide_render = o is not TW
        for h in src: h.select_set(True)
        for h in TG + [TW]: h.hide_render = h is not o
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.bake(type=typ, use_selected_to_active=True, cage_extrusion=.012 if o is TW else .022, max_ray_distance=.25 if o is TW else .10, margin=5, margin_type='EXTEND', use_clear=False)
    a = np.empty(A * A * 4, 'f'); img.pixels.foreach_get(a); a = a.reshape(A, A, 4); np.save(f'tex/{name}.npy', a); print(name, a[..., 3].mean(), flush=True)
bake('nor', 'NORMAL', 4)
for k, s in (('col', 4), ('orm', 2), ('ao', 6)): mode(k); bake(k, 'EMIT', s)
