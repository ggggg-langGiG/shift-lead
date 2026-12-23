"""Puts the game files together: pickup.glb (hi / mid / lo, glass, four wheels) from low.npy + low_uv.npy + the three pictures."""
import sys, os, json; sys.path.insert(0, '.'); import scene as K; K.reset(); import bpy, numpy as np, pickup_shape as S
LOW = list(np.load('low.npy', allow_pickle=True)); UV = np.load('low_uv.npy', allow_pickle=True).item(); M1 = np.array([-1, 1, 1]); out = sys.argv[1] if len(sys.argv) > 1 else 'pickup.glb'
m = bpy.data.materials.new('PickupAtlas'); m.use_nodes = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new
def tex(f, nc): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.abspath(f)); n.image.colorspace_settings.name = 'Non-Color' if nc else 'sRGB'; return n
L(tex('tex_col.jpg', 0).outputs[0], p.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); L(tex('tex_orm.jpg', 1).outputs[0], s.inputs[0]); L(s.outputs[1], p.inputs['Roughness']); L(s.outputs[2], p.inputs['Metallic']); nm = t.nodes.new('ShaderNodeNormalMap'); L(tex('tex_nrm.jpg', 1).outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
g = bpy.data.materials.new('CarGlass'); g.use_nodes = True; q_ = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; q_['Base Color'].default_value = (.012, .014, .014, 1); q_['Roughness'].default_value = .05; q_['Alpha'].default_value = .54; g.surface_render_method = 'BLENDED' if hasattr(g, 'surface_render_method') else None
def make(name, rows, mat, glass=False):
    Ps, Ts, Ns, Us, n = [], [], [], [], 0
    def push(P, T, N, U): nonlocal n; Ps.append(P); Ts.append(T + n); Ns.append(N); Us.append(U); n += len(P)
    for i, r in rows:
        P, T, N = np.asarray(r[1], float), np.asarray(r[2], int), np.asarray(r[3], float); U = UV[i].reshape(-1, 3, 2) if i in UV else np.zeros((len(T), 3, 2)); push(P, T, N, U)
        if r[4]: push(P * M1, T[:, ::-1], N * M1, U[:, ::-1])
    P, T, N, U = np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns), np.concatenate(Us)
    # weld the middle seam and drop doubled points
    key = np.round(np.concatenate([P * 2e4, N * 60], 1)).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); T = inv.reshape(-1)[T]; P, N = P[i], N[i]; k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, U = T[k], U[k]
    o = K.add(name, P, T, mat, N)
    if not glass: o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', U.astype('f').ravel())
    return o
big = max(((np.linalg.norm(np.cross(r[1][r[2]][:, 1] - r[1][r[2]][:, 0], r[1][r[2]][:, 2] - r[1][r[2]][:, 0]), axis=1).max(), i) for i, r in enumerate(LOW) if r[0] == 'under'))[1]; r = LOW[big]; q = np.asarray(r[1], float)[np.asarray(r[2], int)]; j = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).argmax(); spot = UV[big].reshape(-1, 3, 2)[j].mean(0)
for i, r in enumerate(LOW):
    if r[0] in ('aerial', 'wiper', 'steer', 'number', 'hitch'): UV[i] = np.tile(spot, (len(UV[i]), 1))      # too thin for their own bit of picture: all on one dark spot
E_ = list(enumerate(LOW)); hi = [(i, r) for i, r in E_ if r[0] not in ('WHEEL', 'GLASS')]; gl = [(i, r) for i, r in E_ if r[0] == 'GLASS']; wh = [(i, r) for i, r in E_ if r[0] == 'WHEEL']
H = make('pickup_hi', hi, m); g1 = make('pickup_glass', gl, g, True); g1.parent = H
we = make('wheel_FL', wh, m); wheels = []
C = [('FL', 1, S.ZF), ('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)]
for nme, sx, zc in C:
    o = we if nme == 'FL' else bpy.data.objects.new('wheel_' + nme, we.data)
    if o is not we: bpy.context.scene.collection.objects.link(o)
    o.location = K.B(np.array([S.XW * sx, .376, zc])); o.rotation_euler = (0, 0, 0 if sx > 0 else np.pi); wheels.append(o)
def level(name):
    rows = []
    for t_, P, T, N, h, U in np.load(f'lod_{name}.npy', allow_pickle=True):
        k = 10000 + len(rows); P, N = np.asarray(P, float), np.asarray(N, float)
        if h == 'wheel':
            for nme, sx, zc in C: k = 10000 + len(rows); UV[k] = np.asarray(U, float); q = np.array([sx, 1, sx]); rows.append((k, (t_, P * q + [S.XW * sx, .376, zc], T, N * q, False)))
        else: UV[k] = np.asarray(U, float); rows.append((k, (t_, P, T, N, h)))
    o = make('pickup_' + name, rows, m)
    if name == 'lo': return o, None
    gg = make(f'pickup_{name}_glass', gl, g, True); gg.parent = o; return o, gg
MI, g2 = level('mid'); LO, g3 = level('lo')
tri = lambda *o: sum(len(q.data.polygons) for q in o); print('triangles hi', tri(H, g1), '+ wheels', tri(*wheels), 'mid', tri(MI, g2), 'lo', tri(LO))
for q in bpy.data.objects:
    if q.type == 'MESH': q.data.validate()
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('game.blend'), compress=True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(out), export_format='GLB', export_yup=True, export_image_format='JPEG', export_image_quality=90, export_tangents=False, export_apply=False); print('size', os.path.getsize(out))
