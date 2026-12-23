# 5-gallon returnable water jug: the high-detail source (.blend, UVs, for Unreal later) and the three browser
# models made from the same outline (cap: cap_shape.py, bottom: base_shape.py): jug-hi / jug-mid / jug-lo (.glb).
# Run: ../v/bin/python make_jug_set.py        (writes next to this script; pictures: render_jug.py)
# Sizes are the game's own (scene.js bGeo / capGeo): body .3255 m across, neck lip at .60 m, cap centre at .62 m
# (cap .588 to .65), base centre on the floor at the origin. 1 unit = 1 m, Z up here, Y up in the GLBs.
import bpy, math, os, sys
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D)
from cap_shape import cap as cap_shape            # the one cap, shared with the caps folder
from base_shape import base, floor                # the moulded bottom
R = .16275                                    # body radius
RIBS = (.13, .19, .29, .35)                   # four pressed-in ribs, in two pairs
RIB_D, RIB_H = .011, .015                     # rib depth, half height
CAPY = .62                                    # the cap's own origin (its pivot in the game)
pi = math.pi

# ---- outline pieces: lists of (radius, height); 'X' marks a hard crease at the point before it
def groove(z, n, d=RIB_D, h=RIB_H, r=R):      # n points through one rounded rib (edges included)
    return [(r - d * (.5 + .5 * math.cos(pi * u)), z + h * u) for u in [-1 + 2 * k / (n - 1) for k in range(n)]]
HEEL = [(.134, 0), (.146, .0025), (.1565, .011), (.1615, .023), (R, .036)]
DOME = [(R, .405), (.1618, .424), (.158, .441), (.1495, .4605), (.1365, .4775), (.1195, .4935), (.1, .507), (.0795, .519), (.0632, .5295), (.0535, .5395), (.049, .549)]
NECK = [(.049, .553), (.0555, .5555), (.0567, .558), (.0567, .564), (.0555, .5665), (.0485, .5695), (.0478, .592), (.0465, .5985), (.0445, .6), (.0425, .5985), (.0412, .59), (.0412, .55)]

def body_profile(lod):
    if lod == 'src':
        return HEEL + [p for z in RIBS for p in groove(z, 7)] + DOME + NECK
    if lod == 'hi':
        return [(.134, 0), (.153, .007), (R, .032)] \
            + [p for z in RIBS for p in ((R, z - RIB_H), (R - .0083, z - RIB_H * .34), (R - .0083, z + RIB_H * .34), (R, z + RIB_H))] \
            + [DOME[k] for k in (0, 2, 3, 4, 5, 6, 7, 8, 10)] + [NECK[k] for k in (0, 2, 3, 5, 7, 8, 9, 11)]
    if lod == 'mid':                          # each pair of ribs is a W: edge, groove, peak, groove, edge
        w = lambda a, b: [(R, a - .014), (R - .010, a), 'X', (R, (a + b) / 2), (R - .010, b), 'X', (R, b + .014)]
        return [(.138, 0), (.1535, .0075), (R, .034)] + w(.13, .19) + w(.29, .35) + [DOME[k] for k in (0, 3)] + [DOME[6], DOME[9], (.0478, .6), 'X', (0, .6)]
    return [(.143, 0), (R, .024), DOME[0], DOME[4], DOME[9], (.0478, .6)]          # lo: in racks, always capped

def water_profile(lod):                       # 4 mm inside the wall, up into the shoulder
    i = .004; r = R - i
    if lod in ('src', 'hi'):
        w = lambda a, b: [(r, a - .015), (r - RIB_D, a), (r, (a + b) / 2), (r - RIB_D, b), (r, b + .015)]   # V ribs, two to a pair
        ribs = [p for z in RIBS for p in groove(z, 5, r=r)] if lod == 'src' else w(.13, .19) + w(.29, .35)
        return [(0, .0462)] + [(q, floor(q) + .0042) for q in (.048, .070, .092, .110, .124)] + [(.134, .005), (.151, .012), (r, .034)] + ribs + [(p[0] - i, p[1] - .002) for p in (DOME[0], DOME[2], DOME[3], DOME[4])] + [(.1055, .499), 'X', (0, .499)]
    return [(0, .0462), (.055, .0418), (.095, .0272), (.136, .005), (R - .012, .03), (R - .012, .405), (.1345, .4745), (.1055, .497), 'X', (0, .497)]

def lathe(name, prof, seg, mat, fit=False, bottom=None):
    """Spin the outline. Normals are set by hand (rounded unless creased), so every version shades alike."""
    pts, crease = [], set()
    for p in prof:
        if p == 'X': crease.add(len(pts) - 1)
        else: pts.append(p)
    # a coarse ring's flats cut inside the true circle: grow it so its average width matches the round one
    grow = 2 / (1 + math.cos(pi / seg)) if fit else 1
    seg_n = []                                # each band's outward direction in the outline plane
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        l = math.hypot(r1 - r0, z1 - z0); seg_n.append(((z1 - z0) / l, -(r1 - r0) / l))
    def nrm(i, side):                         # the normal at ring i for the band below (0) / above (1)
        a = seg_n[max(0, i - 1)]; b = seg_n[min(len(seg_n) - 1, i)]
        r, z = pts[i]
        if r == 0: return seg_n[i if i == 0 else i - 1]
        if i in crease and abs(r - (R - .010)) > 1e-6: return b if side else a
        if i in crease: return b if side else a
        # a flat wall beside a rib, the heel or the shoulder keeps looking straight out: the bend stays in the rib
        if z == 0: return (0, -1)             # it stands on this ring: the heel rolls round into the bottom
        if abs(r - R) < 1e-6: return (1, 0)
        n = (a[0] + b[0], a[1] + b[1]); l = math.hypot(*n) or 1; return (n[0] / l, n[1] / l)
    v, rings = [], []
    for r, z in pts:
        if r == 0: rings.append([len(v)]); v.append((0, 0, z))
        else:
            rings.append(list(range(len(v), len(v) + seg)))
            v += [(r * grow * math.cos(2 * pi * k / seg), r * grow * math.sin(2 * pi * k / seg), z) for k in range(seg)]
    # UVs: the wall is one strip (top part of the square), end faces are flat discs below it
    arc = [0]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]): arc.append(arc[-1] + math.hypot(r1 - r0, z1 - z0))
    lo_end = next((i for i, (r, z) in enumerate(pts) if i and seg_n[i - 1][1] > -.9), 1) - 1
    hi_end = len(pts) - 1
    while pts[-1][0] == 0 and hi_end > 0 and seg_n[hi_end - 1][1] > .9: hi_end -= 1
    lo_end = lo_end if pts[0][0] == 0 else 0
    rmax = max(p[0] for p in pts)
    def uv(b, i, k):                          # band b, ring i, step k (may be seg)
        t = 2 * pi * k / seg; r = pts[i][0] / rmax * .175
        if b < lo_end: return (.2 + r * math.cos(t), .2 + r * math.sin(t))
        if b >= hi_end: return (.6 + r * math.cos(t), .2 + r * math.sin(t))
        a0, a1 = arc[lo_end], arc[hi_end]
        return (.01 + .98 * k / seg, .4 + .59 * (arc[i] - a0) / (a1 - a0))
    faces, ln, lu = [], [], []
    def add(b, cs):                           # cs: (ring, step, side) corners
        faces.append([rings[i][k % seg] if len(rings[i]) > 1 else rings[i][0] for i, k, s in cs])
        for i, k, s in cs:
            nr, nz = nrm(i, s); t = 2 * pi * k / seg; ln.append((nr * math.cos(t), nr * math.sin(t), nz)); lu.append(uv(b, i, k))
    for b in range(len(pts) - 1):
        A, B = pts[b][0], pts[b + 1][0]
        if A == 0 or B == 0:
            i = b + 1 if A == 0 else b; s = 0 if A == 0 else 1
            flat = abs(pts[b][1] - pts[b + 1][1]) < 1e-6
            order = range(seg - 1, -1, -1) if A == 0 else range(seg)
            if flat and seg <= 24: add(b, [(i, k, s) for k in order])          # a flat end is one face (fewest triangles)
            else:
                for k in range(seg):
                    m = (b if A == 0 else b + 1, k + .5, s)
                    c = [(i, k + 1, s), (i, k, s)] if A == 0 else [(i, k, s), (i, k + 1, s)]
                    n0 = len(faces); faces.append([rings[m[0]][0]] + [rings[x[0]][x[1] % seg] for x in c])
                    for ii, kk, ss in [m] + c:
                        nr, nz = nrm(ii, ss); t = 2 * pi * kk / seg
                        if pts[ii][0] == 0: nr, nz = 0, (1 if nz > 0 else -1)
                        ln.append((nr * math.cos(t), nr * math.sin(t), nz)); lu.append(uv(b, ii, kk))
        else:
            for k in range(seg): add(b, [(b, k, 1), (b, k + 1, 1), (b + 1, k + 1, 0), (b + 1, k, 0)])
    if bottom:                                # the moulded bottom, sewn to the wall's lowest ring
        W, G, C = base(bottom, [v[i] for i in rings[0]]); at = {tuple(round(c, 6) + 0. for c in v[i]): i for i in rings[0]}; ids = []
        for p in W:
            i = at.get(tuple(round(c, 6) + 0. for c in p))
            if i is None: i = len(v); v.append(p)
            ids.append(i)
        for f in G: faces.append([ids[i] for i in f]); lu += [(.2 + .175 * W[i][0] / rmax, .2 - .175 * W[i][1] / rmax) for i in f]
        ln += C
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], faces); m.update()
    u = m.uv_layers.new(name='UVMap')
    for k, x in enumerate(lu): u.data[k].uv = x
    m.shade_smooth(); m.normals_split_custom_set(ln)
    m.materials.append(mat)
    o = bpy.data.objects.new(name, m); return o

def material(name, hexc, rough, alpha=1.0, metal=0.0):
    # the game (three.js r128) uses its hex colours as plain linear numbers, so a game colour goes in as hex / 255
    c = [int(hexc[k:k + 2], 16) / 255 for k in (1, 3, 5)] if isinstance(hexc, str) else hexc
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha
    m.use_backface_culling = True; m.diffuse_color = (*c, alpha)
    if alpha < 1: m.surface_render_method = 'BLENDED'
    return m

def dirt(name, seg, rings, mat):
    """Dried muck left in the bottom of a dirty return: an uneven crust sitting just inside the wall."""
    import random; rnd = random.Random(4)
    v, f, uvs = [], [], []
    w = [rnd.uniform(-1, 1) for _ in range(6)]
    def h(t, q): return .016 + (.008 + .030 * (.5 + .5 * math.sin(t + .6)) + .006 * math.sin(3 * t + w[0] * 3) + .004 * math.sin(5 * t + w[1] * 3)) * q ** 5 + .0025 * math.sin(4 * t + 9 * q) * q
    v.append((0, 0, floor(0) + .0014)); uvs.append((.5, .5))
    for j in range(1, rings + 1):
        q = j / rings
        for k in range(seg):
            t = 2 * pi * k / seg; z = max(h(t, q), floor(.1375 * q) + .0012 + .0012 * math.sin(5 * t + 7 * q))
            top = R - .0018 if z > .036 else .1375 + (R - .0018 - .1375) * max(0, min(1, (z - .004) / .032)) ** .5
            r = top * q; v.append((r * math.cos(t), r * math.sin(t), z)); uvs.append((.5 + .48 * q * math.cos(t), .5 + .48 * q * math.sin(t)))
    for k in range(seg): f.append((0, 1 + k, 1 + (k + 1) % seg))
    for j in range(rings - 1):
        a, b = 1 + j * seg, 1 + (j + 1) * seg
        for k in range(seg): n = (k + 1) % seg; f.append((a + k, b + k, b + n, a + n))
    # the side you see through the wall
    base = len(v)
    out = 1 + (rings - 1) * seg
    for k in range(seg):
        t = 2 * pi * k / seg; v.append((.1375 * math.cos(t), .1375 * math.sin(t), .0045)); uvs.append((.5 + .5 * math.cos(t), .5 + .5 * math.sin(t)))
    for k in range(seg): n = (k + 1) % seg; f.append((base + k, base + n, out + n, out + k))
    prev = base                               # and its underside, seen through the clear bottom
    for q in (.8, .55, .3):
        b = len(v)
        for k in range(seg): t = 2 * pi * k / seg; r = .1375 * q; v.append((r * math.cos(t), r * math.sin(t), floor(r) + .0008)); uvs.append((.5 + .5 * q * math.cos(t), .5 + .5 * q * math.sin(t)))
        for k in range(seg): n = (k + 1) % seg; f.append((prev + k, b + k, b + n, prev + n))
        prev = b
    f.append(tuple(prev + k for k in range(seg - 1, -1, -1)))
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.update(); u = m.uv_layers.new(name='UVMap')
    for l in m.loops: u.data[l.index].uv = uvs[l.vertex_index]
    m.shade_smooth(); m.materials.append(mat); return bpy.data.objects.new(name, m)

def cap_object(name, level, mat, peel=False, inside=None):
    W, G, C = cap_shape(level, inside, peel); m = bpy.data.meshes.new(name); m.from_pydata(W, [], G); m.update()
    m.shade_smooth(); m.normals_split_custom_set(C); m.materials.append(mat); m.uv_layers.new(name='UVMap'); return bpy.data.objects.new(name, m)
def unwrap(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.unit_settings.system = 'METRIC'
CLEAR = material('ClearPlasticBlue', (.22, .55, .90), .06, .34); CLEAR.use_backface_culling = False   # the far wall and its ribs show through
WATER = material('WaterBlue', (.06, .30, .76), .06, .8)
CAPM = material('CapPlasticWhite', '#f4f6f7', .45)      # all caps are white
MUD = material('DriedDirt', (.11, .06, .018), .9)
blue = material('CapPlasticBlue', (.03, .16, .62), .35); blue.use_fake_user = True       # not used, kept in the source
film = material('ClearPlasticDirty', (.24, .175, .08), .45, .5); film.use_backface_culling = False; film.use_fake_user = True   # the wall of a dirty return

def draw_order(path):
    """List water and dirt before the see-through body in the file: three.js draws equal-distance things in that order."""
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[20 + n:]
    j['scenes'][0]['nodes'].sort(key=lambda i: ('Water', 'Dirt', 'Body', 'Cap').index(j['nodes'][i]['name'].split('_')[1]))
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(path, 'wb').write(b[:8] + struct.pack('<II', 20 + len(t) + len(rest), len(t)) + b[16:20] + t + rest)

def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
SEG = {'src': (48, 48, 32), 'hi': (28, 20, 20), 'mid': (12, 12, 12), 'lo': (12, 10, 0)}
LABEL = {'src': 'Source', 'hi': 'LOD0', 'mid': 'LOD1', 'lo': 'LOD2'}
for lod in ('src', 'hi', 'mid', 'lo'):
    b, c, w = SEG[lod]; fit = lod in ('mid', 'lo'); s = {'src': '', 'hi': '_hi', 'mid': '_mid', 'lo': '_lo'}[lod]
    objs = []
    # (water and dirt first: three.js draws see-through things at the same distance in file order, so they land behind the wall)
    if w: objs.append(lathe('Jug_Water' + s, water_profile(lod), w, WATER, fit))
    if lod in ('src', 'hi'): objs.append(dirt('Jug_Dirt' + s, *((48, 8) if lod == 'src' else (28, 3)), MUD))
    objs.append(lathe('Jug_Body' + s, body_profile(lod), b, CLEAR, fit, bottom=lod))
    cap = cap_object('Jug_Cap' + s, lod, CAPM); objs.append(cap)
    col = bpy.data.collections.new('Jug_' + LABEL[lod]); sc.collection.children.link(col)
    for o in objs: col.objects.link(o)
    cap.location = (0, 0, CAPY)
    unwrap(cap)
    if lod in ('src', 'hi'): unwrap(objs[1])   # (the dirt)
    if lod != 'src':
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=f'{D}/jug-{lod}.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_extras=False)
        draw_order(f'{D}/jug-{lod}.glb')
    print(lod, {o.name: tris(o) for o in objs}, 'total', sum(map(tris, objs)))
col = bpy.data.collections.new('Jug_CapPeeled'); sc.collection.children.link(col)     # the cap with its tab pulled up, for close-ups
o = cap_object('Jug_CapPeeled', 'src', CAPM, peel=True); col.objects.link(o); o.location = (0, 0, CAPY); unwrap(o)
c = bpy.context.view_layer.layer_collection.children['Jug_CapPeeled']; c.hide_viewport = True; col.hide_render = True
for lod in ('hi', 'mid', 'lo'):                # LODs are kept in the file, hidden: same spot as the source
    c = bpy.context.view_layer.layer_collection.children['Jug_' + LABEL[lod]]; c.hide_viewport = True; c.collection.hide_render = True
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=f'{D}/jug-source.blend', compress=True)
