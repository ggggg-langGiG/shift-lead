"""Labelled pictures and the parts list for out/.  usage: publish.py"""
import sys, os, json; sys.path.insert(0, '../pylib')
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from people import PEOPLE
P = '../out/photos/'; F = lambda n: ImageFont.load_default(n); BG, FG = (235,235,235), (30,30,30)
def bar(im, texts, h=30, n=20):
    o = Image.new('RGB', (im.width, im.height+h), BG); o.paste(im, (0,h)); d = ImageDraw.Draw(o)
    for x, t in texts: d.text((x+8, 3), t, fill=FG, font=F(n))
    return o
def fit(o, w): return o.resize((w, round(o.height*w/o.width)), Image.LANCZOS)
who = [w for w in PEOPLE if os.path.exists(f'../work/{w}/te.png') and os.path.exists(f'../out/{w}-hi.glb')]
for w in who:
    te = Image.open(f'../work/{w}/te.png').convert('RGB'); cw = 220; keep = [0,1,2,3,4,5,7,8]; names = ['Idle','Walk','Walk','Run','Run','Carry','Push','Drive']
    if w == 'driver': keep = list(range(9)); names.insert(6, 'Forklift')
    a = Image.new('RGB', (cw*len(keep), te.height))
    for i, k in enumerate(keep): a.paste(te.crop((k*cw,0,k*cw+cw,te.height)), (i*cw,0))
    fit(bar(a, [(i*cw, n) for i, n in enumerate(names)]), 1400).save(P+f'{w}-poses.jpg', quality=88)
    r = [Image.open(f'../work/{w}/cmp_{k}_{n}.png').convert('RGB') for k in ('full','head') for n in ('hi','game')]; im = Image.new('RGB', (sum(i.width for i in r), r[0].height)); x = 0; tx = []
    for i, n in zip(r, ('Detailed','Game','Detailed','Game')): im.paste(i, (x,0)); tx.append((x,n)); x += i.width
    fit(bar(im, tx, 44, 30), 1400).save(P+f'{w}-detailed-vs-game.jpg', quality=88)
if os.path.exists('../work/lineup.png'):
    a = Image.open('../work/lineup.png').convert('RGB'); a = fit(a, 1400); n = ['Shift Lead','Crew, Blue Vest (Helper)','Crew, Green Vest (Coworker)','Forklift Driver']; bar(a, [(i*350, t) for i, t in enumerate(n)], 34, 21).save(P+'all-people-line-up.jpg', quality=90)
what = dict(lead='Shift lead', crew='Crew member: helper with the blue vest, coworker with the green vest', driver='Forklift driver')
src = dict(lead='player character', crew='helper, coworker and pallet-jack driver', driver='forklift driver')
lod = dict(hi='close up, all clips', mid='middle distance', lo='far away'); old = json.load(open('../out/parts.json')); parts = []
for w in who:
    R = json.load(open(f'../work/{w}/report.json')); C = PEOPLE[w]; N = C['name']
    for l in ('hi','mid','lo'):
        V = np.load(f'../work/{w}/skin_{l}.npz')['V']*.01*C['scale']; sz = [round(float(x), 2) for x in np.ptp(V, axis=0)]
        nt = 'rest pose is a 35 degree A-pose; size is given in the rest pose'
        if w == 'crew': nt += '. Vest colour: the file carries the blue vest. For green, give material CrewBody the picture crew-body-color-green-1024.jpg (512 for mid and lo) as its colour map; same layout, so nothing else changes. In three r128: clone the material, load the picture, set flipY = false and encoding = sRGBEncoding'
        parts.append(dict(name=f'{w} {l}', glb=f'{w}-{l}.glb', what=f'{what[w]}, {lod[l]}', gameSource=src[w], origin='floor, between the feet, facing +z', size=sz, triangles=R[l]['triangles'], materials=[f'{N}Head (alpha cut-out .42, double sided)', f'{N}Body (double sided)'],
            movingParts=f'{BONES}-bone skeleton, at most 4 weights a point; same bones for everybody' if (BONES := 57) else '', gameStates=['Idle 6.0 s','Walk 1.07 s','Run 0.70 s','Drive 4.0 s','Push 2.0 s (once)','Carry 3.0 s'] if l == 'hi' else f'uses the clips of {w}-hi.glb (same bone names)', placedBy='game code', notes=nt))
def sp(w):
    s = PEOPLE[w]['scale']; return dict(walk_m_per_s=round(1.134*s,3), run_m_per_s=round(2.85*s,3), drive=f'hips {.525*s:.3f} m above the floor, wheel centre {.85*s:.2f} m up and {.43*s:.2f} m ahead of the origin, wheel radius {.165*s:.3f} m, tilted back', push=f'finger presses at half time, about {1.2*s:.2f} m up, a little right of the middle', carry=f'hands {.43*s:.2f} m apart at the wrists, {1.08*s:.2f} m up, for a box about {.38*s:.2f} m wide')
old['parts'] = parts; old['clips'] = dict(note='all clips stay in place; move the person at these speeds so the feet do not slide. Clips fit the person they come with: use each person\'s own file', **{w: sp(w) for w in who})
old['unreal']['source'] = '<who>-source.blend: 1 unit = 1 m, scale applied, 2048 pictures packed, three meshes, all clips as NLA tracks; crew-source.blend also holds the green vest as material CrewBodyGreen'
old['unreal']['note'] = 'bones keep the names the browser game looks for; the list gives the Unreal mannequin name for each, for a retarget. Unreal has no root bone here: Hips is the top bone. LeftVest, RightVest, LeftVestSide, RightVestSide and VestWaist only keep the hem of the vest clear of the thighs (and lay it on the lap when seated) and have no Unreal twin'
old['build'] = 'scripts/src: four.sh <who> makes the shapes, all.sh <who> makes pictures, mesh, skeleton and files. hem_<who>.json holds the small corrections of the vest hem per clip (made by hemfit.py). who.py holds every number that differs between the people. Left and right arms and boots share the same place in the picture'
json.dump(old, open('../out/parts.json','w'), indent=1); print([(p['name'], p['triangles'], p['size']) for p in parts])
