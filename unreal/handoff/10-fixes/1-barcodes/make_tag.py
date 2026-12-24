"""Draws the lane tag (SM_0095_LaneTag) again as one picture on three flat plates, instead of 600 ink shapes 0.4 mm in front of them.
   "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python make_tag.py
Reads handoff/8-detail/fine.glb (the tag as it is in the game now). Writes T_LaneTag.png, SM_0095_LaneTag.glb and tag.json here. Changes nothing else.
The artwork is traced from the old shape itself, so arrow, bars and words stay exactly where they were."""
import bpy, bmesh, json, os, re, struct, zlib, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(H + '/../../..'); N = 'SM_0095_LaneTag'
PX, W, HT, SS = 4, 512, 4096, 4                    # pixels per mm, picture size, finer grid for soft edges
WHITE = (.50, .49, .46)                            # linear. Was .905 .905 .871 with 20% metal: brighter than any paper. This is a used label.
INK = (.02, .02, .02); BOLT = (.604, .631, .658)
ROWS = [(0, 476, None), (476, 675, None), (675, 1024, None)]      # filled in below: which plate's colour goes round it, so far-off (small) versions of the picture do not mix plates
TOP = {'white': 40., 'green': 500., 'yellow': 700.}               # mm from the top of the picture to the top of each plate

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R + '/handoff/8-detail/fine.glb')
o = next(o for o in bpy.data.objects if o.name == N); me = o.data; slot = re.sub(r'\.\d+$', '', me.materials[0].name)
ca = me.color_attributes[0]; col = [tuple(round(c, 2) for c in ca.data[p.loop_start].color[:3]) for p in me.polygons]
KIND = {(.9, .9, .87): 'white', (.91, .9, .87): 'white', (.01, .13, .04): 'green', (.91, .65, .01): 'yellow', (.01, .01, .01): 'ink', (.6, .63, .66): 'bolt'}
kind = [KIND.get(c) for c in col]; assert None not in kind, set(col)
co = np.array([v.co for v in me.vertices]) * 1000; box = [float(x) for x in (co.min(0)[0], -co.max(0)[1], co.min(0)[2], co.max(0)[0], -co.min(0)[1], co.max(0)[2])]
plate = {}
for k in TOP: z = co[[i for p, q in zip(me.polygons, kind) if q == k for i in p.vertices], 2]; plate[k] = (float(z.min()), float(z.max()))
def row(k, z): return TOP[k] + plate[k][1] - z                    # height on the tag (mm) -> mm down the picture
def of(z): return next(k for k, (a, b) in plate.items() if a - .01 <= z <= b + .01)

# ------------------------------------------------ the picture (worked out in linear light, saved as sRGB)
ink = np.zeros((HT * SS, W * SS), bool); S = PX * SS
for p, k in zip(me.polygons, kind):
    if k != 'ink': continue
    vs = co[list(p.vertices)]; w = of(vs[:, 2].mean()); q = np.c_[(vs[:, 0] + W / PX / 2) * S, [row(w, z) * S for z in vs[:, 2]]]
    for t in range(1, len(q) - 1):
        a, b, c = q[0], q[t], q[t + 1]; lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int); hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int)
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5); e = lambda u, v: (v[0] - u[0]) * (Y - u[1]) - (v[1] - u[1]) * (X - u[0])
        s = np.stack([e(a, b), e(b, c), e(c, a)]); ink[lo[1]:hi[1], lo[0]:hi[0]] |= (s >= 0).all(0) | (s <= 0).all(0)
cover = ink.reshape(HT, SS, W, SS).mean((1, 3), dtype='f4')[..., None]
base = np.empty((HT, W, 3), 'f4')
for (a, b, _), c in zip(ROWS, (WHITE, (.007, .133, .042), (.913, .651, .012))): base[a * PX:b * PX] = c
img = base * (1 - cover) + np.array(INK, 'f4') * cover
SW = 476.; img[int((SW - 5) * PX):int((SW + 5) * PX)] = BOLT      # a grey strip between two plates: the four small bolts take their colour from it
def srgb(x): return np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def png(path, a):
    a = (np.clip(srgb(a), 0, 1) * 255 + .5).astype('u1'); ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    raw = np.c_[np.zeros((a.shape[0], 1), 'u1'), a.reshape(a.shape[0], -1)].tobytes()
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', a.shape[1], a.shape[0], 8, 2, 0, 0, 0)) + ch(b'sRGB', b'\0') + ch(b'IDAT', zlib.compress(raw, 9)) + ch(b'IEND', b''))
png(H + '/T_LaneTag.png', img)

# ------------------------------------------------ the shape: the same plates and bolts, no ink shapes
m = me.copy(); b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); lay = b.faces.layers.int.new('k'); name = ['white', 'green', 'yellow', 'ink', 'bolt']
for f, k in zip(b.faces, kind): f[lay] = name.index(k)
bmesh.ops.delete(b, geom=[f for f in b.faces if f[lay] == 3], context='FACES'); uv = b.loops.layers.uv.new('UVMap')
for f in b.faces:
    k = name[f[lay]]
    for l in f.loops:
        x, z = l.vert.co.x * 1000, l.vert.co.z * 1000
        l[uv].uv = (.5 + x / 128, 1 - (SW + z % 1 * .5) / 1024) if k == 'bolt' else (.5 + x / 128, 1 - row(k, z) / 1024)
b.faces.layers.int.remove(lay); b.to_mesh(m); b.free()
for c in [c.name for c in m.color_attributes]: m.color_attributes.remove(m.color_attributes[c])
sc = bpy.data.scenes.new('tag'); bpy.context.window.scene = sc; o.name = 'old'; me.name = 'old'; q = bpy.data.objects.new(N, m); m.name = N; sc.collection.objects.link(q); m.materials[0].name = slot
bpy.ops.export_scene.gltf(filepath=f'{H}/{N}.glb', export_format='GLB', use_active_scene=True, export_yup=True, export_apply=False, export_animations=False, export_materials='EXPORT', export_image_format='NONE', export_extras=False)
tri = sum(len(p.vertices) - 2 for p in m.polygons); c2 = np.array([v.co for v in m.vertices]) * 100; nb = [float(round(x, 3)) for x in (c2.min(0)[0], -c2.max(0)[1], c2.min(0)[2], c2.max(0)[0], -c2.min(0)[1], c2.max(0)[2])]
json.dump(dict(mesh=N, slot=slot, box_cm=nb, old_box_cm=[round(x / 10, 3) for x in box], tris=tri, old_tris=sum(len(p.vertices) - 2 for p in me.polygons), picture=[W, HT], white=WHITE), open(H + '/tag.json', 'w'), indent=1)
print('TAG', open(H + '/tag.json').read(), 'ink share', round(float(cover.mean()), 4), 'barcode ink', round(float(cover[int(row('white', 557) * PX):int(row('white', 336) * PX), int(23 * PX):int(105 * PX)].mean()), 3))
