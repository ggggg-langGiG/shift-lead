"""Takes the watcher eye's ring (WatcherEye_Head) out of the fixed scenery and stands it there as a movable piece the code can find,
exactly as tools/build_level.py does for the eyeball and lids. Safe to run twice. Saves Lvl_Plant only if everything was right.
bash tools/ue.sh free_eye_head.py free_eye_head"""
import unreal, json
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; D = json.load(open(f'{R}/build/full/plant.json')); say = lambda *a: print('SL', *a); PART = 'WatcherEye_Head'
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
def main():
    if not LE.load_level('/Game/ShiftLead/Lvl_Plant'): return say('EYE FAILED: map did not open, nothing saved')
    (g, m, l, q, s, col), = [p for p in D['places'] if p[1].endswith('_' + PART)]
    acts = EA.get_all_level_actors(); old = [a for a in acts if a.actor_has_tag('SLPart') and a.actor_has_tag(PART)]
    inst = [(a, c) for a in acts for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent) if c.get_editor_property('static_mesh') and c.get_editor_property('static_mesh').get_name() == m and c.get_instance_count()]
    lid = [a for a in acts if a.actor_has_tag('SLPart') and a.actor_has_tag('WatcherEye_LidUpper')]
    say('ring in the scenery', sum(c.get_instance_count() for _, c in inst), '| on its own', len(old), '| upper lid', len(lid))
    if old and not inst: return say('EYE already done, nothing changed')
    if old or len(inst) != 1 or inst[0][1].get_instance_count() != 1 or len(lid) != 1: return say('EYE FAILED: not what was expected, nothing saved')
    a = EA.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*l), unreal.Rotator()); a.set_actor_label(PART); a.set_folder_path('Parts'); a.tags = ['SLPart', PART, 'SL']
    c = a.static_mesh_component; c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_static_mesh(inst[0][1].get_editor_property('static_mesh'))
    a.set_actor_transform(unreal.Transform(unreal.Vector(*l), unreal.Quat(*q).rotator(), unreal.Vector(*s)), False, True); c.set_collision_profile_name('BlockAll'); c.set_editor_property('can_ever_affect_navigation', False)
    p, e = a.get_actor_location(), lid[0].get_actor_location()
    if (p - e).length() > .1: EA.destroy_actor(a); return say('EYE FAILED: ring and lid do not share their middle', p, e, 'nothing saved')
    inst[0][0].modify(); inst[0][1].modify(); ok = inst[0][1].remove_instance(0)
    if not ok or inst[0][1].get_instance_count(): return say('EYE FAILED: could not take it out of the scenery, nothing saved')
    say('ring now on its own at', p, a.get_actor_rotation(), c.get_editor_property('mobility')); say('EYE DONE saved', LE.save_current_level())
main()
