"""Finer shapes for the pieces seen from close by, taken from the detailed ...-source.blend files.
   blender -b --factory-startup --python make_models.py            nothing in shift-lead is saved; writes fine.glb, old.glb, models.json here
Each keeps its name, origin, size and material slots; slot and painted-on colour are taken from the old shape, from the face nearest to each new one.
old.glb holds the same pieces exactly as they are now, to put them back."""
import bpy, bmesh, json, os, re, sys, collections, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(H + '/../..'); D = json.load(open(R + '/build/full/plant.json')); S = R + '/shift-lead/blender/'
copies = collections.Counter(p[1] for p in D['places']); short = lambda n: n[8:]
WANT = {      # source folder: names (a pattern on the name without its number)
 'warehouse': r'SignText_.*|SignBoard_.*|LaneTag|SignHangerClip',
 'building': r'WallText_.*|ColumnYellow_1[13]|SideDoor_Leaf|CatwalkLadder',
 'conveyors': r'GuideRails_1200|GuideRails_Bend90|BeltFrame_Bend90|BeltLegs|BeltJoint_.*|BeltSensorBracket|FenceFrame_.*|FencePost_.*|CurtainPost_.*|SafetyRail.*|CrossoverStairs|LightPole',
 'robots': r'Robot_.*|Rack_Roller|DropZone_GuideRails|PickZone_GuideRails|RackSection_.*|RackPusher_.*|PickZone_SplitterPaddle|[DP]\w+Zone_TransferRollers',
 'cabinets': r'HeadCarriage|HeadCarriage_001|Pusher|Pusher_001|Kicker', 'caps': r'Carriage|Claw\d(_Finger\d)?|KickerPlate|SamplingHead|PickupTube',
 'plantprops': r'HangingSign|StepStand|Broom|Dustpan|InspectionClipboard|HandJack_.*|StretchWrap', 'dock': r'DockPost|DockBumper|Pallet',
 'smallparts': r'StackLight_Lamp_.*|BeaconAmber_Lamp|PanelLamp_Lamp|\w+_EStop_Button', 'vehicles': r'Steering_Wheel|Wheel_.*|Carriage_001|Forks_.*|Mast_Outer|SideShift',
 'jug': r'Jug_(Body|Cap)_(mid|lo)'}
SRC = {'HeadCarriage_001': 'HeadCarriage.001', 'Pusher_001': 'Pusher.001', 'Carriage_001': 'Carriage', 'Jug_Body_mid': 'Jug_Body_hi', 'Jug_Body_lo': 'Jug_Body_hi', 'Jug_Cap_mid': 'Jug_Cap_hi', 'Jug_Cap_lo': 'Jug_Cap_mid'}
bpy.ops.wm.read_factory_settings(use_empty=True)
def arrays(me): f = lambda c, a, n, t='f4': (lambda x: (c.foreach_get(a, x), x)[1])(np.empty(len(c) * n, t)); return f
# ------------------------------------------------ the old shapes
bpy.ops.import_scene.gltf(filepath=R + '/build/full/meshes.glb'); OLD = {}
for o in list(bpy.data.objects):
    if o.type == 'MESH': OLD[re.sub(r'\.\d+$', '', o.name)] = o
jobs = []
for n in D['meshes']:
    for f, p in WANT.items():
        if re.fullmatch(p, short(n)) and not (short(n) == 'Carriage_001' and f != 'vehicles'): jobs.append((n, f)); break
out = {}; new = []
def wire(me):                 # the detailed fence has every wire; the plant hangs its own see-through mesh picture in the frame
    k = [i for i, m in enumerate(me.materials) if m and m.name.startswith('GalvanisedWire')]
    if k: b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in k], context='FACES'); b.to_mesh(me); b.free()
def look(m):                  # base colour of a source material
    n = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.node_tree else None; i = n.inputs['Base Color'] if n else None
    return None if not i or i.is_linked else tuple(i.default_value[:3])
for f in WANT:
    mine = [n for n, k in jobs if k == f]
    with bpy.data.libraries.load(S + f'{f}/{f}-source.blend', link=False) as (a, b):
        have = set(a.objects); ask = {n: SRC.get(short(n), short(n)) for n in mine}; b.objects = [v for v in dict.fromkeys(ask.values()) if v in have]
    got = {}
    for o, v in zip(b.objects, [v for v in dict.fromkeys(ask.values()) if v in have]): got[v] = o
    for n in mine:
        s = got.get(ask[n]); old = OLD[n]; info = D['meshes'][n]
        if not s: print('SL NOT FOUND', f, n); continue
        if s.modifiers: print('SL HAS MODIFIERS', n)
        me = s.data.copy(); wire(me); tri = lambda m: sum(len(p.vertices) - 2 for p in m.polygons)
        if tri(me) <= info['tris'] * 1.08: continue
        v = np.array([c.co for c in me.vertices]); lo, hi = v.min(0) * 100, v.max(0) * 100; box = np.array([lo[0], -hi[1], lo[2], hi[0], -lo[1], hi[2]]); off = np.abs(box - np.array(info['min'] + info['max'])).max()
        if off > (.7 if 'Jug' not in n else 1): print('SL OTHER SIZE, LEFT', n, round(float(off), 2), 'cm'); continue
        # slot and paint: every source material goes where most of its area lies on the old shape
        om = old.data; T = BVHTree.FromPolygons([x.co for x in om.vertices], [p.vertices for p in om.polygons]); names = [re.sub(r'\.\d+$', '', m.name) for m in om.materials]; col = om.color_attributes[0] if om.color_attributes else None
        def paint(p):
            if not col: return None
            return tuple(round(c, 3) for c in (col.data[p.loop_start].color if col.domain == 'CORNER' else col.data[p.vertices[0]].color))
        vote = collections.defaultdict(collections.Counter); near = []
        for p in me.polygons:
            c, nn, i, dist = T.find_nearest(p.center); q = om.polygons[i]; k = (q.material_index, paint(q)); near.append(dist); vote[p.material_index][k] += p.area
        pick = {m: c.most_common(1)[0][0] for m, c in vote.items()}; sure = sum(c.most_common(1)[0][1] for c in vote.values()) / sum(sum(c.values()) for c in vote.values())
        srcm = [m.name if m else '' for m in me.materials]; uv = me.uv_layers.get('Tiling'); textured = any(D['materials'][x]['tex'] for x in names)
        if textured and not uv: print('SL NO TILE UV, LEFT', n); continue
        for m, (i, c) in pick.items():
            if m < len(me.materials) and look(me.materials[m]):
                d = D['materials'][names[i]]
                if d['vcol'] and not d['tex'] and d['color'] == [1, 1, 1] and me.materials[m].name.startswith('BoltSteel'): pick[m] = (i, c) = (i, (*look(me.materials[m]), 1.0))      # bolts so small the old shape had none to copy from
                a = look(me.materials[m]); d = D['materials'][names[i]]; b = [x * y for x, y in zip(d['color'], c or (1, 1, 1))]; e = max(abs(x - y) for x, y in zip(a, b))
                if e > .04: print('SL COLOUR', n, srcm[m], [round(x, 2) for x in a], '->', names[i], [round(x, 2) for x in b], 'share', [(k[0], k[1] and [round(z, 2) for z in k[1][:3]], round(v / sum(vote[m].values()), 2)) for k, v in vote[m].most_common(3)])
        idx = np.array([pick[p.material_index][0] for p in me.polygons], 'i4'); cols = np.array([(pick[p.material_index][1] or (1, 1, 1, 1)) for p in me.polygons], 'f4'); lt = np.array([p.loop_total for p in me.polygons])
        for u in [u.name for u in me.uv_layers if not uv or u.name != 'Tiling']: me.uv_layers.remove(me.uv_layers[u])
        if not textured and me.uv_layers:
            for u in [u.name for u in me.uv_layers]: me.uv_layers.remove(me.uv_layers[u])
        for c in [c.name for c in me.color_attributes]: me.color_attributes.remove(me.color_attributes[c])
        if col: ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', np.repeat(cols, lt, 0).ravel()); me.color_attributes.active_color = ca
        me.materials.clear()
        for m in om.materials: me.materials.append(m)
        me.polygons.foreach_set('material_index', idx); me.update()
        used = sorted({names[i] for i in idx}); lost = [x for x in names if x not in used]
        me.name = n + '_fine'; new.append((n, me)); out[n] = dict(source=f'{f}: {ask[n]}', old=info['tris'], new=tri(me), copies=copies[n], slots=names, off_cm=round(float(off), 2), box=[round(float(x), 3) for x in box], sure=round(sure, 3), far_cm=round(float(np.max(near)) * 100, 1),
                                              map={srcm[m] if m < len(srcm) else str(m): [names[k[0]], k[1]] for m, k in pick.items()}, unused=lost)
def write(name, items):
    sc = bpy.data.scenes.new(name); bpy.context.window.scene = sc; made = []
    for n, me in items:
        for o in list(bpy.data.objects):
            if o.name == n: o.name = 'x_' + n
        o = bpy.data.objects.new(n, me); o.name = n; sc.collection.objects.link(o); assert o.name == n; me.name = n; made.append(o)
    for m in bpy.data.materials: m.name = re.sub(r'\.\d+$', '', m.name) if re.sub(r'\.\d+$', '', m.name) in D['materials'] else m.name
    bpy.ops.export_scene.gltf(filepath=f'{H}/{name}.glb', export_format='GLB', use_active_scene=True, export_yup=True, export_apply=False, export_animations=False, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_extras=False)
    for o, (n, me) in zip(made, items): o.name = 'done_' + n; me.name = 'done_' + n
olds = [(n, OLD[n].data) for n, _ in new]; body = lambda n: 'Jug_Body' in n
helpers = [(k, next(OLD[n].data for n in OLD if n.endswith(e)).copy()) for k, e in (('Far1_BottleShape', 'Jug_Body_mid'), ('Far2_BottleShape', 'Jug_Body_lo'))]      # the old bottle shapes, for further away
write('old', olds); write('fine', [x for x in new if not body(x[0])]); write('jugs', [x for x in new if body(x[0])] + helpers)
json.dump(out, open(H + '/models.json', 'w'), indent=0)
for n, d in sorted(out.items(), key=lambda x: x[1]['sure']): print('SL', n, d['old'], '->', d['new'], 'x', d['copies'], 'off', d['off_cm'], 'sure', d['sure'], 'far', d['far_cm'], 'unused', d['unused'])
print('SL pieces', len(out), 'triangles as placed, now', sum(d['old'] * d['copies'] for d in out.values()), 'then', sum(d['new'] * d['copies'] for d in out.values()))
