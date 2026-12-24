"""blender -b -P scene.py -- mode out.png WxH glb|glb     mode talk: 1.5 m, eye height, warm lamps overhead; body: whole men in the Idle clip, front and back; far: 5 m, front and back"""
import bpy, sys, math, os, numpy as np
from mathutils import Vector as V
mode,out,sz,files=sys.argv[sys.argv.index('--')+1:][:4]; W,H=map(int,sz.split('x')); files=files.split('|'); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; roots=[]; arms=[]; gap=.56 if mode=='talk' else .85
for i,f in enumerate(files):
    old=set(bpy.data.objects); acts=set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=f); new=[o for o in bpy.data.objects if o not in old]; 
    for o in list(new):
        if o.name.startswith('Icosphere'): new.remove(o); bpy.data.objects.remove(o)
    arm=[o for o in new if o.type=='ARMATURE'][0]; idle=[a for a in bpy.data.actions if a not in acts and a.name.startswith('Idle')][0]; ad=arm.animation_data or arm.animation_data_create()
    for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
    arms.append((ad,idle))
    e=bpy.data.objects.new('R%d'%i,None); sc.collection.objects.link(e); [setattr(o,'parent',e) for o in new if o.parent is None]; e.location.x=(i-(len(files)-1)/2)*gap; roots.append(e)
for ad,idle in arms: ad.action=idle; ad.action_slot=idle.slots[0]
sc.frame_set(int(os.environ.get('FRAME','70'))); sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=64; sc.eevee.use_shadows=True
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=(.55,.48,.40,1); b.inputs[1].default_value=.30
def box(loc,s,col,r=.8):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.scale=s; m=bpy.data.materials.new('m'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=r; o.data.materials.append(m)
box((0,0,-.05),(14,14,.1),(.20,.19,.18),.6); box((0,3.6,2.5),(14,.1,5),(.24,.23,.21)); box((0,-7,2.5),(14,.1,5),(.24,.23,.21))
for x,y in ((-1.6,-1.1),(1.7,-1.0),(0,1.5)):
    l=bpy.data.lights.new('L','AREA'); l.shape='RECTANGLE'; l.size=1.2; l.size_y=.35; l.energy=95; l.color=(1,.80,.58); o=bpy.data.objects.new('L',l); sc.collection.objects.link(o); o.location=(x,y,3.6); o.rotation_euler=(0,0,0)
sc.view_settings.view_transform='Filmic'; sc.view_settings.look='Medium High Contrast'; sc.view_settings.exposure=.9; sc.render.resolution_x,sc.render.resolution_y=W,H
cam=bpy.data.cameras.new('C'); c=bpy.data.objects.new('C',cam); sc.collection.objects.link(c); sc.camera=c
def shot(pos,at,lens): cam.lens=lens; c.location=pos; c.rotation_euler=(V(pos)-V(at)).to_track_quat('Z','Y').to_euler(); t=bpy.app.tempdir+'t.png'; sc.render.filepath=t; bpy.ops.render.render(write_still=True); i=bpy.data.images.load(t); q=np.empty(W*H*4,'f'); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(H,W,4)
def turn(a): [setattr(r,'rotation_euler',(0,0,math.radians(a))) for r in roots]
if mode=='talk': turn(10 if len(files)==1 else 0); g=shot((0,-1.6,1.68),(0,0,1.60),58) if not os.environ.get('CLOSE') else shot((0,-1.6,1.68),(0,0,1.67),170)
else: d=2.9 if mode=='body' else 5.; z=36 if mode=='body' else 62; g0=shot((0,-d,1.35),(0,0,.95),z); turn(180); g=np.hstack([g0,shot((0,-d,1.35),(0,0,.95),z)])
i=bpy.data.images.new('s',g.shape[1],g.shape[0]); i.pixels.foreach_set(g.ravel()); i.filepath_raw=out; i.file_format='PNG'; i.save()
