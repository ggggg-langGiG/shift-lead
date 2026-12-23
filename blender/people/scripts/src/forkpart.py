"""Adds the seat in the forklift to parts.json and makes the three-view picture.  usage: forkpart.py pictures-prefix (run after publish.py)"""
import sys, json, os; sys.path.insert(0, '../pylib'); from PIL import Image, ImageDraw, ImageFont
P = '../out/parts.json'; d = json.load(open(P))
for p in d['parts']:
    if p['name'] == 'driver hi' and 'Forklift 4.0 s' not in p['gameStates']: p['gameStates'].append('Forklift 4.0 s')
d['clips']['driver']['forklift'] = dict(clip='Forklift', loop=True, seconds=4.0, onlyIn=['driver-hi.glb','driver-source.blend'], forklift='forklift-ai.glb', parent='Forklift_Body', rootOffset=[0, .44, -.47], rotation=[0, 0, 0], scale=1.25, meaning='put the root of driver-hi.glb at rootOffset in the forklift own coordinates (y up, forks +z) with this uniform scale; no other offset. The origin is the cab floor under the hips', wheel='made for the steering wheel at rest; both hands slide about 4 degrees back and forth along the rim. If the wheel is turned by the game, turn it only a little: the hands do not follow', measured='game units x 100, whole loop: palms on the rim (0.1 to 0.2 pressed in, deepest hand point 0.9), belly to rim 0.7 free, left sole 0.2 above the mat, right boot 0.2 from the pedal, cap about 11 under the guard, buttocks 2.5 into the cushion, thighs up to 6 at its front edge, back up to 3.6 into the backrest')
json.dump(d, open(P,'w'), indent=1)
a = [Image.open(f'{sys.argv[1]}_{k}.png').convert('RGB').resize((466,466), Image.LANCZOS) for k in ('front','side','hands')]; o = Image.new('RGB', (1400, 496), (235,235,235)); t = ImageDraw.Draw(o)
for i, (im, n) in enumerate(zip(a, ('Front three-quarter','Side','Hands on the wheel'))): o.paste(im, (i*467,30)); t.text((i*467+8,4), n, fill=(30,30,30), font=ImageFont.load_default(20))
o.save('../out/photos/driver-in-forklift.jpg', quality=90)
