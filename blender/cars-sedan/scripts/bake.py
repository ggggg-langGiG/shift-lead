"""Bakes the detailed car onto the light meshes' atlas: bake.py  -> t_*.npy, then textures.py-style packing at the end"""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, look, sedan_shape as S
from kit import rot, fnorm, mirror
CH_plate = lambda P: np.stack([(774 + (P[:, 0] + .150) / .300 * 242) / 1024, 1 - (382 - (P[:, 1] + .074) / .148 * 120) / 1024], 1)
SIZE = 1024; K.reset(); root, E, M = look.build(); M['LensGlass'].use_nodes and None; LG = K.pmat('LensBaked', (.20, .25, .31), .08, .3); [o.data.materials.__setitem__(0, LG) for o in bpy.data.objects if o.name.endswith('_LensGlass')]; low = np.load('low.npy', allow_pickle=True)[0]; sc = bpy.context.scene
HI = []
for o in list(bpy.data.objects):
    n = o.name; mt = n.split('_')[-1]
    if o.type not in ('MESH', 'FONT'): continue
    if 'Handle' in n or 'Mirror_' in n or n in ('DoorL_Chrome', 'DoorRL_Chrome') or mt in ('Glass', 'LampGlass', 'LampRed', 'Permit', 'Seat') or n.startswith('Caliper') or 'PlateF' in n or 'PlateR' in n or n.startswith('Plate') or (n.startswith('Wheel') and not n.startswith('WheelFL')): bpy.data.objects.remove(o); continue
    HI.append(o)
# the single wheel stands apart, unturned, at x = 10; mirrors, handles, wipers, exhaust are real shapes in the light car: keep them out of the bake
for o in [o for o in HI if o.name.startswith('WheelFL')]: bpy.data.objects.remove(o); HI.remove(o)
d = {}
for m, P, T, N in np.load('wheel.npy', allow_pickle=True): d.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
for m, l in d.items():
    if m in ('Disc', 'Black'): continue
    for P, T, N in l: HI.append(K.add('hiwheel_' + m, P + [10, 0, 0], T, M[m], N))
# a plate on its own at x = 20
v = np.array([[-.15, -.074, 0], [.15, -.074, 0], [.15, .074, 0], [-.15, .074, 0.]]); HI.append(K.add('hiplate', v + [20, 0, 0], [(0, 1, 2), (0, 2, 3)], M['Plate'], np.tile([0, 0, 1.], (4, 1))))
for t, s, y in ((look.NUM, .076, -.008), (look.SMALL, .018, .055)): o = look.text(t, s, (20, y, .0004), 0, 0, None); o.data.extrude = 0; HI.append(o)
# text to meshes
dg = bpy.context.evaluated_depsgraph_get()
for i, o in enumerate(HI):
    if o.type == 'FONT': me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); q = bpy.data.objects.new('ink', me); sc.collection.objects.link(q); q.matrix_world = o.matrix_world; me.materials.clear(); me.materials.append(M['Paint']); me.materials[0] = K.pmat('Ink', (.02, .05, .16), .5); bpy.data.objects.remove(o); HI[i] = q
# light target: half skin + wheel + plate
Ps, Ts, Ns, Us, n = [], [], [], [], 0
def addl(P, T, N, U):
    global n; Ps.append(P); Ts.append(T + n); Ns.append(N); Us.append(U); n += len(P)
for c, P, T, N, U in low['bake']: addl(P, T, N, U)
for c, P, T, N, U in low['hi_wheel']:
    if c in ('tyre0', 'spoke', 'hub'): addl(P + [10, 0, 0], T, N, U)
addl(v + [20, 0, 0], np.array([(0, 1, 2), (0, 2, 3)]), np.tile([0, 0, 1.], (4, 1)), CH_plate(v))
P, T, N, U = map(np.concatenate, (Ps, Ts, Ns, Us)); tm = bpy.data.materials.new('T'); tm.use_nodes = True; lo = K.add('low', P, T, tm, N); uv = lo.data.uv_layers.new(name='UV'); li = np.empty(len(lo.data.loops), int); lo.data.loops.foreach_get('vertex_index', li); uv.data.foreach_set('uv', U[li].ravel())
im = bpy.data.images.new('B', SIZE, SIZE, float_buffer=True, is_data=True); tn = tm.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = im; tm.node_tree.nodes.active = tn
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; bpy.ops.object.select_all(action='DESELECT')
for o in HI: o.select_set(True)
lo.select_set(True); bpy.context.view_layer.objects.active = lo
def bake(kind, spp, name, **k):
    sc.cycles.samples = spp; bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=.030, max_ray_distance=.10, margin=6, use_clear=True, **k); a = np.empty(SIZE * SIZE * 4, 'f'); im.pixels.foreach_get(a); np.save(f't_{name}.npy', a.reshape(SIZE, SIZE, 4)); print(name, flush=True)
bake('NORMAL', 4, 'normal'); 
w = bpy.data.worlds.new('AO'); sc.world = w; w.light_settings.distance = .25; bake('AO', 24, 'ao')
# colours / roughness / metal as plain light: rewire every material
def rewire(kind):
    for m in bpy.data.materials:
        if m == tm or not m.use_nodes: continue
        t = m.node_tree; p = next((q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'), None)
        if not p: continue
        o = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); e = t.nodes.get('EM') or t.nodes.new('ShaderNodeEmission'); e.name = 'EM'
        for l in list(e.inputs[0].links): t.links.remove(l)
        if kind == 'col':
            i = p.inputs['Base Color']
            if i.links: t.links.new(i.links[0].from_socket, e.inputs[0])
            else: e.inputs[0].default_value = i.default_value
        else:
            c = t.nodes.get('CB') or t.nodes.new('ShaderNodeCombineColor'); c.name = 'CB'; em = p.inputs['Emission Strength'].default_value; c.inputs[0].default_value = 1. if em > .1 else 0.
            for j, nm in ((1, 'Roughness'), (2, 'Metallic')):
                i = p.inputs[nm]
                if i.links: t.links.new(i.links[0].from_socket, c.inputs[j])
                else: c.inputs[j].default_value = i.default_value
            t.links.new(c.outputs[0], e.inputs[0])
        t.links.new(e.outputs[0], o.inputs[0])
rewire('col'); bake('EMIT', 4, 'col'); rewire('orm'); bake('EMIT', 4, 'orm')
