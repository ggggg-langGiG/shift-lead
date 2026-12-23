"""Only swaps the lights in Lvl_Plant."""
import unreal, json, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; D = json.load(open(f'{R}/build/full/plant.json')); say = lambda *a: print('SL', *a)
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
say('load', LE.load_level('/Game/ShiftLead/Lvl_Plant'))
for a in EA.get_all_level_actors():
    if str(a.get_folder_path()) == 'Light': EA.destroy_actor(a)
def spawn(cls, name, folder, loc=(0, 0, 0), rot=(0, 0, 0)):
    a = EA.spawn_actor_from_class(cls, unreal.Vector(*loc), unreal.Rotator(*rot)); a.set_actor_label(name); a.set_folder_path(folder); a.tags = ['SL']; return a
exec(open(f'{R}/tools/light_plant.py').read()); say('saved', LE.save_current_level())
