"""Quick look: the detailed model skinned by the rig, any clip and moment, no bake.  usage: prev.py shots px samples ; shot = name:clip:time:view"""
import os, sys; os.environ['REST'] = '1'; OLD = os.environ.get('OLD')
sys.path.append('../pylib')
if OLD: sys.path.insert(0, OLD)
import who
if OLD: who.SHAPE = f'{OLD}/shape_{who.WHO}/'
from scene import *
from rigdef import weights, follow, skin, CLIPS, BN
WHO = who.WHO; px, smp = int(sys.argv[2]), int(sys.argv[3])
V.update({'bfront': (0,3,.915,4.6,1.92,.52), 'b34': (32,4,.915,4.6,1.92,.52), 'bside': (90,3,.915,4.6,1.92,.52), 'bback': (180,4,.915,4.6,1.92,.52), 'bback34': (205,4,.915,4.6,1.92,.52), 'wide': (55,3,.95,4.6,2.05,.72), 'tfront': (0,2,1.2,2.6,.92,.85), 't34': (30,3,1.2,2.6,.92,.85), 'tside': (90,2,1.2,2.6,.92,.85), 'tback': (180,3,1.2,2.6,.92,.85), 'tback34': (215,3,1.2,2.6,.92,.85), 'wfront': (15,3,.95,4.6,2.05,.72), 'hem': (25,-8,.98,1.6,.42,1.2), 'arm': (62,6,1.4,1.6,.46,1.)})
KIND = [(('Head','Hair','Brows','Cap','Beard'),'head'), (('Eye','Lashes'),'eye'), (('Arm',),'arm'), (('ArmHair',),'arm'), (('Vest','Zip'),'vest'), (('Tee',),'tee'), (('Collar',),'collar'), (('Jeans','Belt'),'jeans'), (('Boot','Sole','Lace'),'boot'), (('Watch',),'watch'), (('Radio',),'radio')]
bpy.context.view_layer.update(); obs = []
if OLD: L_ = dict(np.load(f'../work/{WHO}/low.npz')); vv = L_['vest_v']; ed = cKDTree(vv[int(L_['vest_n']):]).query(vv)[0]
else:
    k_ = np.random.default_rng(1).choice(len(VESTV[0]), 6000, replace=False); vv = VESTV[0][k_]; ed = VESTV[1][k_]
vw = weights(vv, 'vest')
import rigdef
rigdef.set_lap(VESTV[0] if not OLD else vv[:int(L_['vest_n'])], len(VESTV[0]) if not OLD else int(L_['vest_n']), JV_ if not OLD else L_['jeans_v'])
def get(o): a = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', a); a = a.reshape(-1,3); return np.c_[a[:,0], a[:,2], -a[:,1]]*100
for o in list(sc.objects):
    if o.type != 'MESH' or o.data.materials[0].name in ('Floor','Wall') or o.name.split('.')[0] == 'Plane': continue
    k = next(k for p, k in KIND if o.name.startswith(p)); v = get(o); w = weights(v, k)
    if o.name == 'Tee': o.data.calc_loop_triangles(); t_ = np.empty(len(o.data.loop_triangles)*3, int); o.data.loop_triangles.foreach_get('vertices', t_); w = rigdef.evened(v, t_.reshape(-1,3), w)
    if o.name.startswith(('Boot','Lace')): t_ = ss_np(11, 14, v[:,1])*.45; c_ = np.sign(v[:,0])*AN[0]; v = np.c_[v[:,0]*(1-t_)+c_*t_, v[:,1], v[:,2]*(1-t_)+AN[2]*t_]
    if k in ('tee','jeans'):
        w, _t = follow(v, w, vv, vw, ed)
        if not OLD:                        # the game mesh has no cloth there either
            import bmesh
            t = np.zeros(len(o.data.polygons)*3); o.data.polygons.foreach_get('center', t); t = t.reshape(-1,3); h = np.where(rigdef.covered(np.c_[t[:,0], t[:,2], -t[:,1]]*100, k, vv, ed))[0]
            if len(h): b = bmesh.new(); b.from_mesh(o.data); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in h], context="FACES_ONLY"); b.to_mesh(o.data); b.free()
    obs.append((o, v, w))
if os.environ.get('DUMP'):                 # the resting pieces, for the checks that need no picture
    d = {}
    for o, v, w in obs:
        me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('vertices', t); d['v_'+o.name] = v.astype(np.float32); d['w_'+o.name] = w.astype(np.float32); d['f_'+o.name] = t.reshape(-1,3).astype(np.int32)
    np.savez(f'../work/{WHO}/rest.npz', vest=VESTV[0], ved=VESTV[1], vestr=VESTV[2], vestf=VESTV[3], tee=TEEV[0], teer=TEEV[1], teef=TEEV[2], jeans=JV_, jeansf=JF_, **d); print('dumped')
if os.environ.get('FORK'):                 # the driver at his workplace: the truck is brought to his size
    old = set(sc.objects); bpy.ops.import_scene.gltf(filepath=os.environ['FORK']); k = rigdef.FL_K/100; FKO = [o for o in sc.objects if o not in old]
    for o in FKO:
        if o.parent is None: o.location = (-rigdef.FL_ROOT[0]*k, rigdef.FL_ROOT[2]*k, -rigdef.FL_ROOT[1]*k); o.scale = (k,)*3
    V['fork'] = (58,9,1.02,6.,2.35,.95); V['forks'] = (90,4,1.0,6.,2.3,.95); V['forkh'] = (35,28,1.15,2.5,.95,.95)
    for o in list(sc.objects):
        if o.name.startswith('Plane') and o.location.y > 1: o.location.y = 6
    bpy.data.objects[next(o.name for o in sc.objects if o.name.startswith('Plane') and o.location.y == 0)].location.z = -rigdef.FL_ROOT[1]*k
sc.cycles.samples = smp; last = None
for s in sys.argv[1].split(','):
    nm, clip, t, k = s.split(':')
    if (clip, t) != last:
        cl = CLIPS[clip][0](float(t))
        for o, v, w in obs: o.data.vertices.foreach_set('co', (bl(skin(v, w, cl))*PP['scale']).ravel()); o.data.update()
        last = (clip, t)
    if k[0] in 'xyz' and k[1] in 'LR':      # close-up that follows the arm: x elbow to fingertips, y hand, z elbow; side; compass angle (0 front, 90 the person's left); _ height angle
        G_, P_ = cl.fk(); S_ = 'Left' if k[1] == 'L' else 'Right'; ha, eb = P_[S_+'Hand'], P_[S_+'ForeArm']; tp = ha+(G_[S_+'Hand']@((HD if S_ == 'Left' else HD*[-1,1,1])*18.))
        T3 = {'x': eb*.52+tp*.48, 'y': ha*.45+tp*.55, 'z': eb*.8+ha*.2}[k[0]]*PP['scale']/100; q_ = k[2:].split('_'); V[k] = (float(q_[0]), float(q_[1]) if len(q_) > 1 else 3., 0, 3.2, {'x':.56,'y':.27,'z':.30}[k[0]], {'x':.62,'y':1.,'z':1.}[k[0]])
    az, el, tz, dist, hgt, asp = V[k]; a, e = math.radians(az), math.radians(el); rig(az*.8 if abs(az) < 100 else az+20); T_ = Vector((-.02 if k[0] == 'b' else 0, -.02, tz)) if k[0] not in 'xyz' else Vector((T3[0], -T3[2], T3[1])); co.location = T_+Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))*dist; co.rotation_euler = (T_-co.location).to_track_quat('-Z','Y').to_euler()
    sc.render.resolution_y = px; sc.render.resolution_x = int(px*asp); cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 24; cam.lens = 24*dist/hgt
    sc.render.filepath = os.path.abspath(f'../work/pv/{nm}.png'); bpy.ops.render.render(write_still=True)
