"""The detailed car as a .blend: every panel and part thinned a little, normals kept, real names, wheels at their axles."""
exec(open('game.py').read().split('# ---- thinned skin')[0]); from mathutils import kdtree
sh = open('shoot.py').read(); a = sh.index('G = K.glass'); b = sh.index('def plate(name'); exec(sh[a:b]); M['PlateF'] = M['PlateR'] = K.pmat('Plate', (.86, .87, .88), .35)
RATIO = .125; SKIN = {'Paint', 'Glass', 'GlassDark', 'Cladding', 'LampGlass', 'LampRed'}; total = 0
def renorm(Q, t, P, N):
    """every new corner blends the old normals round it that suit its own face"""
    kd = kdtree.KDTree(len(P)); [kd.insert(p, i) for i, p in enumerate(P.tolist())]; kd.balance(); R_ = [(lambda r: (r + [r[0]] * 8)[:8])(kd.find_n(q, 8)) for q in Q.tolist()]
    near = np.array([[x[1] for x in r] for r in R_]); W_ = np.array([[1 / (x[2] + 2e-4)**2 for x in r] for r in R_]); fn = unit(np.cross(Q[t[:, 1]] - Q[t[:, 0]], Q[t[:, 2]] - Q[t[:, 0]])); C = N[near[t]]; d = np.einsum('ijkl,il->ijk', C, fn); w = W_[t] * (d > d.max(2, keepdims=True) - .12); return unit((C * w[..., None]).sum(2))
def make(name, mat, P, T, N, ratio, parent=None):
    global total
    n = max(int(len(T) * ratio), 60)
    if len(T) > 200: Q, t = bdec(P, T, n, .00005); C = renorm(Q, t, P, N)
    else: Q, t, C = P, T, N[T]
    m = bpy.data.meshes.new(name); m.from_pydata(K.B(Q).tolist(), [], t.tolist()); m.materials.append(M[mat]); m.shade_smooth(); m.normals_split_custom_set(K.B(C.reshape(-1, 3)).tolist()); o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.parent = parent; total += len(t)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT'); return o
HP = [(g, m, np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)) for g, m, P, T, N in np.load('parts.npy', allow_pickle=True)]
root = bpy.data.objects.new('Minivan', None); bpy.context.scene.collection.objects.link(root); G = {}
def side_split(P, T, N):
    c = P[T][:, :, 0].mean(1); return [(s, T[c * k > 0]) for s, k in (('Left', 1), ('Right', -1))]
NAME = dict(DoorL='FrontDoor', DoorRL='SlidingDoor', body='Body')
for g, m, P, T, N in HP:
    for s, t in (side_split(P, T, N) if g != 'body' else [('', T)]):
        if len(t): Q, t2, n2 = compact(P, t, N); G.setdefault((NAME[g] + s, m), []).append((Q, t2, n2))
for (g, m), l in G.items():
    n = 0; Ps, Ts, Ns = [], [], []
    for P, T, N in l: Ps.append(P); Ts.append(T + n); Ns.append(N); n += len(P)
    make(f'{g}_{m}', m, np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns), RATIO if m in SKIN or m == 'CabinDark' else RATIO * 1.6, root)
W = {}
for m, P, T, N in np.load('wheel.npy', allow_pickle=True): W.setdefault(m, []).append((np.asarray(P, float), np.asarray(T, int), np.asarray(N, float)))
cal = np.load('caliper.npy', allow_pickle=True); first = {}
for n, sx, z in (('FrontLeft', 1, S.ZF), ('FrontRight', -1, S.ZF), ('RearLeft', 1, S.ZR), ('RearRight', -1, S.ZR)):
    e = bpy.data.objects.new('Wheel' + n, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = K.B(np.array([.782 * sx, S.RW, z])); e.rotation_euler = (0, 0, 0 if sx > 0 else np.pi)
    for m, l in W.items():
        if m not in first:
            k = 0; Ps, Ts, Ns = [], [], []
            for P, T, N in l: Ps.append(P); Ts.append(T + k); Ns.append(N); k += len(P)
            first[m] = make('Wheel' + n + '_' + m, m, np.concatenate(Ps), np.concatenate(Ts), np.concatenate(Ns), .50 if m == 'RimFace' else .30, e); first[m].data.name = 'Wheel_' + m
        else: o = bpy.data.objects.new('Wheel' + n + '_' + m, first[m].data); bpy.context.scene.collection.objects.link(o); o.parent = e
    P, T = np.asarray(cal[0], float) @ rot('x', 1.5 if z > 0 else -1.5).T * [sx, 1, 1], np.asarray(cal[1], int)[:, ::sx]; c = make('Caliper' + n, 'Caliper', P, T, fnorm(P, T), 1, root); c.location = e.location
Ink = K.pmat('Ink', (.02, .05, .16), .5)
for w_, sg in (('PlateF', 1), ('PlateR', -1)):              # plate letters as real meshes
    P = next(P for g, m, P, T, N in HP if m == w_); c = P.mean(0); up = unit(P[P[:, 1] > c[1] + .06].mean(0) - P[P[:, 1] < c[1] - .06].mean(0)); r = np.array([sg, 0, 0.]); n = np.cross(r, up)
    for t, sz, dy in (('KJ 7316', .078, -.008), ('WATER WORKS', .018, .056)):
        q = bpy.data.curves.new('T', 'FONT'); q.body = t; q.size = sz; q.align_x = q.align_y = 'CENTER'; q.extrude = .0008; q.resolution_u = 3; o = bpy.data.objects.new(w_ + '_Text', q); bpy.context.scene.collection.objects.link(o); q.materials.append(Ink)
        from mathutils import Matrix
        A = K.B(np.array([r, up, n])); o.matrix_world = Matrix(np.column_stack([np.vstack([A.T, [0, 0, 0]]), [*K.B(c + n * .0022 + up * dy), 1]]).tolist())
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='MESH'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT'); o.parent = root
import shutil
OUT = '../out/minivan-source.blend'; NEUTRAL = '/dev/shm/minivan-source.blend'            # saved from a neutral place: a .blend remembers its own path
bpy.context.scene.render.filepath = '//'; bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=NEUTRAL, compress=True); shutil.move(NEUTRAL, OUT); print('source', total, os.path.getsize(OUT) / 1e6)
