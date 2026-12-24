"""All four men in one row, names below. blender -b -P all_four.py -- out.png WxH glb[:tag] views...   Heads from glb files (rows=files) seen from given yaws; columns=views.
views: yaw[,pitch[,zoom[,dy]]]"""
import bpy, sys, math, os, numpy as np
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]; W,H=map(int,a[1].split('x')); files=a[2].split('|'); views=[tuple(map(float,v.split(','))) for v in a[3:]]
HERE=os.path.dirname(os.path.abspath(__file__)); tiles=[]
NAMES=dict(lead='Shift lead',crew='Coworker',helper='Helper',driver='Forklift driver')
def label(who,h=90):
    old=bpy.context.scene; sc=bpy.data.scenes.new('T'); w=bpy.data.worlds.new('T'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=(.86,.85,.82,1); sc.view_settings.view_transform='Standard'
    t=bpy.data.curves.new('t','FONT'); t.body=NAMES[who]; t.align_x='CENTER'; t.align_y='CENTER'; t.size=44; o=bpy.data.objects.new('t',t); sc.collection.objects.link(o); m=bpy.data.materials.new('t'); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); e=n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value=(.03,.03,.03,1); x=n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(e.outputs[0],x.inputs[0]); t.materials.append(m)
    c=bpy.data.cameras.new('t'); c.type='ORTHO'; c.ortho_scale=W; co=bpy.data.objects.new('tc',c); co.location=(0,0,50); sc.collection.objects.link(co); sc.camera=co; sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_x,sc.render.resolution_y=W,h; p=os.path.join(bpy.app.tempdir,'l.png'); sc.render.filepath=p; sc.render.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True,scene='T'); im=bpy.data.images.load(p); q=np.empty(W*h*4,'f'); im.pixels.foreach_get(q); return q.reshape(h,W,4)[::-1].copy()
for fn in files:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=fn); sc=bpy.context.scene
    who=[x for x in ('lead','crew','driver','helper') if x in os.path.basename(fn)][0]; s=dict(lead=1.,crew=1.02,driver=.975,helper=1.02)[who]
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
        elif o.type=='ARMATURE': o.animation_data_clear(); [setattr(b,'rotation_quaternion',(1,0,0,0)) or setattr(b,'location',(0,0,0)) for b in o.pose.bones]; o.data.pose_position='REST'
    d=os.path.dirname(fn); swapped=[]
    for im in list(bpy.data.images):
        p=os.path.join(d,im.name.split('.')[0]+'.png')
        if os.path.exists(p):
            cs=im.colorspace_settings.name; ni=bpy.data.images.load(p); ni.colorspace_settings.name=cs; ni.alpha_mode=im.alpha_mode; im.user_remap(ni); swapped.append(os.path.basename(p))
    print('MAN',who,swapped)
    sc.render.engine='BLENDER_EEVEE'; e=sc.eevee; e.taa_render_samples=48
    try: e.use_raytracing=False; e.use_shadows=True
    except Exception as x: print(x)
    w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); b.inputs[0].default_value=(.62,.58,.50,1); b.inputs[1].default_value=.42
    c0=V((0,-.06,1.67*s+.013)) ; c0.z=1.67*s
    def area(loc,size,e,col):
        l=bpy.data.lights.new('L','AREA'); l.size=size; l.energy=e; l.color=col; o=bpy.data.objects.new('L',l); sc.collection.objects.link(o); o.location=c0+V(loc); o.rotation_euler=(-V(loc)).to_track_quat('-Z','Y').to_euler()
    if os.environ.get('HARD'): area((.35,-.5,2.2),.35,95,(1,.86,.66)); b.inputs[1].default_value=.22       # one small lamp high up, like the worst spot in the hall
    else: area((.5,-1.1,1.9),1.0,46,(1,.86,.66)); area((-1.4,-.9,1.2),1.6,16,(1,.90,.76)); area((.2,1.4,1.6),1.2,22,(1,.88,.7))
    sc.view_settings.view_transform='Filmic'; sc.view_settings.look='Medium High Contrast'; sc.view_settings.exposure=.55
    sc.render.resolution_x,sc.render.resolution_y=W,H; sc.render.image_settings.file_format='PNG'
    cam=bpy.data.cameras.new('C'); cam.lens=85; o=bpy.data.objects.new('C',cam); sc.collection.objects.link(o); sc.camera=o; cam.clip_start=.01
    row=[]
    for v in views:
        yaw,pit,zoom,dy=(list(v)+[0,1,0][len(v)-1:])[:4]; y,p=math.radians(yaw),math.radians(pit); d=V((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p))); t=c0+V((0,0,dy/100)); o.location=t+d*.78/zoom*(1.0); o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
        tmp=os.path.join(bpy.app.tempdir,'t.png'); sc.render.filepath=tmp; bpy.ops.render.render(write_still=True); i=bpy.data.images.load(tmp); q=np.empty(W*H*4,'f'); i.pixels.foreach_get(q); row.append(np.vstack([q.reshape(H,W,4)[::-1],label(who)])); bpy.data.images.remove(i)
    tiles.append(row)
if os.environ.get('SIDE'): g=np.vstack([np.hstack([tiles[r][c] for r in range(len(tiles))]) for c in range(len(views))])    # columns = files
else: g=np.vstack([np.hstack(r) for r in tiles])
i=bpy.data.images.new('s',g.shape[1],g.shape[0]); i.pixels.foreach_set(g[::-1].ravel()); i.filepath_raw=out; i.file_format='PNG'; i.save()
