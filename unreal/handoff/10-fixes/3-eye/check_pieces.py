"""Blender, background: the simulated poses put on the real pieces.  blender -b --factory-startup --python check_pieces.py -- <folder>
1. do ring, pins or lids run into the fixed mount or the eyeball  2. does the lead's spot see the whole iris, old code against new  3. pictures"""
import bpy, sys, math, numpy as np
D = sys.argv[sys.argv.index('--') + 1]; sys.path.insert(0, D)
from mathutils import Vector as V, Quaternion as Q
from mathutils.bvhtree import BVHTree
from watcher_aim import *; import test_aim as T
P = np.load(D + '/parts.npz'); bq = lambda q: Q((q[3], q[0], q[1], q[2])); hx = qa(X, 1.05); lx = qa(X, -1.05); N = dict(head='WatcherEye_Head', up='WatcherEye_LidUpper', lo='WatcherEye_LidLower', ball='WatcherEye_Ball', mount='WatcherEye')
TR = {k: BVHTree.FromPolygons([V(p) for p in P[n + '.v']], [tuple(int(i) for i in t) for t in P[n + '.t']]) for k, n in N.items()}
Vt = {k: P[n + '.v'] for k, n in N.items()}
def posed(k, q): M = np.array(bq(q).to_matrix()); v = Vt[k] @ M.T; return BVHTree.FromPolygons([V(p) for p in v], [tuple(int(i) for i in t) for t in P[N[k] + '.t']])
def sees(head, ball, eye, op=1.05, rad=57.1, depth=133.3):
    """share of the rim of the iris the spot `eye` sees past lids and ring"""
    n = 0; parts = [(TR['head'], bq(head).inverted()), (TR['up'], bq(qmul(head, qa(X, op))).inverted()), (TR['lo'], bq(qmul(head, qa(X, -op))).inverted())]
    for k in range(32):
        a = math.pi * k / 16; p = bq(ball) @ V((rad * math.cos(a), depth, rad * math.sin(a))); w = eye - p; ok = w.dot(p) > 0
        for t, i in parts:
            if ok and t.ray_cast(i @ p, (i @ w).normalized(), w.length)[0] is not None: ok = False
        n += ok
    return n / 32
def look(d):                                  # the old code: MakeFromYZ(d, up)
    from mathutils import Matrix
    y = V(d); x = y.cross(V((0, 0, 1))).normalized(); z = x.cross(y); return tuple((lambda q: (q.x, q.y, q.z, q.w))(Matrix((x, y, z)).transposed().to_quaternion()))
SPOTS = dict(front=(800 - 335, 1300 - 529), right_side=(800 - 634, 1300 + 401), left_side=(800 + 634, 1300 - 401), behind=(800 + 335, 1300 + 529), beneath=(800, 1300), far_behind=(1300, 2090))
if __name__ == '__main__':
    say = lambda *a: print('CHECK', *a)
    H = Aim().hung; print()
    for n, s in SPOTS.items():
        d = T.way(*s) if n != 'beneath' else (0, -1e-4, -1); d = unit(d); eye = V((s[0] - 800, s[1] - 1300, 162.5 - 720)); A = Aim(); [A.tick(d, True, 1 / 60) for _ in range(600)]
        say(f'{n:11s} lead at {s}: iris seen  old {sees(H, look(d), eye):4.0%}  new {sees(A.head, A.ball(), eye):4.0%} | pupil old {sees(H, look(d), eye, rad=30, depth=129):4.0%} new {sees(A.head, A.ball(), eye, rad=30, depth=129):4.0%}')
    tot = [0, 0, 0]; worst = 1
    for i in range(-15, 16):
        for j in range(-15, 6):
            s = (800 + i * 150 + 3, 1300 + j * 150 + 3); d = T.way(*s); eye = V((s[0] - 800, s[1] - 1300, 162.5 - 720)); A = Aim(); [A.tick(d, True, 1 / 20) for _ in range(120)]; a, b = sees(H, look(d), eye, rad=30, depth=129), sees(A.head, A.ball(), eye)
            tot[0] += 1; tot[1] += a > .99; tot[2] += b > .99; worst = min(worst, b)
    say(f'floor grid 45 x 30 m, {tot[0]} spots: whole PUPIL in the clear with the old code {tot[1]/tot[0]:.0%}; whole IRIS with the new code {tot[2]/tot[0]:.0%} (worst spot {worst:.0%})')
    runs = [('circle 6 m', T.circle(600, 650), 6), ('circle 25 m sprint', T.circle(2500, T.RUN), 12), ('sprint under', T.line(-700, 1305, 2300, 1305, T.RUN), 2.3), ('sprint under 2', T.line(-700, 1360, 2300, 1360, T.RUN), 2.3), ('side to side', lambda t: (2300, 1300) if int(t) % 2 else (-700, 1310), 6)]
    for n, p, secs in runs:
        A = T.run(n, p, secs, T.f60, settle=1, quiet=True); hit = {}; seen = 1; c = 0
        for t, h, b in A.poses[::3]:
            c += 1; at = {'head': h, 'up': qmul(h, hx), 'lo': qmul(h, lx)}; tr = {k: posed(k, q) for k, q in at.items()}; bt = posed('ball', b)
            for k in tr:
                if k == 'head' and tr[k].overlap(TR['mount']): hit['ring in mount'] = hit.get('ring in mount', 0) + 1
                if tr[k].overlap(bt): hit[k + ' in eyeball'] = hit.get(k + ' in eyeball', 0) + 1
            q = p(min(t, secs)); e = sees(h, b, V((q[0] - 800, q[1] - 1300, 162.5 - 720)))
            if t > .8: seen = min(seen, e)
        say(f'{n:18s} {c} poses, pieces touching: {hit or "none"}, least of the iris seen from where the lead is {seen:.0%}')
    say('as the lids open (0 to 1.05) they touch the eyeball:', any(posed(k, qa(X, s * a / 20 * 1.05)).overlap(TR['ball']) for a in range(21) for k, s in (('up', 1), ('lo', -1))))
    # pictures: from the lead's spot and from one spot in front of / behind the eye
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = sc.render.resolution_y = 420; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.light = 'STUDIO'; sc.view_settings.view_transform = 'Standard'
    col = dict(EyeWhite=(.85, .8, .7), EyeIris=(.75, .25, .05), EyeLidMetal=(.22, .25, .29), RoofSteelDark_005=(.08, .08, .09), GalvanisedSteel_003=(.55, .57, .6)); flip = np.array([1, -1, 1]) / 100
    def mat(n, c): m = bpy.data.materials.new(n); m.diffuse_color = (*c, 1); return m
    ob = {}
    for k, n in N.items():
        keep = P[n + '.m'] != list(P[n + '.s']).index('EyeCornea') if 'EyeCornea' in P[n + '.s'] else np.ones(len(P[n + '.t']), bool); f = P[n + '.t'][keep]; me = bpy.data.meshes.new(k); me.from_pydata([tuple(p) for p in P[n + '.v'] * flip], [], [tuple(int(i) for i in t) for t in f])
        for s in P[n + '.s']: me.materials.append(mat(str(s), col.get(str(s), (.5, .5, .5))))
        me.polygons.foreach_set('material_index', P[n + '.m'][keep].astype(int)); ob[k] = bpy.data.objects.new(k, me); sc.collection.objects.link(ob[k]); ob[k].rotation_mode = 'QUATERNION'
    r = bpy.data.meshes.new('pupil'); bpy.ops.mesh.primitive_uv_sphere_add(radius=.29, location=(0, 0, 0)); pu = bpy.context.object; pu.scale = (1, .06, 1); pu.location = (0, -1.3, 0); bpy.ops.object.transform_apply(); pu.data.materials.append(mat('Pupil', (.01, .01, .01))); pu.parent = ob['ball']
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; bl = lambda q: Q((q[3], -q[0], q[1], -q[2]))
    import os; os.makedirs(D + '/pictures', exist_ok=True); files = []
    for n, s in SPOTS.items():
        d = unit(T.way(*s)) if n != 'beneath' else unit((0, -1e-4, -1)); A = Aim(); [A.tick(d, True, 1 / 60) for _ in range(600)]
        for tag, h, b in (('old', H, look(d)), ('new', A.head, A.ball())):
            for k, q in dict(head=h, up=qmul(h, hx), lo=qmul(h, lx), ball=b, mount=(0, 0, 0, 1)).items(): ob[k].rotation_quaternion = bl(q)
            for view, pos in (('lead', (s[0] - 800, s[1] - 1300, 210 - 720)), ('aside', (900, -500, -60))):
                c = V(pos) * .01; c.y = -c.y; cam.location = c; cam.rotation_euler = (V((0, 0, .1)) - c).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = 2 * math.atan(2.7 / c.length); f = f'{D}/pictures/{n}_{tag}_{view}.png'; sc.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
    W = 420; sheet = np.zeros((W * 4, W * len(SPOTS), 4), np.float32)
    for i, f in enumerate(files):
        im = bpy.data.images.load(f); a = np.array(im.pixels[:], np.float32).reshape(W, W, 4); a[..., :3] = np.where(a[..., 3:] > 0, a[..., :3], .75); a[..., 3] = 1; x, y = i // 4, (0, 1, 2, 3)[i % 4]; sheet[(3 - y) * W:(4 - y) * W, x * W:(x + 1) * W] = a; os.remove(f)
    im = bpy.data.images.new('s', W * len(SPOTS), W * 4); im.pixels = sheet.ravel(); im.filepath_raw = D + '/pictures/old_against_new.png'; im.file_format = 'PNG'; im.save(); say('pictures', ', '.join(SPOTS))
