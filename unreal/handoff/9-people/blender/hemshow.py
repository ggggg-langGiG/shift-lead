"""Close pictures of the hem in the poses that matter. Posed by the same skinning as hemtest, so any vertex positions and weights can be shown."""
from hemtest import *
VIEWS = ((0, 6), (35, 14), (90, 6), (-60, 8))                             # turn, pitch
def setup(w=420, h=420, scale=.62):
    stage(w, h); rig9.sc.camera.data.ortho_scale = scale; rig9.sc.display.shading.show_shadows = False; rig9.sc.display.shading.show_cavity = True
def show(o, co, W, M, out, tag, views=VIEWS, flat=True):
    """flat: vest orange, trousers blue, the rest grey, so a hole or a poke cannot hide in the picture"""
    for x in bpy.data.objects:
        if x.name.startswith(rig9.NAME+'_') or x.name == 'shown': x.hide_render = True
    old = bpy.data.objects.get('shown')
    if old: bpy.data.objects.remove(old)
    me = o.data.copy(); s = bpy.data.objects.new('shown', me); rig9.sc.collection.objects.link(s); p = skin(co, W, M); me.vertices.foreach_set('co', p.ravel()); me.normals_split_custom_set_from_vertices(normals(p, tris(o)).tolist()); me.update()
    if flat:
        q = parts(o); F = tris(o); a = me.color_attributes.new('C', 'FLOAT_COLOR', 'CORNER'); c = np.full((len(F)*3, 4), .55); c[:, 3] = 1; c[np.repeat(q['vest'][F].all(1), 3)] = (1, .42, .05, 1); c[np.repeat(q['jeans'][F].all(1), 3)] = (.05, .16, .6, 1)
        a.data.foreach_set('color', c.ravel()); me.color_attributes.active_color = a; rig9.sc.display.shading.color_type = 'VERTEX'
    else: rig9.sc.display.shading.color_type = 'TEXTURE'
    hip = M[rig9.B.index('Hips')]@np.array([0, -.02, .92, 1]); fs = []
    for yaw, pitch in views:
        cam(yaw, 1, pitch); rig9.sc.camera.location += V(hip[:3])-V((0, 0, 1)); f = f'{out}/{tag}_{yaw}_{pitch}.png'; shoot(f); fs.append(f)
    return fs
