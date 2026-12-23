"""Read-only look at whole-plant.blend: collections, counts, materials, sizes."""
import bpy, collections
bpy.context.view_layer.update()
print("UNITS", bpy.context.scene.unit_settings.system, bpy.context.scene.unit_settings.scale_length)
for c in bpy.context.scene.collection.children:
    objs = list(c.objects)
    kinds = collections.Counter(o.type for o in objs)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs if o.type == 'MESH' and len(objs) < 400)
    print("COL", c.name, dict(kinds), "meshes", len({o.data for o in objs if o.type == 'MESH'}), "tris(if small)", tris)
print("OBJECTS", len(bpy.context.scene.collection.all_objects), "MESHES", len(bpy.data.meshes),
      "MATERIALS", len(bpy.data.materials), "IMAGES", len(bpy.data.images))
print("UNIQUE TRIS", sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in bpy.data.meshes))
print("INSTANCED", collections.Counter(o.instance_collection.name for o in bpy.context.scene.objects if o.instance_collection))
print("NEGATIVE SCALE", sum(o.matrix_world.determinant() < 0 for o in bpy.context.scene.objects if o.type == 'MESH'))
for m in list(bpy.data.materials)[:400]:
    if not m.node_tree: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b and (b.inputs['Alpha'].default_value < 1 or b.inputs['Transmission Weight'].default_value > 0):
        print("CLEAR", m.name, round(b.inputs['Alpha'].default_value, 2), round(b.inputs['Transmission Weight'].default_value, 2))
for o in bpy.context.scene.objects:
    if any(k in o.name for k in ('Sign', 'WallText', 'Poster', 'Entrance')):
        print("SIGN", o.name, [round(v, 2) for v in o.matrix_world.translation])
