"""The lead: a copy of the starter character with the game's own walking numbers (HOW-THE-GAME-WORKS section 15)."""
import unreal
EA = unreal.EditorAssetLibrary; say = lambda *a: print('SL', *a); B = '/Game/ThirdPerson/Blueprints/'; G = '/Game/ShiftLead/'
def copy(a, b): return unreal.load_asset(G + b) if EA.does_asset_exist(G + b) else EA.duplicate_asset(B + a, G + b)
lead, mode = copy('BP_ThirdPersonCharacter', 'BP_Lead'), copy('BP_ThirdPersonGameMode', 'BP_PlantMode')
SO = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); L = unreal.SubobjectDataBlueprintFunctionLibrary
part = {}
for h in SO.k2_gather_subobject_data_for_blueprint(lead):
    o = L.get_object(L.get_data(h)); part[type(o).__name__] = o
def put(c, **k):
    for a, v in k.items(): part[c].set_editor_property(a, v)
TALL = 225; H = TALL / 2
put('CapsuleComponent', capsule_half_height=H, capsule_radius=45)
put('SkeletalMeshComponent', relative_location=unreal.Vector(0, 0, -H), relative_scale3d=unreal.Vector(1, 1, 1) * (TALL / 183))
put('CharacterMovementComponent', max_walk_speed=650, jump_z_velocity=700, gravity_scale=2000 / 980, max_step_height=50, max_acceleration=6000, braking_deceleration_walking=6000, air_control=.6)
put('SpringArmComponent', target_arm_length=420, target_offset=unreal.Vector(0, 0, 210 - H), socket_offset=unreal.Vector(0, 115, 0), relative_location=unreal.Vector(0, 0, 0))
put('CameraComponent', field_of_view=85.6)
unreal.BlueprintEditorLibrary.compile_blueprint(lead)
unreal.get_default_object(mode.generated_class()).set_editor_property('default_pawn_class', lead.generated_class()); unreal.BlueprintEditorLibrary.compile_blueprint(mode)
EA.save_loaded_asset(lead); EA.save_loaded_asset(mode)
LE = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); A = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); say('load', LE.load_level(G + 'Lvl_Plant'))
for a in A.get_all_level_actors():
    if isinstance(a, unreal.PlayerStart): A.destroy_actor(a)
s = A.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(300, -200, H + 5), unreal.Rotator(roll=0, pitch=0, yaw=-90)); s.set_actor_label('Lead starts here')
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings(); game = unreal.load_class(None, '/Script/ShiftLeadGame.SLGameMode') or mode.generated_class()      # the C++ lead once lane 3 is in
w.set_editor_property('default_game_mode', game); say('game mode', game.get_name())
say('saved', LE.save_current_level())
