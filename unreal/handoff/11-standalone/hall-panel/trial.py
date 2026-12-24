"""Hall inspection panel at several GlowPower values, in the running game, nothing saved. Start with trial.sh"""
import unreal, json, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; P = json.load(open(R + '/handoff/11-standalone/hall-panel/trial.json')); W = 260
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); UE = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem); ML = unreal.MaterialEditingLibrary; EA = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
say = lambda *a: print('SL', *a); PATH = '/Game/ShiftLead/Plant/Materials/MI_BacklitPanel'; MI = unreal.load_asset(PATH)
AR = unreal.AssetRegistryHelpers.get_asset_registry(); AR.wait_for_completion(); opt = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True, include_searchable_names=False, include_soft_management_references=False, include_hard_management_references=False)
def users(p): return [str(x) for x in (AR.get_referencers(p, opt) or [])]
say('GlowPower saved', ML.get_material_instance_scalar_parameter_value(MI, 'GlowPower'), 'Glow', ML.get_material_instance_vector_parameter_value(MI, 'Glow'), 'Colour', ML.get_material_instance_vector_parameter_value(MI, 'Colour'))
for p in users(PATH): say('USES MATERIAL:', p, '| used by', users(p))
for a in EA.get_all_level_actors():
    for c in a.get_components_by_class(unreal.MeshComponent):
        if any(m and m.get_path_name().startswith(PATH + '.') for m in c.get_materials()):
            n = c.get_instance_count() if isinstance(c, unreal.InstancedStaticMeshComponent) else 1; me = c.get_editor_property('static_mesh'); say('IN MAP:', a.get_actor_label(), me.get_name(), 'copies', n, [str(m.get_name()) for m in c.get_materials()], 'at', [c.get_instance_transform(i, True).translation for i in range(n)] if n > 1 or isinstance(c, unreal.InstancedStaticMeshComponent) else a.get_actor_location())
st = dict(n=0, i=-1, on=False)
def cmd(c): unreal.SystemLibrary.execute_console_command(UE.get_game_world(), c)
def end(): unreal.unregister_slate_post_tick_callback(h); unreal.SystemLibrary.quit_editor()
def tick(dt):
    st['n'] += 1
    if not st['on']:
        if st['n'] > 60: LE.editor_request_begin_play(); st['on'] = True; st['n'] = 0
        return
    w = UE.get_game_world()
    if not w or not unreal.GameplayStatics.get_player_pawn(w, 0):
        if st['n'] > 2500: say('NO GAME'); end()
        return
    if st['i'] < 0 and st['n'] < 200: return
    if st['i'] >= 0:
        s = P[st['i']]; k = s.get('wait', W)
        if st['n'] == k and s.get('shot'): cmd(f'Shot filename="{R}/build/shots/standalone/{s["shot"]}.png" -nosuffix')
        if st['n'] < k + 25: return
        say('did', st['i'], s.get('shot'))
    st['i'] += 1; st['n'] = 0
    if st['i'] >= len(P): LE.editor_request_end_play(); say('trial done'); end(); return
    s = P[st['i']]
    if 'glow' in s: ML.set_material_instance_scalar_parameter_value(MI, 'GlowPower', s['glow']); ML.update_material_instance(MI); say('GlowPower now', ML.get_material_instance_scalar_parameter_value(MI, 'GlowPower'))
    for c in s.get('do', []): cmd(c)
def safe(dt):
    try: tick(dt)
    except Exception:
        import traceback; say('FAILED', traceback.format_exc()); end()
h = unreal.register_slate_post_tick_callback(safe)
