"""Blender, background: reads the eye's pieces out of the real plant export and saves their corners (Unreal axes, cm, about each piece's own pivot).
blender -b --factory-startup --python dump_parts.py -- <out.npz>"""
import bpy, sys, numpy as np
R='C:/Users/justi/Desktop/Shift Lead Unreal'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=R+'/build/full/meshes.glb')
out={}
for o in bpy.data.objects:
    if o.type!='MESH' or 'WatcherEye' not in o.name: continue
    m=o.data; m.calc_loop_triangles(); M=np.array(o.matrix_world)
    v=np.array([c.co[:] for c in m.vertices]); v=v@M[:3,:3].T+M[:3,3]
    n=o.name.split('_',2)[2]
    out[n+'.v']=v*[100,-100,100]; out[n+'.t']=np.array([t.vertices[:] for t in m.loop_triangles]); out[n+'.m']=np.array([t.material_index for t in m.loop_triangles])
    out[n+'.s']=np.array([s.material.name if s.material else '' for s in o.material_slots])
    print('PART',o.name,out[n+'.v'].min(0).round(2),out[n+'.v'].max(0).round(2),out[n+'.s'])
np.savez(sys.argv[sys.argv.index('--')+1],**out)
