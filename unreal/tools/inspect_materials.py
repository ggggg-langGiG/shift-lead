"""Read-only: how materials are wired, and whether every placement is a clean move/turn/scale."""
import bpy, collections
from mathutils import Matrix
sig = collections.defaultdict(list)
for m in bpy.data.materials:
    if m.node_tree:
        k = ','.join(sorted(f"{n}x{c}" for n, c in collections.Counter(x.bl_idname.replace('ShaderNode', '') for x in m.node_tree.nodes).items()))
        sig[k].append(m)
for k, v in sorted(sig.items(), key=lambda t: -len(t[1])):
    print("NODES", len(v), k, [m.name for m in v[:5]])
seen = set()
for k, v in sig.items():
    if 'Mix' in k and k not in seen:
        seen.add(k)
        for l in v[0].node_tree.links:
            print("  LINK", v[0].name, l.from_node.bl_idname, l.from_socket.name, '->', l.to_node.bl_idname, l.to_socket.name)
bad = 0; worst = 0
for o in bpy.context.scene.objects:
    w = o.matrix_world; l, r, s = w.decompose()
    e = max(abs(a - b) for x, y in zip(w, Matrix.LocRotScale(l, r, s)) for a, b in zip(x, y))
    worst = max(worst, e)
    if e > 1e-3: bad += 1; print("SHEAR", o.name, e) if bad < 15 else None
print("SHEARED", bad, "worst", worst)
print("COLOURED OBJECTS", sum(tuple(o.color) != (1, 1, 1, 1) for o in bpy.context.scene.objects))
print("NO UV", sum(not m.uv_layers for m in bpy.data.meshes), "VERTEX COLOUR", sum(bool(m.color_attributes) for m in bpy.data.meshes))
print("EMISSIVE", [m.name for m in bpy.data.materials if m.node_tree for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].default_value > 0 and max(n.inputs['Emission Color'].default_value[:3]) > 0)])
print("IMAGES", [(i.name, tuple(i.size)) for i in bpy.data.images][:70])
