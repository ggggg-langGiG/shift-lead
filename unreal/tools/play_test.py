"""Starts the real game in the editor and walks the lead about. Each walk: name, start x y, aim x y, seconds, what should happen."""
import unreal, json, os
W = json.loads(os.environ['SL_WALKS']); S = dict(k=-1, t=0.0, wait=0, base=None, top=-9e9, dts=[], asked=False, fall=0)
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); UE = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
say = lambda *a: print('SL', *a)
def end(): unreal.unregister_slate_post_tick_callback(h); LE.editor_request_end_play(); say('test done'); unreal.SystemLibrary.quit_editor()
def tick(dt):
    S['wait'] += 1
    if not S['asked']:
        if S['wait'] > 60: LE.editor_request_begin_play(); S['asked'] = True; S['wait'] = 0
        return
    w = UE.get_game_world()
    p = unreal.GameplayStatics.get_player_pawn(w, 0) if w else None
    if not p:
        if S['wait'] > 2500: say('NO PLAYER'); end()
        return
    if S['base'] is None:
        if S['wait'] < 200: return
        S['base'] = p.get_actor_location(); S['half'] = p.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
        say('PLAYER', p.get_class().get_name(), 'stands at', S['base'], 'feet', round(S['base'].z - S['half'], 1), 'falling', p.get_movement_component().is_falling())
    if S['k'] < 0 or S['t'] > W[S['k']][5]:
        if S['k'] >= 0:
            l = p.get_actor_location(); n = W[S['k']]
            say('WALK', n[0], '| from', n[1:3], 'aim', n[3:5], '| ended', [round(l.x), round(l.y)], 'feet', round(l.z - S['half'], 1), 'highest', round(S['top'], 1), 'fastest', round(S['v']), '| want', n[6])
        S['k'] += 1; S['t'] = 0; S['top'] = -9e9; S['v'] = 0
        if S['k'] >= len(W): say('frame ms average', round(1000 * sum(S['dts']) / len(S['dts']), 1), 'worst', round(1000 * max(S['dts']), 1)); end(); return
        n = W[S['k']]; z = n[7] if len(n) > 7 else 5
        p.set_actor_location(unreal.Vector(n[1], n[2], z + S['half']), False, True); p.get_controller().set_control_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(n[1], n[2], 0), unreal.Vector(n[3], n[4], -60))); return
    n = W[S['k']]; l = p.get_actor_location(); S['t'] += dt; S['dts'].append(dt)
    d = unreal.Vector(n[3] - l.x, n[4] - l.y, 0); r = (d.x ** 2 + d.y ** 2) ** .5
    if S['t'] > .3 and r > 25: p.add_movement_input(unreal.Vector(d.x / r, d.y / r, 0), 1.0, True)
    if S['t'] > n[5] * .55 and S.get('shot') != S['k'] and os.environ.get('SL_PIC'): S['shot'] = S['k']; unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1600x900 filename=' + '"C:/Users/justi/Desktop/Shift Lead Unreal/build/shots/play_' + n[0].replace(' ', '_') + '.png"')
    S['top'] = max(S['top'], l.z - S['half']); v = p.get_velocity(); S['v'] = max(S['v'], (v.x ** 2 + v.y ** 2) ** .5)
h = unreal.register_slate_post_tick_callback(tick)
