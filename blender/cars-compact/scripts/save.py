"""writes compact-source.blend: the detailed car, textures packed"""
import sys, os; sys.path.insert(0, '.')
import bpy, scene as K, car
K.reset(); root, o = car.detail(size=2048); root.name = 'compact_source'
seen = {}
for x in o:                                                                   # all four tyres and the three clean wheels share their meshes
    if x.name.startswith('wheel_'):
        _, n, m = x.name.split('_'); s = (m, n == car.SCUFF and m != 'Tyre')
        if s in seen: old = x.data; x.data = seen[s]; bpy.data.meshes.remove(old)
        else: seen[s] = x.data
for m in list(bpy.data.materials):
    if m.name in car.GL:                                                      # plain see-through material: other programs do not know the picture's glass
        t = m.node_tree; t.nodes.clear(); N = t.nodes.new; p = N('ShaderNodeBsdfPrincipled'); q = N('ShaderNodeOutputMaterial'); t.links.new(p.outputs[0], q.inputs[0]); c, a = dict(Glass=((.10, .13, .12), .30), LampGlass=((.9, .92, .95), .13), LampRed=((.40, .008, .010), .72), LampAmber=((.75, .22, .02), .72))[m.name]; p.inputs['Base Color'].default_value = (*c, 1); p.inputs['Alpha'].default_value = a; p.inputs['Roughness'].default_value = .05
bpy.ops.file.pack_all()
for i in bpy.data.images: i.filepath = i.filepath_raw = '//' + i.name + os.path.splitext(i.filepath)[1]
for i in bpy.data.images:
    for q in i.packed_files: q.filepath = i.filepath
bpy.data.orphans_purge(do_recursive=True) if hasattr(bpy.data, 'orphans_purge') else None
print('triangles', sum(len(x.data.polygons) for x in o)); p = os.path.abspath('../out/compact-source.blend'); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print(os.path.getsize(p))
