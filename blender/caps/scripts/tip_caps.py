# Tips loose caps into the hopper and into a scrap bin (Blender's own physics) and writes where they come to rest: cap_heaps.json.
# make_caps.py builds the heaps from that file. Only needed again if a bin or the cap's size changes:  python tip_caps.py
import bpy, math, random, json, os
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); R_, LO, HI_ = .0555, -.0335, .0205      # the cap: radius, bottom, top (its tab is left out)
def tip(count, sc_, walls, floor, spread, top, seed, grip, frames=420):
    """walls: four (point, inward normal); floor: height; caps fall from above the middle, a few at a time."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; r = random.Random(seed)
    bpy.ops.rigidbody.world_add(); w = sc.rigidbody_world; w.substeps_per_frame = 12; w.solver_iterations = 20; w.point_cache.frame_end = frames
    def body(o, kind, shape):
        bpy.context.view_layer.objects.active = o; bpy.ops.rigidbody.object_add(type=kind); b = o.rigid_body; b.collision_shape = shape; b.friction = grip; b.restitution = .05; b.use_margin = True; b.collision_margin = .0008; return b
    for p, n in walls + [((0, 0, floor), (0, 0, 1))]:
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((12, 12, .4, 1))); o.matrix_world = Matrix.Translation(p) @ V(n).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Translation((0, 0, -.2)); body(o, 'PASSIVE', 'BOX')
    n = 14; me = bpy.data.meshes.new('cap'); me.from_pydata([(R_ * sc_ * math.cos(2 * math.pi * k / n), R_ * sc_ * math.sin(2 * math.pi * k / n), z * sc_) for z in (LO, HI_) for k in range(n)], [], [list(range(n))[::-1], list(range(n, 2 * n))] + [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)])
    caps = []
    for k in range(count):
        o = bpy.data.objects.new('cap', me); sc.collection.objects.link(o); per = 3 if spread[0] > .25 else 1; a = 2 * math.pi * (k % per) / per + k
        o.location = (spread[0] * .62 * math.cos(a) * (per > 1) + r.uniform(-.3, .3) * spread[0] * (1 if per == 1 else .5), spread[1] * .62 * math.sin(a) * (per > 1) + r.uniform(-.3, .3) * spread[1] * (1 if per == 1 else .5), top + (k // per) * .2 * sc_)
        o.rotation_euler = (r.choice((0, math.pi)) + r.uniform(-.7, .7), r.uniform(-.7, .7), r.uniform(0, 6.28)); b = body(o, 'ACTIVE', 'CONVEX_HULL'); b.mass = .05; b.linear_damping = .1; b.angular_damping = .3; caps.append(o)
    for f in range(1, frames + 1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in caps:
        m = o.evaluated_get(dg).matrix_world; q = m.to_quaternion(); out.append([round(t, 4) for t in (*m.translation, *q)])
    out = [c for c in out if floor < c[2] < floor + 1 and max(abs(c[0]), abs(c[1])) < 1]          # (now and then one gets squeezed out through a wall)
    z = [c[2] for c in out]; print(len(out), 'caps rest between', min(z), 'and', max(z)); return out
# hopper (heights from the bin's bottom): sloping sides; the physics starts a third of the way up, nobody sees below that
s = (.7425 - .212) / 1.3; l = math.hypot(1, s); W = [((x * .2, y * .2, 0), (-x / l, -y / l, s / l)) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
H = tip(158, 1.5, W, .36, (.27, .27), 1.5, 5, .8)
W = [((.232, 0, 0), (-1, 0, 0)), ((-.232, 0, 0), (1, 0, 0)), ((0, .152, 0), (0, -1, 0)), ((0, -.152, 0), (0, 1, 0))]
for seed in range(20, 90):                              # until they lie well: none above the rim, one near the middle on top the right way up (that one is torn)
    S = tip(16, 1.4, W, 0, (.17, .07), .5, seed, .4, 300); hi = sorted(S, key=lambda c: -c[2]); up = lambda c: 1 - 2 * (c[4] ** 2 + c[5] ** 2)
    ok = [k for k, c in enumerate(hi[:5]) if up(c) > .75 and abs(c[0]) < .1]
    if len(S) == 16 and hi[0][2] < .315 and ok: print('seed', seed, 'torn: number', ok, 'from the top'); break
json.dump({'hopper': H, 'scrap': S}, open(os.path.join(HERE, 'cap_heaps.json'), 'w'))
