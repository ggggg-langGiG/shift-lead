"""puts the pictures together and fills out/"""
import json, os, re, shutil
from PIL import Image
os.makedirs('../out/photos', exist_ok=True); os.makedirs('../out/scripts', exist_ok=True)
o = Image.new('RGB', (1400, 900)); [o.paste(Image.open(f'p_detail_{v}.jpg'), ((i % 2) * 700, (i // 2) * 450)) for i, v in enumerate(('front', 'side', 'rear', 'close'))]; o.save('../out/photos/compact.jpg', quality=90)
o = Image.new('RGB', (1400, 900)); [o.paste(Image.open(f'p_both_{v}.jpg'), (0, i * 450)) for i, v in enumerate(('two', 'tworear'))]; o.save('../out/photos/compact-game.jpg', quality=90)
t = open('check.log').read(); r = json.loads(t[:t.rindex('}') + 1]); print({k: v['triangles'] for k, v in r.items()}, t[t.rindex('}') + 1:])
hi = r['compact_hi']; W = [round(b - a, 3) for a, b in zip(*hi['box'])]
json.dump([dict(name='compact', glb='compact.glb', source='compact-source.blend', what='small three-door economy car, faded red, parked in the lot', gameSource="intro.js carsFit: the parked car named 'Compact'", origin='on the ground, middle of the car, +y up, nose +z', size=W, triangles={k[8:]: v['triangles'] for k, v in r.items()}, materials=hi['materials'], textures='one 1024 set (colour, metal/rough, normal) + a 16x4 colour strip for the glass',
 movingParts=[dict(object=f'compact_<hi|mid|lo>_wheel_{n}', moves='rolls about its own x axis; front ones also steer about y', pivot=p) for n, p in (('FL', [.688, .268, 1.110]), ('FR', [-.688, .268, 1.110]), ('RL', [.688, .268, -.995]), ('RR', [-.688, .268, -.995]))],
 gameStates='none (parked). The scuffed hubcap is the front left one', placedBy='LOT.parked in intro.js', notes='Show one of compact_hi / _mid / _lo at a time. +x is the driver side. In the .blend the driver door and its glass, handle and mirror are separate DoorL_* objects (both sides mirrored in one object). Plate, sticker and permit texts are made up. Side views share one picture, so left and right have the same dust.')], open('../out/parts.json', 'w'), indent=1)
for f in ('surf.py', 'kit.py', 'simplify.py', 'scene.py', 'compact_shape.py', 'compact_lines.py', 'compact.py', 'far.py', 'wheel.py', 'look.py', 'car.py', 'game.py', 'shoot.py', 'save.py', 'cam.py', 'check.js', 'pack.py', 'all.sh'): shutil.copy(f, '../out/scripts/' + f)
