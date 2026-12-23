"""Plays a list of steps in the real game and prints what happened. SL_STEPS = path of a json list:
["do", "console command"]  ["wait", seconds]  ["go", x, y, yaw, pitch]  ["state", label]  ["watch", label, seconds] (highest feet, fastest, nearest / farthest camera)
["shot", name]"""
import unreal, json, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; S = json.load(open(os.path.join(R, os.environ['SL_STEPS']))); st = dict(asked=False, n=0, i=0, t=0.0, wait=0.0, w=None, dts=[])
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); UE = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); say = lambda *a: print('SL', *a)
def stop(): unreal.unregister_slate_post_tick_callback(h); LE.editor_request_end_play(); say('steps done'); unreal.SystemLibrary.quit_editor()
def safe(dt):
    try: tick(dt)
    except Exception:
        import traceback; say('FAILED', traceback.format_exc()); stop()
def tick(dt):
    st['n'] += 1
    if not st['asked']:
        if st['n'] > 60: LE.editor_request_begin_play(); st['asked'] = True; st['n'] = 0
        return
    w = UE.get_game_world(); p = unreal.GameplayStatics.get_player_pawn(w, 0) if w else None
    if not p:
        if st['n'] > 2500: say('NO PLAYER'); stop()
        return
    if st['n'] < 150: return
    pc = unreal.GameplayStatics.get_player_controller(w, 0); half = p.get_component_by_class(unreal.CapsuleComponent).get_scaled_capsule_half_height()
    st['dts'].append(dt); l = p.get_actor_location(); v = p.get_velocity(); g = st['w']
    if g:
        c = pc.get_editor_property('player_camera_manager').get_camera_location(); d = ((c.x - l.x) ** 2 + (c.y - l.y) ** 2 + (c.z - l.z) ** 2) ** .5
        g['top'] = max(g['top'], l.z - half); g['fast'] = max(g['fast'], (v.x ** 2 + v.y ** 2) ** .5); g['near'] = min(g['near'], d); g['far'] = max(g['far'], d)
    if st['wait'] > 0: st['wait'] -= dt; return
    if g: say('WATCH', g['name'], '| ended', [round(l.x), round(l.y)], 'feet', round(l.z - half, 1), '| highest', round(g['top'], 1), 'fastest', round(g['fast']), '| camera from', round(g['near']), 'to', round(g['far'])); st['w'] = None
    if st['i'] >= len(S): say('frame ms average', round(1000 * sum(st['dts']) / len(st['dts']), 2), 'worst', round(1000 * max(st['dts']), 1)); stop(); return
    a = S[st['i']]; st['i'] += 1; k = a[0]; run = lambda c: unreal.SystemLibrary.execute_console_command(w, c, pc)
    if k == 'do': run(a[1])
    elif k == 'wait': st['wait'] = a[1]
    elif k == 'go': p.set_actor_location(unreal.Vector(a[1], a[2], (a[5] if len(a) > 5 else 5) + half), False, True); pc.set_control_rotation(unreal.Rotator(pitch=a[4], yaw=a[3], roll=0)); st['wait'] = .5
    elif k == 'state': run('SL.State ' + a[1].replace(' ', '_'))
    elif k == 'watch': st['w'] = dict(name=a[1], top=-1e9, fast=0, near=1e9, far=0); st['wait'] = a[2]
    elif k == 'shot': run(f'Shot showui filename="{R}/build/shots/{a[1]}.png" -nosuffix'); st['wait'] = .3
h = unreal.register_slate_post_tick_callback(safe)
