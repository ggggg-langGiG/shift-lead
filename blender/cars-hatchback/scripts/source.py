"""parts.npy + wheel.npy -> hatchback-source.blend: the detailed car, ready for Unreal (metres, own UVs, pivots right)."""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, hatch_shape as S
from kit import rot, fnorm
K.reset(); src = open('shoot.py').read(); G = K.glass; exec(src[src.index('M = dict('):src.index('def plate(')]); M['PlateF'] = M['PlateR'] = K.pmat('Plate', (.86, .87, .88), .35)
NICE = dict(Glass=((.30, .34, .33), .35), GlassDark=((.02, .022, .024), .80), LampGlass=((.8, .82, .85), .18), LensGlass=((.7, .78, .9), .35), LampRed=((.45, .02, .025), .55))
for k, (c, a) in NICE.items():       # plain see-through materials that also survive an export
    m = K.pmat(k + 'Clear', c, .03, alpha=a); M[k].name = k + '_old'; m.name = k; M[k] = m
def group(name, items):
    n = 0; a, b, c = [], [], []
    for P, T, N in items: a.append(P); b.append(T + n); c.append(N); n += len(P)
    return np.concatenate(a), np.concatenate(b), np.concatenate(c)
root = bpy.data.objects.new('Hatchback', None); bpy.context.scene.collection.objects.link(root); d = {}
for g, m, P, T, N in np.load('parts.npy', allow_pickle=True): d.setdefault((g, m), []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
tot = 0; obs = []
for (g, m), v in d.items(): P, T, N = group('', v); obs.append(K.add(f"{dict(body='Body', DoorL='FrontDoors', DoorRL='RearDoors')[g]}_{m}", P, T, M[m], N, root)); tot += len(T)
w = {}
for m, P, T, N in np.load('wheel.npy', allow_pickle=True): w.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
items = [(m, *group('', v)) for m, v in w.items()]; n = 0; A, Bt, C, mi = [], [], [], []
for i, (m, P, T, N) in enumerate(items): A.append(P); Bt.append(T + n); C.append(N); mi.append(np.full(len(T), i)); n += len(P)
wh = K.add('Wheel_FL', np.concatenate(A), np.concatenate(Bt), M[items[0][0]], np.concatenate(C), root)
for m, *_ in items[1:]: wh.data.materials.append(M[m])
wh.data.polygons.foreach_set('material_index', np.concatenate(mi)); wh.data.name = 'Wheel'; tot += 4 * n * 0 + 4 * sum(len(t) for t in Bt); obs.append(wh); wh.location = K.B([S.XW, S.YW, S.ZF])
for nm, x, z in (('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)): o = bpy.data.objects.new('Wheel_' + nm, wh.data); bpy.context.scene.collection.objects.link(o); o.parent = root; o.location = K.B([x * S.XW, S.YW, z]); o.rotation_euler = (0, 0, 0 if x > 0 else np.pi)
cal = np.load('caliper.npy', allow_pickle=True); P0, T0 = np.asarray(cal[0], float), np.asarray(cal[1], int); its = []
for z in (S.ZF, S.ZR):
    P = P0 @ rot('x', 1.5 if z > 0 else -1.5).T
    for x in (1, -1): Q = P * [x, 1, 1]; T = T0 if x > 0 else T0[:, ::-1]; its.append((Q + [S.XW * x, S.YW, z], T, fnorm(Q, T)))
P, T, N = group('', its); obs.append(K.add('Brake_Calipers', P, T, M['Caliper'], N, root)); a = src.index('def text('); exec(src[a:src.index("K.light((-3, 6.5, 3)")].replace('\n    pf =', '\npf =') if src[a-1] == '\n' and src[a-5:a] != '    ' else __import__('textwrap').dedent('    ' + src[a:src.index("K.light((-3, 6.5, 3)")]))
for o in [o for o in bpy.data.objects if o.type == 'FONT']: bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); o.parent = root; obs.append(o)
for o in obs:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
s = bpy.context.scene; s.unit_settings.system = 'METRIC'; bpy.data.orphans_purge(do_recursive=True); f = os.path.abspath(sys.argv[1]); bpy.ops.wm.save_as_mainfile(filepath=f, compress=True, relative_remap=True); print('source', tot, os.path.getsize(f))
