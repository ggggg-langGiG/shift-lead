"""game.npy + tex_*.png -> hatchback.glb"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, hatch_shape as S
from mats import *
K.reset(); OUT = os.path.abspath(sys.argv[1])
def tex(m, f, data):
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.abspath(f'tex_{f}.png')); n.image.name = 'hatchback_' + f; n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n
bm = K.pmat('HatchbackBody', (1, 1, 1)); t = bm.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new; L(tex(bm, 'color', 0).outputs[0], p.inputs['Base Color']); sp = t.nodes.new('ShaderNodeSeparateColor'); L(tex(bm, 'mr', 1).outputs[0], sp.inputs[0]); L(sp.outputs[1], p.inputs['Roughness']); L(sp.outputs[2], p.inputs['Metallic']); nm = t.nodes.new('ShaderNodeNormalMap'); L(tex(bm, 'normal', 1).outputs[0], nm.inputs[1]); L(nm.outputs[0], p.inputs['Normal']); bm.use_backface_culling = True
gm = K.pmat('CarGlass', (.012, .015, .016), .05, alpha=.72); gm.surface_render_method = 'BLENDED'; gm.use_backface_culling = True
def build(name, items, parent, loc=(0, 0, 0), flip=False, spin=0.):
    a, b, c, d, mi, n = [], [], [], [], [], 0
    for m, P, T, N, uv in items:
        P = np.asarray(P, float); T = np.asarray(T, int); N = np.asarray(N, float)
        if flip: P = P * [-1, 1, 1]; N = N * [-1, 1, 1]; T = T[:, ::-1]
        U = np.tile(swatch(m if m != 'Glass' else 'GlossBlack'), (len(P), 1)) if uv is None else chart(m, uv); a.append(P); b.append(T + n); c.append(N); d.append(U); mi.append(np.full(len(T), int(m == 'Glass'))); n += len(P)
    me = bpy.data.meshes.new(name); T = np.concatenate(b); me.from_pydata(K.B(np.concatenate(a)).tolist(), [], T.tolist()); mi = np.concatenate(mi); me.materials.append(bm)
    if mi.any(): me.materials.append(gm)
    vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); me.polygons.foreach_set('material_index', mi); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(d)[vi].astype('f').ravel()); me.shade_smooth(); me.normals_split_custom_set_from_vertices(K.B(np.concatenate(c)).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = parent; o.location = K.B(np.array(loc, float)); return o
G = list(np.load('game.npy', allow_pickle=True)); tot = {}
for lv in ('hi', 'mid', 'lo'):
    b = build(f'hatchback_{lv}', [(m, P, T, N, u) for l, g, m, P, T, N, u in G if l == lv and g == 'body'], None); w = [(m, P, T, N, u) for l, g, m, P, T, N, u in G if l == lv and g == 'wheel']; n = len(b.data.polygons)
    for nm, x, z in (('FL', 1, S.ZF), ('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)): q = build(f'wheel_{nm}_{lv}', w, b, (x * S.XW, S.YW, z), x < 0); n += len(q.data.polygons)
    tot[lv] = n
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_tangents=False, export_animations=False); print(tot, os.path.getsize(OUT))
