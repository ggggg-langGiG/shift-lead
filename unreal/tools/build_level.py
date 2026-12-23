"""Stands every copy from plant.json in a new map.   SL_SET=test|full"""
import unreal, json, os, glob
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; SET = os.environ.get('SL_SET', 'test')
DST = '/Game/ShiftLead/' + ('Plant' if SET == 'full' else 'Test'); MAP = '/Game/ShiftLead/' + ('Lvl_Plant' if SET == 'full' else 'Lvl_Test')
D = json.load(open(f'{R}/build/{SET}/plant.json')); say = lambda *a: print('SL', *a)
NOHIT = {'jugs', 'floor paint', 'landscape', 'roof hall', 'roof warehouse', 'cap feed'}      # nothing to bump into
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
SO = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); SL = unreal.SubobjectDataBlueprintFunctionLibrary
say('new level', LE.new_level(MAP, False) if not unreal.EditorAssetLibrary.does_asset_exist(MAP) else LE.load_level(MAP))
for a in EA.get_all_level_actors():
    if a.actor_has_tag('SL'): EA.destroy_actor(a)
def spawn(cls, name, folder, loc=(0, 0, 0), rot=(0, 0, 0)):          # rot = roll, pitch, yaw
    a = EA.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot)); a.set_actor_label(name); a.set_folder_path(folder); a.tags = ['SL']; return a
tinted = {n for n, d in D['materials'].items() if d['tint']}
# what the lanes move or draw themselves: handoff/*/static_out.json = [{"group", "name", "why", "mode": "actor" | "remove"}, ...]
# only the lanes named in handoff/5-unreal/lanes-in.txt count (or SL_LANES=all): a piece must not go before the code that draws it is in
LI = f'{R}/handoff/5-unreal/lanes-in.txt'; IN = set((os.environ.get('SL_LANES') or (open(LI).read() if os.path.exists(LI) else '')).split())
OUT = {}; used = set(); name = lambda m: m.split('_', 2)[2]
for f in sorted(glob.glob(f'{R}/handoff/*/static_out.json')) if SET == 'full' else []:
    lane = os.path.basename(os.path.dirname(f))
    if lane not in IN and 'all' not in IN: say('waiting, not brought in yet:', lane); continue
    try: rows = json.load(open(f, encoding='utf-8-sig'))
    except Exception as e: say('CANNOT READ', lane, e); continue
    for r in rows:
        k = (r.get('group'), r.get('name')); mode = r.get('mode')
        if mode not in ('actor', 'remove') or not k[1]: say('BAD LINE', lane, r); continue
        if k in OUT and OUT[k][0] != mode: say('TWO LANES DISAGREE', k, OUT[k], (mode, lane), '-> remove'); mode = 'remove'
        OUT[k] = (mode, lane)
def wish(g, m):
    for k in ((g, name(m)), (None, name(m))):
        if k in OUT: used.add(k); return OUT[k][0]
groups = {}; loose = []; left = 0
for g, m, l, q, s, c in D['places']:
    w = wish(g, m)
    if w == 'remove': left += 1
    elif w == 'actor': loose.append((g, m, l, q, s, c))
    else: groups.setdefault(g, {}).setdefault(m, []).append((l, q, s, c))
for k in OUT:
    if k not in used: say('NO SUCH PIECE', k, OUT[k])
def solid_piece(g, m):
    lib = name(m)
    if g == 'landscape' and 'grass_field' in lib.lower(): return True
    return g not in NOHIT and not lib.startswith('Jug') and 'Soft' not in lib
count = 0
for g, ms in groups.items():
    a = spawn(unreal.Actor, 'Plant ' + g, 'Plant'); root = SO.k2_gather_subobject_data_for_instance(a)[0]
    for m, items in ms.items():
        mesh = unreal.load_asset(f'{DST}/Meshes/{m}')
        if not mesh: say('NO SHAPE', m); continue
        nanite = mesh.get_editor_property('nanite_settings').get_editor_property('enabled')
        cls = unreal.InstancedStaticMeshComponent if nanite or len(items) < 30 else unreal.HierarchicalInstancedStaticMeshComponent
        h, why = SO.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=cls, blueprint_context=None))
        c = SL.get_object(SL.get_data(h))
        if not c: say('NO PART', m, why); continue
        c.set_mobility(unreal.ComponentMobility.STATIC); c.set_static_mesh(mesh)
        slots = D['meshes'][m]['slots']
        c.set_collision_profile_name('BlockAll' if solid_piece(g, m) else 'NoCollision')
        c.set_editor_property('can_ever_affect_navigation', False)
        c.add_instances([unreal.Transform(unreal.Vector(*l), unreal.Quat(*q).rotator(), unreal.Vector(*s)) for l, q, s, _ in items], False, True)
        if any(x in tinted for x in slots):
            c.set_num_custom_data_floats(3)
            for i, it in enumerate(items):
                for k in range(3): c.set_custom_data_value(i, k, it[3][k], False)
        if all(x and D['materials'][x]['alpha'] < 1 for x in slots) or g in ('floor paint',): c.set_cast_shadow(False)
        count += c.get_instance_count()
for i, (g, m, l, q, s, col) in enumerate(loose):         # each copy on its own, movable, for a lane's code to find by its tags
    mesh = unreal.load_asset(f'{DST}/Meshes/{m}')
    if not mesh: say('NO SHAPE', m); continue
    a = spawn(unreal.StaticMeshActor, f'{name(m)} {i}', 'Parts'); a.tags = ['SLPart', name(m), 'SL']; c = a.static_mesh_component
    c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(mesh); a.set_actor_transform(unreal.Transform(unreal.Vector(*l), unreal.Quat(*q).rotator(), unreal.Vector(*s)), False, True)
    c.set_collision_profile_name('BlockAll' if solid_piece(g, m) else 'NoCollision'); c.set_editor_property('can_ever_affect_navigation', False)
    if any(x in tinted for x in D['meshes'][m]['slots']) and col != [1, 1, 1]: say('COLOUR LOST on its own', name(m), col)
    count += 1
say('stood', count, 'of', len(D['places']), '| on their own', len(loose), '| left out', left, '| missing', len(D['places']) - left - count)
exec(open(f'{R}/tools/light_level.py').read())
say('saved', LE.save_current_level())
if SET == 'full':                                        # anything an earlier export left behind (the map no longer uses it)
    P = {'Meshes': set(D['meshes']), 'Textures': {d[k] for d in D['materials'].values() for k in ('tex', 'normal') if d[k]}, 'Materials': {'MI_' + n for n in D['materials']}}
    old = [p.split('.')[0] for f, keep in P.items() for p in unreal.EditorAssetLibrary.list_assets(f'{DST}/{f}') if p.split('.')[-1] not in keep]
    for p in old: unreal.EditorAssetLibrary.delete_asset(p)
    say('left-overs deleted', len(old), old[:10])
say('DONE')
