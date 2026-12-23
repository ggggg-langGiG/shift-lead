"""The driver sitting in the forklift, both as finished game files.  usage: forkview.py forklift.glb driver.glb outprefix views px samples [phase]"""
import sys, os, math; sys.path.append('../pylib')
import bpy; from mathutils import Vector
from rigdef import FL_ROOT, FL_SCALE
FK, DR, OUT, VW, px, smp = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(','), int(sys.argv[5]), int(sys.argv[6]); ph = float(sys.argv[7]) if len(sys.argv) > 7 else 0
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; bpy.ops.import_scene.gltf(filepath=FK); old = set(sc.objects); bpy.ops.import_scene.gltf(filepath=DR); new = [o for o in sc.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE')
for t in arm.animation_data.nla_tracks: t.mute = True
a = next(a for a in bpy.data.actions if a.name.startswith('Forklift')); arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
top = arm
while top.parent: top = top.parent
top.location = (FL_ROOT[0], -FL_ROOT[2], FL_ROOT[1]); top.scale = (FL_SCALE,)*3; fr = a.frame_range; sc.frame_set(int(round(fr[0]+(fr[1]-fr[0])*ph)))
m = bpy.data.materials.new('Floor'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.42,.43,.44,1); b.inputs['Roughness'].default_value = .6
for loc, rot in (((0,0,0),(0,0,0)),((0,7,0),(math.pi/2,0,0))): bpy.ops.mesh.primitive_plane_add(size=60, location=loc, rotation=rot); bpy.context.object.data.materials.append(m)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.7,.75,.82,1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
def light(p, e, s, t=(0,0,1.3)): l = bpy.data.lights.new('k','AREA'); l.energy = e; l.size = s; o = bpy.data.objects.new('k', l); o.location = p; o.rotation_euler = (Vector(t)-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
light((-3,-4.5,3.6), 420, 2.2); light((4,-3.5,2.6), 260, 2.4); light((3.5,1.5,3.), 160, 2)
V = dict(front=((3.7,-2.7,2.05),(.0,-.1,1.30),2.95), side=((5.5,.25,1.6),(0,-.1,1.32),2.85), hands=((.26,-.66,2.05),(0,-.10,1.60),.56), hip=((2.2,-.6,1.5),(0,-.15,1.25),.95), hands2=((-1.0,-.9,2.2),(0,-.10,1.62),.80), top=((.02,.35,2.3),(0,-.13,1.6),.75), hipr=((-2.2,-.6,1.5),(0,-.15,1.25),.95), feet=((1.7,-.10,1.05),(0,-.42,.62),.75), under=((.7,-1.0,1.15),(.1,-.12,1.62),.6))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.clip_start = .02
sc.render.engine = 'CYCLES'; sc.cycles.samples = smp; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.45; sc.render.resolution_x = sc.render.resolution_y = px
for k in VW: p, t, h = V[k]; co.location = p; d = Vector(t)-Vector(p); co.rotation_euler = d.to_track_quat('-Z','Y').to_euler(); cam.lens = 24*d.length/h; sc.render.filepath = os.path.abspath(f'{OUT}_{k}.png'); bpy.ops.render.render(write_still=True)
