"""Pictures from the running game exactly as the screen shows them (no re-render, so no false grain).
SL_LOOK = json [[name, [x,y,z], [pitch,yaw], fov, [console commands], {material name start: {setting: value}}], ...]
Settings stay for the pictures after; nothing is saved."""
import unreal, json, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; S = json.loads(os.environ['SL_LOOK']); W = int(os.environ.get('SL_WAIT', '240'))
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); UE = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); ML = unreal.MaterialEditingLibrary
say = lambda *a: print('SL', *a); st = dict(n=0, i=-1, asked=False, cam=None, t=0.0, f=0)
def cmd(c): unreal.SystemLibrary.execute_console_command(UE.get_game_world(), c)
ALL = [unreal.load_asset(p) for p in unreal.EditorAssetLibrary.list_assets('/Game/ShiftLead/Plant/Materials')]      # not allowed once the game runs
def paint(d):
    for start, vals in d.items():
        k = 0
        for m in ALL:
            if m.get_name().startswith('MI_' + start):
                k += 1
                for a, v in vals.items():
                    if isinstance(v, list): ML.set_material_instance_vector_parameter_value(m, a, unreal.LinearColor(*v))
                    else: ML.set_material_instance_scalar_parameter_value(m, a, v)
                ML.update_material_instance(m)
        say('painted', start, k)
def safe(dt):
    try: tick(dt)
    except Exception as e:
        import traceback; say('FAILED', traceback.format_exc()); unreal.unregister_slate_post_tick_callback(h); unreal.SystemLibrary.quit_editor()
def tick(dt):
    st['n'] += 1
    if not st['asked']:
        if st['n'] > 60:
            c = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 200)); c.tags = ['SLLook']; c.root_component.set_mobility(unreal.ComponentMobility.MOVABLE)      # only in memory
            LE.editor_request_begin_play()
            st['asked'] = True; st['n'] = 0
        return
    w = UE.get_game_world()
    if not w or not unreal.GameplayStatics.get_player_pawn(w, 0):
        if st['n'] > 2500: say('NO GAME'); unreal.unregister_slate_post_tick_callback(h); unreal.SystemLibrary.quit_editor()
        return
    if st['cam'] is None:
        if st['n'] < 200: return
        st['cam'] = [c for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CameraActor) if c.actor_has_tag('SLLook')][0]
        st['cam'].camera_component.set_editor_property('constrain_aspect_ratio', False); unreal.GameplayStatics.get_player_controller(w, 0).set_view_target_with_blend(st['cam']); unreal.GameplayStatics.get_player_pawn(w, 0).set_actor_hidden_in_game(True); st['n'] = W + 30
    if st['n'] > W + 20:
        if st['i'] >= 0: say('LOOK', S[st['i']][0], 'frame ms', round(1000 * st['t'] / max(1, st['f']), 2))
        st['i'] += 1; st['n'] = 0; st['t'] = 0.0; st['f'] = 0
        if st['i'] >= len(S): unreal.unregister_slate_post_tick_callback(h); LE.editor_request_end_play(); say('look done'); unreal.SystemLibrary.quit_editor(); return
        s = S[st['i']]; st['cam'].set_actor_location_and_rotation(unreal.Vector(*s[1]), unreal.Rotator(pitch=s[2][0], yaw=s[2][1], roll=0), False, True); st['cam'].camera_component.set_field_of_view(s[3])
        for c in (s[4] if len(s) > 4 else []): cmd(c)
        if len(s) > 5: paint(s[5])
    elif st['n'] == W: cmd(f'Shot filename="{R}/build/shots/{S[st["i"]][0]}.png" -nosuffix')
    elif st['n'] > W // 2: st['t'] += dt; st['f'] += 1
h = unreal.register_slate_post_tick_callback(safe)
