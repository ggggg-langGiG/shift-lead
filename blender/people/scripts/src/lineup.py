"""All people side by side from the finished game files.  usage: lineup.py out.png px samples glb..."""
import sys, os, math; sys.path.append('../pylib')
import bpy; from mathutils import Vector
OUT, px, smp, G = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def flat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return m
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(flat('Floor', (.42,.425,.43), .55))
bpy.ops.mesh.primitive_plane_add(size=40, location=(0,5,0), rotation=(math.pi/2,0,0)); bpy.context.object.data.materials.append(flat('Wall', (.50,.52,.54), .8))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62,.66,.72,1); w.node_tree.nodes['Background'].inputs[1].default_value = .35
for i, g in enumerate(G):
    old = set(sc.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in sc.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE'); a = next(a for a in bpy.data.actions if a not in acts and a.name.startswith('Idle'))
    for t in arm.animation_data.nla_tracks: t.mute = True
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    r = arm
    while r.parent: r = r.parent
    x = (i-(len(G)-1)/2)*.92; r.location = (x, 0, 0); r.rotation_mode = 'XYZ'; r.rotation_euler = (0, 0, math.radians(-10*x))
from hairedge import hairedge; hairedge(); sc.frame_set(0)
for x, y, z, e, s in ((-2.6,-3.4,3.8,260,1.6),(2.8,-3.0,3.0,90,2.),(1.5,2.6,3.6,120,1.6),(-1.5,2.6,3.6,120,1.6)):
    l = bpy.data.lights.new('k','AREA'); l.energy = e; l.size = s; l.color = (1,.97,.93); o = bpy.data.objects.new('k', l); o.location = (x,y,z); o.rotation_euler = (Vector((0,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; t = Vector((0,0,.93)); co.location = (0,-7.5,1.35); co.rotation_euler = (t-co.location).to_track_quat('-Z','Y').to_euler(); W = .92*len(G)+.35; cam.sensor_width = 36; cam.lens = 36*7.5/W
sc.render.engine = 'CYCLES'; sc.cycles.samples = smp; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = -.25
sc.render.resolution_x = px; sc.render.resolution_y = int(px*2.05/W); sc.render.filepath = os.path.abspath(OUT); bpy.ops.render.render(write_still=True)
