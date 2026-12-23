"""Takes pictures of a map.  SL_MAP, SL_SHOTS = json [[name, [x,y,z], [pitch,yaw], fov], ...], SL_WAIT frames before each"""
import unreal, json, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; S = json.loads(os.environ['SL_SHOTS']); W = int(os.environ.get('SL_WAIT', '150'))
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); WANT = os.environ['SL_MAP']
EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); st = dict(i=-1, n=0, task=None)
unreal.SystemLibrary.execute_console_command(None, 'r.ScreenPercentage 100')
cam = None
def tick(dt):
    global cam
    st['n'] += 1
    if cam is None:
        if st['n'] < 60: return
        have = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name()
        print('SL map', have)
        if WANT not in have: print('SL WRONG MAP'); unreal.unregister_slate_post_tick_callback(h); unreal.SystemLibrary.quit_editor(); return
        cam = EA.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 0)); cam.camera_component.set_editor_property('constrain_aspect_ratio', False)
    if st['i'] < 0 or (st['task'] and st['task'].is_task_done() and st['n'] > 5):
        st['i'] += 1; st['task'] = None; st['n'] = 0
        if st['i'] >= len(S):
            unreal.unregister_slate_post_tick_callback(h); print('SL shots done'); unreal.SystemLibrary.quit_editor(); return
        n, p, r, f = S[st['i']]; rot = unreal.Rotator(pitch=r[0], yaw=r[1], roll=0)
        cam.set_actor_location_and_rotation(unreal.Vector(*p), rot, False, False); cam.camera_component.set_field_of_view(f)
        LE.pilot_level_actor(cam); LE.editor_set_game_view(True) if hasattr(LE, 'editor_set_game_view') else None
    elif st['task'] is None and st['n'] == W:
        st['task'] = unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, f"{R}/build/shots/{S[st['i']][0]}.png", cam); st['n'] = 0
h = unreal.register_slate_post_tick_callback(tick)
