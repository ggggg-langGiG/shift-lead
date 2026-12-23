"""Bakes colour, normal, rough/metal and soft shadow from the detailed car, then writes the game file."""
_s = open('game.py').read(); exec(_s[:_s.index('LV = {lv: level')])
from mathutils import Vector
import re
sh = open('shoot.py').read(); a = sh.index('G = K.glass'); b = sh.index('def plate(name'); exec(sh[a:b])          # the same materials and dust as the pictures
M['PlateF'] = M['PlateR'] = K.pmat('Plate', (.86, .87, .88), .35); M['Paint'].node_tree  # noqa
SC = bpy.context.scene
def pb(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
for n, c in (('LampRedInner', (.30, .008, .012)),): pb(M[n]).inputs['Base Color'].default_value = (*c, 1)
def himesh(name, items):
    """items: (material, P, T, N)"""
    ms = sorted({m for m, *_ in items}); n = 0; Ps, Ts, Ns, I = [], [], [], []
    for m, P, T, N in items: Ps.append(P); Ts.append(T + n); Ns.append(N); I.append(np.full(len(T), ms.index(m))); n += len(P)
    me = bpy.data.meshes.new(name); P = np.concatenate(Ps); T = np.concatenate(Ts); me.vertices.add(len(P)); me.vertices.foreach_set('co', K.B(P).astype('f').ravel()); me.loops.add(3 * len(T)); me.loops.foreach_set('vertex_index', T.astype('i').ravel()); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, 3 * len(T), 3, dtype='i')); me.update(calc_edges=True)
    [me.materials.append(M[m]) for m in ms]; me.polygons.foreach_set('material_index', np.concatenate(I).astype('i')); me.shade_smooth(); me.normals_split_custom_set_from_vertices(K.B(np.concatenate(Ns)).astype('f')); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
SKIP = {'Glass', 'GlassDark', 'LampGlass', 'LensGlass', 'LampRed', 'Seat', 'ChildSeat', 'ChildPad', 'DecalWhite', 'MirrorGlass'}
items = []
for g, m, P, T, N in HP:
    lo, hi = P.min(0), P.max(0)
    if m in SKIP or (g == 'DoorL' and lo[1] > .98 and hi[1] < 1.30 and hi[2] > .74 and m != 'GlossBlack') or (g == 'DoorL' and m == 'GlossBlack' and hi[1] < 1.25) or (m == 'GlossBlack' and lo[1] > 1.6) or (m == 'Paint' and lo[1] > 1.5 and hi[2] < -1.5) or (m == 'Cladding' and lo[2] == hi[2]): continue
    if g != 'body' and m == 'Paint' and hi[2] - lo[2] < .25: continue          # the door handles are real shapes in the near version
    items.append((m, P, T, N))
WH = [(m, np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)) for m, P, T, N in np.load('wheel.npy', allow_pickle=True)]; wo = np.array([.782, S.RW, S.ZF]); items += [(m, P + wo, T, N) for m, P, T, N in WH]
high = himesh('High', items); del items
# plate letters
def text(t, size, at):
    c = bpy.data.curves.new('T', 'FONT'); c.body = t; c.size = size; c.align_x = c.align_y = 'CENTER'; c.extrude = .0008; o = bpy.data.objects.new('Tx', c); SC.collection.objects.link(o); o.location = K.B(np.array(at)); o.rotation_euler = (1.5708, 0, 0); c.materials.append(K.pmat('Ink', (.02, .05, .16), .5)); return o
c = next(P for g, m, P, T, N in HP if m == 'PlateF').mean(0); tx = [text('KJ 7316', .078, c + [0, -.008, .0022]), text('WATER WORKS', .018, c + [0, .056, .0022])]
# ---- what gets baked
NB = 2 * NTEX; IM = bpy.data.images.new('bake', NB, NB, float_buffer=True, alpha=True); IM.colorspace_settings.name = 'Non-Color'
bm = bpy.data.materials.new('BakeTo'); bm.use_nodes = True; t = bm.node_tree.nodes.new('ShaderNodeTexImage'); t.image = IM; bm.node_tree.nodes.active = t
B = Bag(); P, T = skin_low(TOL['hi']); bake_skin(B, P, T); shade(B)
pf = next(P for g, m, P, T, N in HP if m == 'PlateF'); c = pf.mean(0) + [0, 0, .0022]; Q = c + np.array([(-.1525, -.076, 0), (.1525, -.076, 0), (.1525, .076, 0), (-.1525, .076, 0)]); B.add(Q, np.array([(0, 1, 2), (0, 2, 3)]), np.tile([0, 0, 1.], (4, 1)), (np.array([(512, 830), (648, 830), (648, 898), (512, 898)]) / NTEX)[np.array([(0, 1, 2), (0, 2, 3)])])
body_low = obj('LowBody', B, [bm]); W_ = Bag(); wheel_low(W_, 24, 'bake'); W_.P = [p + wo for p in W_.P]; wheel_lo = obj('LowWheel', W_, [bm])
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.bake.use_selected_to_active = True; SC.render.bake.use_clear = False; SC.render.bake.margin = 8; SC.render.bake.margin_type = 'EXTEND'
def emit(which):
    """turn every material into a lamp that shows one of its values"""
    for m in {s.material for o in [high, *tx] for s in (o.material_slots if o.type == 'MESH' else [])} | {bpy.data.materials['Ink']}:
        t = m.node_tree; p = pb(m); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); e = t.nodes.get('BK') or t.nodes.new('ShaderNodeEmission'); e.name = 'BK'; L = t.links.new
        for l in list(e.inputs[0].links): t.links.remove(l)
        def src(n, to):
            i = p.inputs[n]
            if i.is_linked: L(i.links[0].from_socket, to)
            else: to.default_value = i.default_value
        if which == 'col': src('Base Color', e.inputs[0])
        else: c = t.nodes.get('BC') or t.nodes.new('ShaderNodeCombineColor'); c.name = 'BC'; src('Roughness', c.inputs[1]); src('Metallic', c.inputs[2]); L(c.outputs[0], e.inputs[0])
        L(e.outputs[0] if which != 'off' else p.outputs[0], out.inputs[0])
def half(A):
    """baked at double size, brought down with the empty texels left out"""
    A = A.reshape(NTEX, 2, NTEX, 2, 4).transpose(0, 2, 1, 3, 4).reshape(NTEX, NTEX, 4, 4); w = (A[..., 3:] > .5).astype('f'); n = w.sum(2); return np.concatenate([(A[..., :3] * w).sum(2) / np.maximum(n, 1), (n > 0).astype('f')], -1)
def run(kind, spp, **k):
    SC.cycles.samples = spp; px = np.zeros(NB * NB * 4, 'f'); IM.pixels.foreach_set(px); IM.update()
    for lo, ext, dist in ((body_low, .03, .11), (wheel_lo, .012, .14)):
        bpy.ops.object.select_all(action='DESELECT'); high.select_set(True); [x.select_set(True) for x in tx]; lo.select_set(True); bpy.context.view_layer.objects.active = lo; bpy.ops.object.bake(type=kind, use_selected_to_active=True, cage_extrusion=ext, max_ray_distance=dist, use_clear=False, margin=8, **k)
    IM.pixels.foreach_get(px); print(kind, round(time.time() - t0, 1), flush=True); return half(px.reshape(NB, NB, 4))
bpy.ops.object.select_all(action='DESELECT')
for x in tx: x.select_set(True); bpy.context.view_layer.objects.active = x
bpy.ops.object.convert(target='MESH')
R = {}; R['nrm'] = run('NORMAL', 4, normal_space='TANGENT'); emit('col'); R['col'] = run('EMIT', 8); emit('orm'); R['orm'] = run('EMIT', 8); emit('off')
me = bpy.data.meshes.new('G'); me.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)]); SC.collection.objects.link(bpy.data.objects.new('Gnd', me)); w = bpy.data.worlds.new('W'); SC.world = w; w.light_settings.distance = .5; R['ao'] = run('AO', 24)
np.savez('bake.npz', **R)
