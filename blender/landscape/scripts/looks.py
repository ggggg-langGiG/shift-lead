"""Materials and a small studio, shared by the builds and the pictures."""
import bpy, os, math
from mathutils import Vector as V
R = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(R, '..', 'textures')
lin = lambda s: tuple(int(s[i:i+2], 16)/255 for i in (0, 2, 4))      # as three r128 shows the game's hex colours
def image(f):
    i = bpy.data.images.get(f)
    return i or bpy.data.images.load(os.path.join(TEX, f))
def pmat(name, tex=None, tint=(1, 1, 1), rough=.9, vcol=True, clip=False, emit=False, spec=.25, normal=None, fade=False):
    """Principled material: texture x Tint vertex colour x tint; clip = cut-out leaves. tint may be 'object' (the object's own colour)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    p.inputs['Roughness'].default_value = rough; p.inputs['Specular IOR Level'].default_value = spec; col = None
    def mul(a, b):
        x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; nt.links.new(a, x.inputs[6])
        if isinstance(b, tuple): x.inputs[7].default_value = (*b, 1)
        else: nt.links.new(b, x.inputs[7])
        return x.outputs[2]
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(tex); col = t.outputs['Color']
        if clip:
            c = nt.nodes.new('ShaderNodeMath'); c.operation = 'GREATER_THAN'; c.inputs[1].default_value = .4; nt.links.new(t.outputs['Alpha'], c.inputs[0]); nt.links.new(c.outputs[0], p.inputs['Alpha'])
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Tint'; col = mul(col, a.outputs['Color']) if col else a.outputs['Color']
    if normal: bump(nt, p, normal)
    if fade: nt.links.new(a.outputs['Alpha'], p.inputs['Alpha'])
    if tint == 'object': o = nt.nodes.new('ShaderNodeObjectInfo'); col = mul(col, o.outputs['Color'])
    elif tint != (1, 1, 1) and col: col = mul(col, tint)
    if col: nt.links.new(col, p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value = (*tint, 1)
    if emit:                     # flat colour, no light: for taking the far pictures
        e = nt.nodes.new('ShaderNodeEmission'); nt.links.new(col, e.inputs[0]); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        if clip: nt.links.new(c.outputs[0], mx.inputs[0])
        else: mx.inputs[0].default_value = 1
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m
def bump(nt, p, f):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(f); t.image.colorspace_settings.name = 'Non-Color'; n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], n.inputs['Color']); nt.links.new(n.outputs[0], p.inputs['Normal'])
def export_mat(name, tex=None, base=(1, 1, 1), rough=.9, normal=None):   # the plain version the GLB writer reads
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Roughness'].default_value = rough
    if tex: t = nt.nodes.new('ShaderNodeTexImage'); t.image = image(tex); nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value = (*base, 1)
    if normal: bump(nt, p, normal)
    return m
def aim(o, at): o.rotation_euler = (V(at)-o.location).to_track_quat('-Z', 'Y').to_euler()
def link(o, loc=None, rz=0, s=None, col=None):
    bpy.context.scene.collection.objects.link(o)
    if loc: o.location = loc
    o.rotation_euler[2] = rz
    if s: o.scale = s if hasattr(s, '__len__') else (s,)*3
    if col: o.color = (*col, 1)
    return o
def plane(half, mat, name='Floor'):
    m = bpy.data.meshes.new(name); m.from_pydata([(-half, -half, 0), (half, -half, 0), (half, half, 0), (-half, half, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat)
    u = m.uv_layers.new(name='UVMap')
    for l in m.loops: v = m.vertices[l.vertex_index].co; u.data[l.index].uv = (v.x/4, v.y/4)
    return link(bpy.data.objects.new(name, m))
def studio(sun=3.2, world=.75, at=(-.5, -.75, .8), soft=.12):
    w = bpy.data.worlds.new('W'); sc = bpy.context.scene; sc.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.82, .87, .95, 1); b.inputs[1].default_value = world
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = sun; l.angle = soft; o = bpy.data.objects.new('Sun', l); sc.collection.objects.link(o); o.location = V(at)*10; aim(o, (0, 0, 0))
def cam(loc, at, lens=50, ortho=None):
    c = bpy.data.cameras.new('C'); c.lens = lens; c.clip_end = 2000; o = bpy.data.objects.new('C', c); o.location = loc; bpy.context.scene.collection.objects.link(o); aim(o, at); bpy.context.scene.camera = o
    if ortho: c.type = 'ORTHO'; c.ortho_scale = ortho
    return o
def shoot(path, x, y, samples=16, exposure=-.55, film=False):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 48
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 3; sc.render.resolution_x, sc.render.resolution_y = x, y; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = exposure
    sc.render.film_transparent = film; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA' if film else 'RGB'; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
