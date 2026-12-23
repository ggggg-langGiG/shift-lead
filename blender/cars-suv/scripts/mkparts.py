import json, struct, os
b = open('out/suv.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); N = j['nodes']
def tri(i): o = N[i]; t = sum(j['accessors'][p['indices']]['count'] // 3 for p in j['meshes'][o['mesh']]['primitives']) if 'mesh' in o else 0; return t + sum(tri(c) for c in o.get('children', []))
tops = {N[i]['name']: tri(i) for i in j['scenes'][0]['nodes']}; print(tops, [m['name'] for m in j['materials']], len(j.get('images', [])))
json.dump([{
 'name': 'suv', 'glb': 'suv.glb', 'source': 'cars-source.blend', 'what': "the lead's black SUV, own design, with cabin and an opening driver's door",
 'gameSource': 'js/intro.js carStart / carFit / carPt; replaces models/car.glb.js', 'origin': 'middle of the car on the ground, nose +z, driver +x, metres (the game scales it by CAR_K)',
 'size': [2.18, 1.71, 4.63], 'oldSize': 'about 2.07 over mirrors, 1.73 high, 4.61 long', 'triangles': tops, 'materials': [m['name'] for m in j['materials']],
 'movingParts': [
  {'object': 'DoorL', 'pivot': [.85, 0, .995], 'moves': 'rotation.y 0 to -1.2 opens (same sign and angle as the game, CAR_OPEN 1.2)'},
  {'object': 'SteerFL, SteerFR', 'pivot': [.775, .376, 1.432], 'moves': 'rotation.y steers; brake caliper stays with it'}, {'object': 'WheelFL, WheelFR, WheelRL, WheelRR', 'pivot': 'axle middle, z 1.432 / -1.298, y .376', 'moves': 'rotation.x rolls (inside the Steer node)'},
  {'object': 'SteeringWheel', 'pivot': [.42, .965, .64], 'moves': 'turns round its own tilted column (tilt .40 rad)'}, {'object': 'HeadLights, TailLights', 'moves': 'nothing; switch their material glow on and off'}],
 'gameStates': ['SUV_hi: near and opening scene', 'SUV_mid: far; same names ending in _mid; lamps are part of the body there'],
 'sitting': {'model': 'people/lead-hi.glb', 'clip': 'Drive', 'offset': [.42, .115, .21], 'offsetAxes': 'x to the driver side, y up, z forward, metres from the car origin', 'hipJoint': [.42, .641, .185], 'cushionTopUnderHips': .48},
 'placedBy': 'buildLot MY_STALL, LOT.car',
 'notes': ["The old door pivot was .6, 0, 1.07 (inside the car). This one sits where a real hinge is, so any point written in the door's own metres shifts: new = old + (-.25, 0, .075).",
  "carFit adds dark boxes for floor, seats, dash and door lining to the old hollow model: leave those out with this one.", "Both front seats are shaped to the lead in the Drive clip: thighs on the cushion, back on the backrest, 3 cm from head to head rest. Not yet tried with the getting-out clip.",
  'Glass and lamp covers are see-through by alpha. Paint uses clear coat (MeshPhysicalMaterial in three r128).', 'The rims are a little lighter and less metallic in the GLB than in the source, for the hall light.']}], open('out/parts.json', 'w'), indent=1)
