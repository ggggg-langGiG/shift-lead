"""Opens the saved project and counts what is really in the map, and that the C++ module is loaded. Changes nothing."""
import unreal, json
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; D = json.load(open(f'{R}/build/full/plant.json')); say = lambda *a: print('SL', *a)
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
say('load', LE.load_level('/Game/ShiftLead/Lvl_Plant')); n = 0; loose = 0; got = {}; empty = 0
for a in EA.get_all_level_actors():
    if a.actor_has_tag('SLPart'): loose += 1
    for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
        m = c.get_editor_property('static_mesh')
        if not m: empty += 1; continue
        got[m.get_name()] = got.get(m.get_name(), 0) + c.get_instance_count(); n += c.get_instance_count()
want = {}
for p in D['places']: want[p[1]] = want.get(p[1], 0) + 1
say('copies', n, 'on their own', loose, 'of', len(D['places']), '| shapes used', len(got), 'of', len(want), '| parts without a shape', empty, '| wrong counts', [k for k in want if got.get(k) != want[k]][:8])
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world(); say('game mode', w.get_world_settings().get_editor_property('default_game_mode').get_name(), '| player starts', len([a for a in EA.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]))
try: say('C++ class', unreal.load_object(None, '/Script/ShiftLeadGame.SLSim'))
except Exception as e: say('C++ class MISSING', e)
