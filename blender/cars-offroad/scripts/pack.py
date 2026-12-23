"""parts.json and the scripts folder, numbers read from the finished GLB"""
import json, struct, os, shutil, numpy as np
b = open('../out/offroad.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20 + n]); A = J['accessors']; tri = {}
for o in J['nodes']:
    if 'mesh' in o: pr = J['meshes'][o['mesh']]['primitives']; tri[o['name']] = sum(A[p['indices']]['count'] // 3 for p in pr); lo = np.min([A[p['attributes']['POSITION']]['min'] for p in pr], 0); hi = np.max([A[p['attributes']['POSITION']]['max'] for p in pr], 0); o['_'] = (lo, hi)
body = next(o for o in J['nodes'] if o['name'] == 'offroad_hi')['_']; w = [k for k in tri if 'wheel' in k]; pos = {o['name']: [round(v, 3) for v in o.get('translation', [0, 0, 0])] for o in J['nodes']}
d = [dict(name='offroad', glb='offroad.glb', what='Parked car: boxy four-door 4x4, forest green, black flares, steel bumpers, roof rack with traction boards, spare wheel on the tailgate, dried mud. Own design.',
  gameSource='js/intro.js carsStart/carsFit (replaces "Offroad")', origin='on the ground, middle of the car, nose +z, y up', size=[round(float(body[1][0] - body[0][0]), 2), round(float(body[1][1]), 2), round(float(body[1][2] - body[0][2]), 2)], sizeNote='width includes the mirrors; without them 1.91',
  triangles=dict(hi=tri['offroad_hi'] + sum(tri[k] for k in w), hiBody=tri['offroad_hi'], perWheel=tri[w[0]], mid=tri['offroad_mid'], lo=tri['offroad_lo']), materials=[m['name'] for m in J['materials']], textures='one 1024 set: colour, normal, occlusion/roughness/metal', movingParts=[dict(object=k, moves='turns about x', pivot=pos[k]) for k in w],
  gameStates=[], placedBy='LOT.parked (seeded parking spots)', notes='offroad_hi holds the four wheels as children. _mid and _lo are one mesh each, wheels included. Show one level at a time. All six are at the same origin. In offroad-source.blend the five wheels share one mesh, and the mud is a node material (bake or rebuild it in Unreal).')]
json.dump(d, open('../out/parts.json', 'w'), indent=1); os.makedirs('../out/scripts', exist_ok=True)
for f in 'texfix.py surf.py kit.py simplify.py scene.py pieces.py offroad_shape.py offroad.py mudwheel.py mats.py oshoot.py lowparts.py game.py assemble.py gshoot.py source.py pack.py sheet.py raw.py three_check.js'.split(): shutil.copy(f, '../out/scripts/' + f)
print(json.dumps(d[0]['triangles']), d[0]['size'], len(b))
