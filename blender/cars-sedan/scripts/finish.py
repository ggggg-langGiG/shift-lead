"""copies scripts, writes parts.json from the exported file"""
import json, struct, os, shutil, re
O = '../out'; b = open(O + '/sedan.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
tri = lambda m: sum(j['accessors'][p['indices']]['count'] // 3 for p in j['meshes'][m]['primitives']); N = {o['name']: o for o in j['nodes']}; T = {k: tri(o['mesh']) for k, o in N.items() if 'mesh' in o}
hi = T['sedan_hi'] + sum(v for k, v in T.items() if k.startswith('Wheel'))
d = [dict(name='sedan', glb='sedan.glb', source='sedan-source.blend', what='Mid-size four-door family sedan, about eight years old, silver-blue metallic, bright window line, five-spoke alloys, dust on the sills. Own design, invented plate KD 7315.',
 gameSource="one of the parked cars in the lot (models/cars.glb.js 'Sedan'); not wired into the game", origin='on the ground, middle of the car; +y up, nose +z, driver side +x', size=[1.94, 1.35, 4.37],
 triangles=dict(hi=hi, mid=T['sedan_mid'], lo=T['sedan_lo']), materials=['SedanBody (one 1024 texture set: colour, normal; roughness/metal 512)', 'CarGlass (alpha blend, no texture; can be shared by all cars)'],
 movingParts=[dict(object=k, moves='turns about its own x axis (rolling); front ones also about y (steering). Children of sedan_hi', pivot=[round(x, 4) for x in N[k].get('translation', [0, 0, 0])]) for k in ('WheelFL', 'WheelFR', 'WheelRL', 'WheelRR')],
 gameStates='none (parked)', placedBy='same units, axle positions and wheel size as the old Sedan, so the game scale CAR_K applies unchanged', notes='Show one of sedan_hi / sedan_mid / sedan_lo at a time. mid and lo have their wheels built in. Doors do not open in the game file. In the source the front and rear doors are separate objects per side pair (DoorL_*, DoorRL_* hold both sides), wheels hang on empties at the axles; Unreal: import the .blend export or the GLB, 1 unit = 1 m. Left and right body sides share texture space in the GLB (mirrored); the source has its own unwraps.')]
json.dump(d, open(O + '/parts.json', 'w'), indent=1); os.makedirs(O + '/scripts', exist_ok=True)
for f in 'surf kit simplify scene wheel sedan_shape sedan look shoot game_mesh bake pack export shoot_game sheet finish'.split(): shutil.copy(f + '.py', O + '/scripts/')
shutil.copy('three_check.js', O + '/scripts/'); shutil.copy('chain.sh', O + '/scripts/')
open(O + '/scripts/README.txt', 'w').write('Order: sedan.py h=.0145 (parts), game_mesh.py (light meshes), bake.py, pack.py (textures), export.py glb, export.py blend, shoot.py / shoot_game.py (pictures).\nsedan_shape.py is the body formula. Only bake, export and the pictures need Blender (bpy).\n')
bad = [f for r, _, fs in os.walk(O) for f in fs if re.search(('/t' + 'mp/|@[a-z]+[.]com|/ho' + 'me/').encode(), open(os.path.join(r, f), 'rb').read())]; print('size', sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(O) for f in fs) / 1e6, 'paths found in:', bad, d[0]['triangles'])
