# render.py old|new cam out.png   cams: front, back34, window
import bpy, json, sys, math, os, bmesh
from mathutils import Matrix, Vector as V
H=os.path.dirname(os.path.abspath(__file__));which,cam,out=sys.argv[1:4];W_=int(sys.argv[4]) if len(sys.argv)>4 else 1000;SAM=int(sys.argv[5]) if len(sys.argv)>5 else 40
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
J=json.load(open(next(q for q in (H+'/old.json',H+'/../../src/old.json') if os.path.exists(q))));Y=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
import base64
imgs={}
def img(k):
    if k not in imgs:
        import tempfile;f=tempfile.gettempdir()+f'/_w_{k}.png';open(f,'wb').write(base64.b64decode(J['tex'][k].split(',')[1]));imgs[k]=bpy.data.images.load(f)
    return imgs[k]
mats={}
def mat(u):
    if u in mats: return mats[u]
    d=J['mats'][u];m=bpy.data.materials.new(d['name'] or u[:6]);m.use_nodes=True;nt=m.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');I=p.inputs
    basic=d['type']=='MeshBasicMaterial';src=None
    if d['tex']:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=img(d['tex']);src=t.outputs[0]
        if d['rep']: mp=nt.nodes.new('ShaderNodeMapping');uv=nt.nodes.new('ShaderNodeUVMap');mp.inputs['Scale'].default_value=(*d['rep'],1);nt.links.new(uv.outputs[0],mp.inputs[0]);nt.links.new(mp.outputs[0],t.inputs[0])
        mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[7].default_value=(*d['color'],1);nt.links.new(src,mx.inputs[6]);src=mx.outputs[2]
    if basic:
        I['Base Color'].default_value=(0,0,0,1);I['Roughness'].default_value=1;I['Emission Color'].default_value=(*d['color'],1);I['Emission Strength'].default_value=1
        if src: nt.links.new(src,I['Emission Color'])
    else:
        I['Base Color'].default_value=(*d['color'],1);I['Metallic'].default_value=d['metal'];I['Roughness'].default_value=d['rough']
        if src: nt.links.new(src,I['Base Color'])
        if d['em']: I['Emission Color'].default_value=(*d['em'],1);I['Emission Strength'].default_value=1
    I['Alpha'].default_value=d['op'];mats[u]=m;return m
def mesh(l,name='o'):
    P=l['P'];n=len(P)//3;me=bpy.data.meshes.new(name);F=[l['I'][i:i+3] for i in range(0,len(l['I']),3)]
    keep=[f for f in F];me.from_pydata([(P[3*i],-P[3*i+2],P[3*i+1]) for i in range(n)],[],keep)
    uv=me.uv_layers.new();
    for q in me.loops: uv.data[q.index].uv=(l['U'][2*q.vertex_index],l['U'][2*q.vertex_index+1])
    for s,c,u in l['gr']: me.materials.append(mat(u))
    for k,(s,c,u) in enumerate(l['gr']):
        for f in range(s//3,(s+c)//3): me.polygons[f].material_index=k
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-4);bm.to_mesh(me);bm.free()
    me.shade_smooth() if hasattr(me,'shade_smooth') else None
    return me
def put(me,m=None):
    o=bpy.data.objects.new(me.name,me);sc.collection.objects.link(o)
    if m: o.matrix_world=m
    return o
def split(o): 
    x=o.modifiers.new('e','EDGE_SPLIT');x.split_angle=math.radians(35);return o
if which=='old':
    for l in J['L']: split(put(mesh(l,l['ty'])))
else:
    bpy.ops.import_scene.gltf(filepath=next(q for q in (H+'/../washer.glb',H+'/../../washer.glb') if os.path.exists(q)))
    cb=bpy.data.objects['ChainBed'].data.materials[0];nt=cb.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')   # the game's own chain picture on the bed, as in the game
    t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(next(q for q in (H+'/chain.png',H+'/../../src/chain.png') if os.path.exists(q)));mp=nt.nodes.new('ShaderNodeMapping');uv=nt.nodes.new('ShaderNodeUVMap');mp.inputs['Scale'].default_value=(5/.3,3.4/.32,1)
    nt.links.new(uv.outputs[0],mp.inputs[0]);nt.links.new(mp.outputs[0],t.inputs[0]);nt.links.new(t.outputs[0],p.inputs['Base Color'])
    E=lambda n:bpy.data.objects[n].matrix_world.translation.copy()
    bpy.context.view_layer.update()
    # the game's live lamps, screen: found in the old dump by place, put at the empties
    for l in J['L']:
        P=l['P'];n=len(P)//3;c=[(min(P[i::3])+max(P[i::3]))/2 for i in range(3)];s=[max(P[i::3])-min(P[i::3]) for i in range(3)];d=J['mats'][l['gr'][0][2]]
        live=(max(s)<.35 and c[1]>4.2 and c[1]<4.8 and c[2]<-1.3 and s[0]<.1)or(abs(s[0]-.62)<.01 and abs(s[1]-.39)<.01)
        if not live and max(s)<.11 and c[2]>2.1 and c[1]>1: live=d['type']=='MeshBasicMaterial' or (c[1]>1.6 and s[0]<.11 and s[1]<.04 and d['name']=='black')
        if live: split(put(mesh(l,'live')))
JG=None
if which!='old':                                       # the finished jug model (no caps: they come off before the wash)
    jd=next(q for q in (H+'/../../jug',H+'/../../../jug/out-new') if os.path.exists(q+'/base_shape.py'));b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=jd+'/jug-hi.glb')
    q=[o for o in bpy.data.objects if o not in b];JG=next(o.data for o in q if 'Body' in o.name);[bpy.data.objects.remove(o) for o in q]
for k,e in J['inst'].items():
    me=mesh(e,k)
    if JG and k in('clean','chemW','chemR'): m0=me.materials[0];me=JG.copy();me.materials.clear();me.materials.append(m0)
    if not e['m']: continue
    if k in('spray',) : 
        me.materials[0].node_tree.nodes  # drawn additive in the game; thin alpha here
    for a in e['m']:
        M=Matrix([a[i::4] for i in range(4)]);o=put(me,Y@M@Y.inverted())
        if k=='spray': o.visible_shadow=False
# stage
def M(n,c,r):
    m=bpy.data.materials.new(n);m.use_nodes=True;p=next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;return m
f=bpy.data.meshes.new('floor');f.from_pydata([(-200,-200,0),(200,-200,0),(200,200,0),(-200,200,0)],[],[(0,1,2,3)]);f.materials.append(M('floor',(.5,.51,.53),.55));put(f)
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
# a soft hall: light above, darker below, so steel has something to reflect; same for both pictures
tc=nt.nodes.new('ShaderNodeTexCoord');sx=nt.nodes.new('ShaderNodeSeparateXYZ');cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],sx.inputs[0]);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=-1;nt.links.new(sx.outputs[2],mr.inputs[0]);nt.links.new(mr.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],bg.inputs[0])
cr.color_ramp.elements[0].position=.45;cr.color_ramp.elements[0].color=(.35,.36,.38,1);cr.color_ramp.elements[1].position=.62;cr.color_ramp.elements[1].color=(.8,.83,.87,1);bg.inputs[1].default_value=.55
def aim(o,at): o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
def area(loc,at,e,sx_,sy):
    l=bpy.data.lights.new('l','AREA');l.shape='RECTANGLE';l.size=sx_;l.size_y=sy;l.energy=e;o=bpy.data.objects.new('l',l);o.location=loc;sc.collection.objects.link(o);aim(o,at);o.visible_camera=False;o.visible_glossy=True
area((-6,-10,11),(0,0,2),1500,14,2.5);area((10,-8,7),(2,0,2),450,6,4);area((0,11,11),(0,0,2),900,16,3)
C={'front':((-15.5,-13.5,6.2),(-.6,0,2.35),30),'back34':((15,14,6.5),(0,.2,2.6),32),'window':((-3.0,-3.55,2.1),(-1.15,-.6,1.42),24),'dose':((-1.2,-5.2,2.1),(-3.3,-1.9,1.75),26),'end':((-15.5,-5.5,2.6),(-8.5,0,2.0),30)}[cam]
c=bpy.data.cameras.new('c');c.lens=C[2];o=bpy.data.objects.new('c',c);o.location=C[0];sc.collection.objects.link(o);aim(o,C[1]);sc.camera=o;c.clip_start=.02
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=SAM;cy.use_denoising=True;cy.transparent_max_bounces=40;cy.max_bounces=5;cy.use_adaptive_sampling=True;sc.render.threads_mode='FIXED';sc.render.threads=3
sc.render.resolution_x=W_;sc.render.resolution_y=int(W_*(.52 if cam in('front','back34') else .66));sc.view_settings.view_transform='Standard';sc.view_settings.exposure=-.35
sc.render.filepath=os.path.abspath(out);bpy.ops.render.render(write_still=True)
