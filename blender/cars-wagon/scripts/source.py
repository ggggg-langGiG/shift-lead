"""The detailed wagon as a tidy .blend: one body, four doors hung at their hinges, four wheels on their axles, plain materials -> ../out/wagon-source.blend"""
import sys, os; sys.path.insert(0, '.')
import numpy as np, bpy, scene as K, car, wagon_shape as S
from mathutils.kdtree import KDTree
from kit import *
K.reset(); COL = car.mats(); M = {}
for k, m in COL.items():      # plain copies: numbers only
    p = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); m.name = 'old_' + k
    if p is None: c = next(n for n in m.node_tree.nodes if n.type == 'BSDF_TRANSPARENT').inputs[0].default_value; M[k] = K.pmat(k, tuple(np.array(c[:3]) * (.25 if 'Lamp' in k else .04)), .04, 0, alpha=.10 if k in ('LampGlass', 'LensGlass') else .55 if 'Lamp' in k else .45); M[k].surface_render_method = 'BLENDED'
    else: g = lambda n: p.inputs[n].default_value; M[k] = K.pmat(k, tuple(g('Base Color'))[:3], g('Roughness') if not p.inputs['Roughness'].links else dict(Paint=.42, Cladding=.6, Tyre=.78)[k], g('Metallic'), 1 if k == 'Paint' else 0, spec=g('Specular IOR Level'))
def slim(P, T, N, n):
    P, T, N = np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)
    if len(T) <= n: return P, T, N
    me = bpy.data.meshes.new('d'); me.from_pydata(P.tolist(), [], T.tolist()); ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = n / len(T); md.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); Q = np.array([v.co for v in e.vertices]); F = np.array([tuple(t.vertices) for t in e.loop_triangles]); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    k = KDTree(len(P)); [k.insert(p, i) for i, p in enumerate(P)]; k.balance(); g = fnorm(Q, F); R = np.empty_like(Q)
    for i, q in enumerate(Q): c = [j for _, j, _ in k.find_n(q, 8)]; R[i] = N[c[int(np.argmax(N[c] @ g[i] - .5 * (np.linalg.norm(P[c] - q, axis=1) > .004)))]]
    return Q, F, R
def build(name, parts, at=(0, 0, 0)):
    """parts: [(material, P, T, N)] in car coordinates, pivot at 'at'"""
    ms = sorted({m for m, *_ in parts}); P, T, N = car.join([p[1:] for p in parts]); I = np.concatenate([np.full(len(p[2]), ms.index(p[0])) for p in parts]); me = bpy.data.meshes.new(name); me.from_pydata(K.B(P - np.array(at)).tolist(), [], T.tolist()); [me.materials.append(M[m]) for m in ms]; me.polygons.foreach_set('material_index', I); me.shade_smooth(); me.normals_split_custom_set_from_vertices(K.B(unit(N)).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.location = K.B(at); return o
G = {}; tot = 0
for g, m, P, T, N in np.load('parts.npy', allow_pickle=True):
    T = np.asarray(T, int); n = len(T); keep = max(300, int(n * .13)) if n > 700 else n; keep = min(keep, 6000)
    P, T, N = slim(P, T, N, keep)
    if g == 'body': G.setdefault('wagon_body', []).append((m, P, T, N)); continue
    for sx, sd in ((1, 'L'), (-1, 'R')):
        t = T[P[T].mean(1)[:, 0] * sx > 0]
        if len(t): a, b, c = compact(P, t, N); G.setdefault(f"wagon_door_{'F' if g == 'DoorL' else 'R'}{sd}", []).append((m, a, b, c))
hinge = dict(F=(.80, .60, .86), R=(.80, .60, -.20)); O = []
for k, v in G.items(): s = 1 if k.endswith('L') else -1; h = hinge[k[-2]] if 'door' in k else (0, 0, 0); O.append(build(k, v, (h[0] * s, h[1], h[2])))
W = car.wheels(); mesh_ = {}
for k, (c, w, cal) in W.items():
    sd = k[-1]
    if sd not in mesh_: mesh_[sd] = build(k, [(m, *slim(*car.join(v), 5200 if m == 'Tyre' else 3200 if m == 'RimFace' else 1200)) for m, v in w.items()]); o = mesh_[sd]
    else: o = bpy.data.objects.new(k, mesh_[sd].data); bpy.context.scene.collection.objects.link(o)
    o.location = K.B(c); o.name = k; O.append(o); O.append(build(k.replace('wheel', 'caliper'), [('Caliper', *cal)], c))
bpy.context.view_layer.update(); done = set()
for o in O:
    if o.data.name in done: continue
    done.add(o.data.name); o.data.uv_layers.new(name='UVMap'); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001); bpy.ops.object.mode_set(mode='OBJECT')
for o in O:
    if not o.name.startswith('wagon_body'): mw = o.matrix_world.copy(); o.parent = O[0]
for m in list(bpy.data.materials):
    if m.name.startswith('old_'): bpy.data.materials.remove(m)
bpy.ops.outliner.orphans_purge(do_recursive=True); f_ = os.path.abspath('../out/wagon-source.blend'); bpy.context.scene.render.filepath = '//'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=f_, compress=True)
print('SOURCE', sum(len(o.data.polygons) for o in O), os.path.getsize(f_), [(o.name, len(o.data.polygons)) for o in O], len(bpy.data.materials))
