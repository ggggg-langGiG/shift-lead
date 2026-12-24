import sys,bpy,math,os; sys.path.insert(0,'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walkcheck')
from game import *; from mathutils import Vector as V
who=sys.argv[-1]; T='C:/Users/justi/AppData/Local/Temp/claude/s/190093389098/scratchpad/w5/'; os.makedirs(T,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=R+f'faces3/{who}/{who}-hi.glb',merge_vertices=False); m=Man(who,*PACES[who])
obs=[o for o in bpy.data.objects if o.type=='MESH' and any(x.type=='ARMATURE' for x in o.modifiers)]; cnt=[(o.name,len(o.data.vertices)) for o in obs]; print('OBJ',cnt,[(p[0],len(p[1])) for p in m.pr])
C=m.co[:,[0,2,1]]*[1,-1,1]; todo=[]
from mathutils.kdtree import KDTree; KD=KDTree(len(C)); [KD.insert(x,i) for i,x in enumerate(C)]; KD.balance()
for o in obs:                                        # find which stretch of the file each object is
    c=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3); s=np.array([KD.find(x)[1] for x in c]); print('OBJ match cm',np.abs(C[s]-c).max()*100); todo.append((o,s)); [o.modifiers.remove(x) for x in list(o.modifiers)]; o.parent=None; o.matrix_world.identity(); [setattr(p,'use_smooth',True) for p in o.data.polygons]
    if o.data.has_custom_normals: bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.mesh.customdata_custom_splitnormals_clear()
for o in bpy.data.objects:
    if o not in obs: o.hide_render=True
sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in sc.render.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x,sc.render.resolution_y=380,540; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.57,.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
l=bpy.data.lights.new('s','SUN'); l.energy=2.5; l.angle=.3; lo=bpy.data.objects.new('s',l); lo.rotation_euler=(.7,.2,-.6); sc.collection.objects.link(lo); bpy.ops.mesh.primitive_plane_add(size=14); cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=2.1; co=bpy.data.objects.new('c',cd); sc.collection.objects.link(co); sc.camera=co
fs=[]
for v,yw in((175,90),(650,90),(650,180),(650,205),(1040,90)):
    a=math.radians(yw); d=V((math.sin(a)*.996,-math.cos(a)*.996,.087)); co.location=V((0,0,.93))+d*6; co.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    for i in range(6):
        X=(m.skin(m.steady(v,i/6+.02))-[0,m.floor,0])[:,[0,2,1]]*[1,-1,1]
        for o,s in todo: o.data.vertices.foreach_set('co',X[s].ravel()); o.data.update()
        f=T+f'{who}{len(fs)}.png'; sc.render.filepath=f; bpy.ops.render.render(write_still=True); fs.append(f)
A=[]
for f in fs: im=bpy.data.images.load(f); W,H=im.size; a=np.empty(W*H*4,'f'); im.pixels.foreach_get(a); A.append(a.reshape(H,W,4))
g=np.vstack([np.hstack(A[r*6:r*6+6]) for r in range(5)][::-1]); im=bpy.data.images.new('g',g.shape[1],g.shape[0]); im.pixels.foreach_set(g.ravel()); im.filepath_raw=f'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walkcheck/strip-{who}.png'; im.file_format='PNG'; im.save(); print('DONE')
