"""Offline checks of the new tag: blender -b --factory-startup --python check.py . Writes mips.png and side_by_side.png here."""
import bpy, os, re, json, math, numpy as np
C = os.path.dirname(os.path.abspath(__file__)); H = os.path.dirname(C); R = os.path.abspath(H + '/../../..'); N = 'SM_0095_LaneTag'; J = json.load(open(H + '/tag.json'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
im = bpy.data.images.load(H + '/T_LaneTag.png'); W, HT = im.size; a = np.empty(W * HT * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(HT, W, 4)[::-1, :, :3]      # row 0 = top, as stored (sRGB)
lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4); enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
mips = [lin(a)]
while min(mips[-1].shape[:2]) > 1: m = mips[-1]; mips.append((m[::2, ::2] + m[1::2, ::2] + m[::2, 1::2] + m[1::2, 1::2]) / 4)
def save(x, path): x = np.clip(x, 0, 1).astype('f4'); i = bpy.data.images.new('s', x.shape[1], x.shape[0]); i.pixels.foreach_set(np.dstack([x[::-1], np.ones(x.shape[:2], 'f4')]).ravel()); i.filepath_raw = path; i.file_format = 'PNG'; i.save()
save(np.concatenate([np.repeat(np.repeat(enc(m), 2 ** k, 0), 2 ** k, 1)[160:1820:2, ::2] for k, m in enumerate(mips[:7])], 1), C + '/mips.png')
# ---- the same names, slots, box, facing after reading the file back; the texture's inside-plate spill at small sizes
def bring(f): 
    b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return next(o for o in set(bpy.data.objects) - b if re.sub(r'\.\d+$', '', o.name) == N)
new = bring(f'{H}/{N}.glb'); old = bring(R + '/handoff/8-detail/fine.glb')
for o in list(bpy.data.objects):
    if o not in (new, old): bpy.data.objects.remove(o)
big = [p for p in new.data.polygons if p.area > .01]; print('CHECK new shape', len(new.data.polygons), 'faces, slots', [m.name for m in new.data.materials], 'uv', [u.name for u in new.data.uv_layers], 'big faces look along', {tuple(round(c, 2) for c in p.normal) for p in big})
ys = sorted({round(new.data.vertices[i].co.y * 1000, 2) for p in big for i in p.vertices}); print('CHECK plate fronts at mm', ys)
for k in range(3, 9): m = mips[k]; f = 4 / 2 ** k; print('CHECK mip', k, 'white plate', m[int(420 * f), m.shape[1] // 2].round(3), 'yellow edge', m[int(712 * f), m.shape[1] // 2].round(3))
# ---- where Nanite puts the old plate and the old ink (engine: round to 2^-precision cm; it never picks less than 4 itself)
for p in (4, 5, 6): s = 2 ** p; print('CHECK grid 1/%d cm: plate %.4f ink %.4f mm, apart %.4f' % (s, round(.3 * s) / s * 10, round(.34 * s) / s * 10, (round(.34 * s) - round(.3 * s)) / s * 10))
# rough guess of Nanite's groups for the present 767 triangles: halves along the longest side until 128 or fewer
import itertools
def split(t): 
    if len(t) <= 128: return [t]
    c = t.mean(1); ax = np.ptp(c, 0).argmax(); i = c[:, ax].argsort(); h = len(t) // 2; return split(t[i[:h]]) + split(t[i[h:]])
old.data.calc_loop_triangles(); T = np.array([[old.data.vertices[i].co for i in t.vertices] for t in old.data.loop_triangles]) * 100; e = [np.linalg.norm((g.reshape(-1, 3).max(0) - g.reshape(-1, 3).min(0)) / 2) for g in split(T)]
L = np.log2(e).mean(); print('CHECK guessed groups', len(e), 'mean log2 size %.2f -> precision %d' % (L, max(4, 7 - round(L))))
# ---- flicker: one pixel column down the barcode while the view slides by parts of a pixel. old = one look per pixel, new = the mip the card picks (bias -.3 as TSR sets it)
z0, z1 = 101 * 4, 321 * 4; col = mips[0][:, W // 2, 1]; WH = .49; bar = np.repeat((col[z0:z1] < .25).astype(float), 1)
for name, foc in (('third person', 720 / math.tan(math.radians(27.5))), ('first person 70', 720 / math.tan(math.radians(35)))):
    for d in (1, 2, 3, 5, 8, 12, 20, 30):
        px = 1000 * d / foc * 4; n = int(220 * 4 / px) - 1; r = []; q = []
        lod = max(0, math.log2(px) - .3); k0 = min(int(lod), 9); fr = lod - k0; col_ = [m[:, m.shape[1] // 2, 1] for m in mips[k0:k0 + 2]]
        for s in np.linspace(0, 1, 33)[:-1]:
            y = z0 + (np.arange(n) + s) * px; r.append(np.where(col[y.astype(int)] < .25, .007, .905)); v = []
            for j, c in enumerate(col_): t = y / 2 ** (k0 + j) - .5; i = np.floor(t).astype(int); f = t - i; v.append(c[i] * (1 - f) + c[i + 1] * f)
            q.append(v[0] * (1 - fr) + v[1] * fr)
        r = np.array(r); q = np.array(q); print('CHECK %-16s %2d m: 1.375 mm bar = %.2f px, pixel swing old %.3f new %.3f (linear light)' % (name, d, 1.375 * 4 / px, r.std(0).mean(), q.std(0).mean()))
# ---- pictures: old left, new right, straight on and from the side
mo = bpy.data.materials.new('o'); mo.use_nodes = True; b = mo.node_tree.nodes['Principled BSDF']; v = mo.node_tree.nodes.new('ShaderNodeAttribute'); v.attribute_name = old.data.color_attributes[0].name; mo.node_tree.links.new(v.outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = .2; b.inputs['Roughness'].default_value = .36; old.data.materials[0] = mo
mn = bpy.data.materials.new('n'); mn.use_nodes = True; b = mn.node_tree.nodes['Principled BSDF']; t = mn.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; mn.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .6; new.data.materials[0] = mn
old.location.x = -.1; new.location.x = .1
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.3, .3, .3, 1)
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = 60; l.data.size = .7; l.location = (.5, -2, 3); l.rotation_euler = (math.radians(35), 0, 0); sc.collection.objects.link(l)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(55)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = 700; sc.render.resolution_y = 1100
cam.location = (0, -1.25, .07); cam.rotation_euler = (math.pi / 2, 0, 0); sc.render.filepath = C + '/side_by_side.png'; bpy.ops.render.render(write_still=True)
