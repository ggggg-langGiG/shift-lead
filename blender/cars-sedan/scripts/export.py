"""export.py glb | blend    -> ../out/sedan.glb (hi/mid/lo, one texture set, shared glass)  |  ../out/sedan-source.blend (detailed)"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, look, sedan_shape as S
OUT = os.path.abspath('../out'); K.reset(); D = bpy.data
if sys.argv[1] == 'blend':
    root, E, M = look.build()
    for o in [o for o in D.objects if o.type == 'FONT']:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH')
    seen = set(); n = 0
    for o in D.objects:
        if o.type != 'MESH': continue
        n += len(o.data.polygons)
        if o.data.name in seen: continue
        seen.add(o.data.name); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.001); bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.scene.unit_settings.system = 'METRIC'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=OUT + '/sedan-source.blend', compress=True); print('blend', n, 'triangles', os.path.getsize(OUT + '/sedan-source.blend') / 1e6, 'MB', len(D.objects), 'objects', flush=True); sys.exit()
low = np.load('low.npy', allow_pickle=True)[0]
m = D.materials.new('SedanBody'); m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new
def tex(f, data): n = t.nodes.new('ShaderNodeTexImage'); n.image = D.images.load(os.path.abspath(f)); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n
L(tex('sedan_color.jpg', 0).outputs[0], p.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); L(tex('sedan_orm.jpg', 1).outputs[0], s.inputs[0]); L(s.outputs[1], p.inputs['Roughness']); L(s.outputs[2], p.inputs['Metallic']); nm = t.nodes.new('ShaderNodeNormalMap'); L(tex('sedan_normal.jpg', 1).outputs[0], nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
g = D.materials.new('CarGlass'); g.use_nodes = True; I = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; I['Base Color'].default_value = (.030, .036, .036, 1); I['Roughness'].default_value = .05; I['Alpha'].default_value = .45; g.use_backface_culling = True; g.surface_render_method = 'BLENDED'; MT = dict(body=m, glass=g)
def obj(name, items, parent=None, at=(0, 0, 0)):
    Ps, Ts, Ns, Us, mi, n = [], [], [], [], [], 0; sl = [k for k in ('body', 'glass') if any(q[0] == k for q in items)]
    for k, P, T, N, U in items: Ps.append(P); Ts.append(T + n); Ns.append(N); Us.append(U); mi += [sl.index(k)] * len(T); n += len(P)
    P, T, N, U = map(np.concatenate, (Ps, Ts, Ns, Us)); o = K.add(name, P, T, MT[sl[0]], N, parent)
    for k in sl[1:]: o.data.materials.append(MT[k])
    o.data.polygons.foreach_set('material_index', mi); uv = o.data.uv_layers.new(name='UV'); li = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', li); uv.data.foreach_set('uv', U[li].astype('f').ravel()); o.location = K.B(at); return o
XW = look.XW; AX = [(a + b, (XW * s, S.YW, z)) for a, z in (('F', S.ZF), ('R', S.ZR)) for b, s in (('L', 1), ('R', -1))]
hi = obj('sedan_hi', low['hi']); W = [('body', *q[1:]) for q in low['hi_wheel']]; w0 = None
for i, (n, at) in enumerate(AX):
    if w0 is None: w = w0 = obj('Wheel' + n, W, hi, at)
    else: w = D.objects.new('Wheel' + n, w0.data); bpy.context.scene.collection.objects.link(w); w.parent = hi; w.location = K.B(at)
    w.rotation_euler = (0, 0, np.pi if at[0] < 0 else 0)
for lev in ('mid', 'lo'):
    it = list(low[lev])
    for n, at in AX:
        s = np.array([-1, 1, -1]) if at[0] < 0 else np.ones(3)
        for _, P, T, N, U in low[lev + '_wheel']: it.append(('body', P * s + at, T, N * s, U))
    obj('sedan_' + lev, it)
bpy.ops.export_scene.gltf(filepath=OUT + '/sedan.glb', export_format='GLB', export_yup=True, export_image_format='AUTO', export_apply=False, export_animations=False)
for o in D.objects: print(o.name, len(o.data.polygons)); 
print('glb', os.path.getsize(OUT + '/sedan.glb') / 1e6, 'MB')
