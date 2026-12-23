# Tips loose caps into the hopper and into a scrap bin (Blender's own physics) and writes where they come to rest: cap_heaps.json.
# make_caps.py builds the heaps from that file. Only needed again if a bin or the cap's size changes:  python tip_caps.py
import bpy, math, random, json, os, sys
from mathutils import Matrix, Euler, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); R_, LO, HI_ = .0555, -.0335, .0205      # the cap: radius, bottom, top (its tab is left out)
def body(o, kind, shape, grip):
    bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.friction = grip; b.restitution = .05; b.use_margin = True; b.collision_margin = .0008; return b
def slab(p, n, grip=.8):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((12, 12, .4, 1))); o.matrix_world = Matrix.Translation(p) @ V(n).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Translation((0, 0, -.2)); body(o, 'PASSIVE', 'BOX', grip)
def cap_body(sc, sc_, grip, loc, turn):
    n = 14; me = bpy.data.meshes.get('cap')
    if not me: me = bpy.data.meshes.new('cap'); me.from_pydata([(R_ * sc_ * math.cos(2 * math.pi * k / n), R_ * sc_ * math.sin(2 * math.pi * k / n), z * sc_) for z in (LO, HI_) for k in range(n)], [], [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)])
    o = bpy.data.objects.new('cap', me); sc.collection.objects.link(o); o.rotation_mode = 'QUATERNION'; o.location = loc; o.rotation_quaternion = turn
    b = body(o, 'ACTIVE', 'CONVEX_HULL', grip); b.mass = .05; b.linear_damping = .1; b.angular_damping = .3; return o
def where(o, dg): m = o.evaluated_get(dg).matrix_world; return [round(t, 4) for t in (*m.translation, *m.to_quaternion())]
def tip(count, sc_, walls, floor, spread, top, seed, grip, frames=420):
    """walls: four (point, inward normal); floor: height; caps fall from above the middle, a few at a time."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = random.Random(seed)
    bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 12; w.solver_iterations = 20; w.point_cache.frame_end = frames
    for p, n in walls + [((0, 0, floor), (0, 0, 1))]: slab(p, n, grip)
    caps = []; many = spread[0] > .25; per = 9 if many else 1
    for k in range(count):
        i = k % per; loc = ((i % 3 - 1) * .3 + r.uniform(-.05, .05), (i // 3 - 1) * .3 + r.uniform(-.05, .05), top + (k // per) * .24) if many else (r.uniform(-.3, .3) * spread[0], r.uniform(-.3, .3) * spread[1], top + k * .2 * sc_)
        caps.append(cap_body(sc, sc_, grip, loc, Euler((r.choice((0, math.pi)) + r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 6.28))).to_quaternion()))
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); out = [c for c in (where(o, dg) for o in caps) if floor < c[2] < floor + 2 and max(abs(c[0]), abs(c[1])) < 1]          # (now and then one gets squeezed out through a wall)
    z = [c[2] for c in out]; print(len(out), 'caps rest between', min(z), 'and', max(z)); return out
def surface(P):
    """How high the pile stands: the top cap of every square of a grid, on average."""
    g = {}
    for x, y, z, *_ in P: k = (math.floor(x / .17), math.floor(y / .17)); g[k] = max(g.get(k, 0), z)
    return sum(g.values()) / len(g) if g else 0
def drain(P, sc_, walls, targets, grip, stages=60, frames=55):
    """The same pile sinking: again and again the lowest caps are taken away and the rest slides down. Where they are when the pile has come down to each of the heights."""
    out = {}; todo = sorted(targets, reverse=True)
    for n in range(stages):
        low = sorted(P, key=lambda c: c[2]); P = low[max(2, len(P) // 11):]
        bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 12; w.solver_iterations = 20; w.point_cache.frame_end = frames
        for p, q in walls + [((0, 0, 0), (0, 0, 1))]: slab(p, q, grip)
        caps = [cap_body(sc, sc_, grip, c[:3], c[3:]) for c in P]
        for f in range(1, frames + 1): sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get(); P = [c for c in (where(o, dg) for o in caps) if 0 < c[2] < 1.4 and max(abs(c[0]), abs(c[1])) < .74]; h = surface(P); print('stage', n, len(P), 'caps, height', round(h, 3))
        while todo and h <= todo[0]: out[todo.pop(0)] = P
        if not todo: break
    return out
# hopper (heights from the bin's bottom): tipped full to just under the rim (1.33), gently domed; then run out to the lower levels
s = (.7425 - .212) / 1.3; l = math.hypot(1, s); W = [((x * .2, y * .2, 0), (-x / l, -y / l, s / l)) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
FILE = os.path.join(HERE, 'cap_heaps.json'); LEVELS = {'75': .94, '50': .66, '25': .38, '10': .22}
OLD = {} if 'all' in sys.argv or not os.path.exists(FILE) else json.load(open(FILE))      # what is there is kept: 'all' tips everything again, otherwise only the hopper's lower levels are worked out anew
P = OLD.get('hopper', {}).get('100')
if not P:
    P = tip(460, 1.5, W, 0, (.55, .55), 1.6, 5, .5, 560)
    P = [c for c in P if c[2] < 1.265 - .11 * (max(abs(c[0]), abs(c[1])) / .7) ** 2]      # what stands too high is struck off
H = {'100': P}; json.dump({**OLD, 'hopper': H}, open(FILE, 'w')); print('full', len(P), round(surface(P), 3)); D = drain(P, 1.5, W, LEVELS.values(), .12); H.update({k: D[h] for k, h in LEVELS.items()})
W = [((.232, 0, 0), (-1, 0, 0)), ((-.232, 0, 0), (1, 0, 0)), ((0, .152, 0), (0, -1, 0)), ((0, -.152, 0), (0, 1, 0))]
for seed in range(20, 90) if not OLD else ():                              # until they lie well: none above the rim, one near the middle on top the right way up (that one is torn)
    S = tip(16, 1.4, W, 0, (.17, .07), .5, seed, .4, 300); hi = sorted(S, key=lambda c: -c[2]); up = lambda c: 1 - 2 * (c[4] ** 2 + c[5] ** 2)
    ok = [k for k, c in enumerate(hi[:5]) if up(c) > .75 and abs(c[0]) < .1]
    if len(S) == 16 and hi[0][2] < .315 and ok: print('seed', seed, 'torn: number', ok, 'from the top'); break
json.dump({'hopper': H, 'scrap': OLD.get('scrap') or S}, open(FILE, 'w'))
