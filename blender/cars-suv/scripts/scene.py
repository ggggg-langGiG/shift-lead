"""Asphalt, sky and cameras for the pictures. Game (x,y,z) -> Blender (x,-z,y)."""
import bpy, math, numpy as np
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def B(P): P = np.asarray(P, float); return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)
def pmat(name, col, rough=.5, metal=0, coat=0, emit=None, alpha=1, spec=.5):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); I = p.inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; I['Alpha'].default_value = alpha
    I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .02; I['Specular IOR Level'].default_value = spec
    if emit: I['Emission Color'].default_value = (*emit[:3], 1); I['Emission Strength'].default_value = emit[3]
    return m
def glass(name, tint, a=.9):
    """thin sheet: see through, still mirrors the sky"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o = N('ShaderNodeOutputMaterial')
    mx = N('ShaderNodeMixShader'); fr = N('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.6; tr = N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1); g = N('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .01
    geo = N('ShaderNodeNewGeometry')
    L = t.links.new; q = N('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = 1 / 1.5 - 1.5; q.inputs[2].default_value = 1.5; L(geo.outputs['Backfacing'], q.inputs[0]); L(q.outputs[0], fr.inputs[0])      # or it mirrors like the inside of a prism
    L(fr.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
def add(name, P, T, mat, N=None, parent=None):
    m = bpy.data.meshes.new(name); m.from_pydata(B(P).tolist(), [], np.asarray(T).tolist()); m.materials.append(mat); m.shade_smooth()
    if N is not None: m.normals_split_custom_set_from_vertices(B(N).tolist())
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); o.parent = parent; return o
def asphalt():
    m = bpy.data.materials.new('PicAsphalt'); m.use_nodes = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); N = t.nodes.new; L = t.links.new
    co = N('ShaderNodeTexCoord'); a = N('ShaderNodeTexNoise'); a.inputs['Scale'].default_value = 95; a.inputs['Detail'].default_value = 4; b = N('ShaderNodeTexNoise'); b.inputs['Scale'].default_value = 1.6; b.inputs['Detail'].default_value = 5
    L(co.outputs['Object'], a.inputs[0]); L(co.outputs['Object'], b.inputs[0]); mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY'; L(a.outputs[0], mx.inputs[0]); L(b.outputs[0], mx.inputs[1])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .10; r.color_ramp.elements[0].color = (.055, .054, .052, 1); r.color_ramp.elements[1].position = .45; r.color_ramp.elements[1].color = (.105, .103, .10, 1)
    L(mx.outputs[0], r.inputs[0]); L(r.outputs[0], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .95; p.inputs['Specular IOR Level'].default_value = .15
    u = N('ShaderNodeBump'); u.inputs['Strength'].default_value = .5; u.inputs['Distance'].default_value = .004; L(a.outputs[0], u.inputs['Height']); L(u.outputs[0], p.inputs['Normal'])
    me = bpy.data.meshes.new('G'); me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = bpy.data.objects.new('PicGround', me); bpy.context.scene.collection.objects.link(o)
def stall():
    m = pmat('PicLine', (.62, .62, .58), .8)
    for x in (-1.75, 1.75):
        me = bpy.data.meshes.new('L'); me.from_pydata([(x-.05, -2.9, .002), (x+.05, -2.9, .002), (x+.05, 2.9, .002), (x-.05, 2.9, .002)], [], [(0, 1, 2, 3)]); me.materials.append(m); bpy.context.scene.collection.objects.link(bpy.data.objects.new('PicLine', me))
def sky(strength=1.0):
    """soft overcast sky, brighter high up, a dark band of trees at the horizon so reflections have an edge"""
    w = bpy.data.worlds.new('W'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; N = t.nodes.new; L = t.links.new; bg = next(n for n in t.nodes if n.type == 'BACKGROUND')
    g = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(g.outputs['Generated'], s.inputs[0]); r = N('ShaderNodeValToRGB'); e = r.color_ramp.elements
    ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 26; ns.inputs['Detail'].default_value = 6; L(g.outputs['Generated'], ns.inputs[0]); m = N('ShaderNodeMath'); m.operation = 'MULTIPLY_ADD'; m.inputs[1].default_value = -.045; L(ns.outputs[0], m.inputs[0]); L(s.outputs[2], m.inputs[2])
    a = N('ShaderNodeMath'); a.operation = 'ADD'; a.inputs[1].default_value = .1; L(m.outputs[0], a.inputs[0]); L(a.outputs[0], r.inputs[0])
    e[0].position = 0; e[0].color = (.05, .055, .05, 1); e[1].position = 1; e[1].color = (.42, .54, .74, 1)
    for p, c in ((.116, (.030, .040, .026, 1)), (.130, (.80, .80, .78, 1)), (.24, (.98, .96, .92, 1)), (.55, (.74, .81, .92, 1))): q = e.new(p); q.color = c
    L(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = strength
def light(loc, at, e, sx, sy, col=(1, 1, 1)):
    l = bpy.data.lights.new('PicL', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col; o = bpy.data.objects.new('PicL', l); bpy.context.scene.collection.objects.link(o)
    o.location = B(loc); o.rotation_euler = (Vector(B(at)) - o.location).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; o.visible_glossy = False; return o
def shot(path, frm, at, lens=70, w=640, h=400, spp=16, exp=0):
    s = bpy.context.scene; c = bpy.data.cameras.new('C'); c.lens = lens; o = bpy.data.objects.new('C', c); s.collection.objects.link(o); o.location = B(frm)
    o.rotation_euler = (Vector(B(at)) - o.location).to_track_quat('-Z', 'Y').to_euler(); s.camera = o
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.denoising_input_passes = 'RGB'; s.cycles.max_bounces = 8; s.cycles.transparent_max_bounces = 16
    s.render.resolution_x, s.render.resolution_y = w, h; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = exp
    s.render.filepath = path; s.render.image_settings.file_format = 'JPEG' if path.endswith('jpg') else 'PNG'; s.render.image_settings.quality = 90; bpy.ops.render.render(write_still=True)
CAM = dict(front=((4.6, 1.45, 6.6), (.05, .78, .25), 62), side=((11.5, 1.15, .1), (0, .80, .0), 78), rear=((4.7, 1.6, -6.5), (.05, .80, -.25), 62), top=((3.5, 6, 5), (0, .7, 0), 62), nose=((0, 1.1, 9), (0, .8, 0), 90), tail=((0, 1.2, -9), (0, .8, 0), 90))
def heavy(cmd): pass
