"""Stands every copy from plant.json in a new map.   SL_SET=test|full"""
import unreal, json, os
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
groups = {}
for g, m, l, q, s, c in D['places']: groups.setdefault(g, {}).setdefault(m, []).append((l, q, s, c))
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
        slots = D['meshes'][m]['slots']; lib = m.split('_', 2)[2]
        solid = g not in NOHIT and not lib.startswith('Jug') and 'Soft' not in lib
        if g == 'landscape' and any(k in lib.lower() for k in ('grass_field',)): solid = True
        c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
        c.set_editor_property('can_ever_affect_navigation', False)
        c.add_instances([unreal.Transform(unreal.Vector(*l), unreal.Quat(*q).rotator(), unreal.Vector(*s)) for l, q, s, _ in items], False, True)
        if any(x in tinted for x in slots):
            c.set_num_custom_data_floats(3)
            for i, it in enumerate(items):
                for k in range(3): c.set_custom_data_value(i, k, it[3][k], False)
        if all(x and D['materials'][x]['alpha'] < 1 for x in slots) or g in ('floor paint',): c.set_cast_shadow(False)
        count += c.get_instance_count()
say('stood', count, 'of', len(D['places']))
exec(open(f'{R}/tools/light_level.py').read())
say('saved', LE.save_current_level()); say('DONE')
