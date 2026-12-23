"""Lists the Unreal 5.9 Python names the importer needs (engine versions differ)."""
import unreal
def show(cls, words=()):
    c = getattr(unreal, cls, None)
    if not c: print('PROBE', cls, 'MISSING'); return
    print('PROBE', cls, [n for n in dir(c) if not n.startswith('_') and (not words or any(w in n for w in words))])
show('InterchangeGenericAssetsPipeline'); show('InterchangeGenericCommonMeshesProperties')
show('InterchangeGenericMeshPipeline'); show('InterchangeGenericMaterialPipeline')
show('InterchangeManager', ('import', 'create', 'get_')); show('ImportAssetParameters')
show('MaterialEditingLibrary'); show('SubobjectDataSubsystem', ('add', 'gather', 'find', 'rename'))
show('SubobjectDataBlueprintFunctionLibrary', ('get_object', 'get_data', 'get_var'))
show('InstancedStaticMeshComponent', ('add_', 'custom', 'num_')); show('StaticMeshEditorSubsystem', ('collision', 'nanite'))
show('CollisionTraceFlag'); show('MaterialExpressionPerInstanceCustomData3Vector'); show('MaterialExpressionVertexColor')
show('AutomationLibrary', ('screenshot', 'take')); show('LevelEditorSubsystem', ('level', 'play'))
print('PROBE', 'EXISTS', {n: unreal.EditorAssetLibrary.does_asset_exist(n) for n in (
    '/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter', '/Game/ThirdPerson/Blueprints/BP_ThirdPersonGameMode', '/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple')})
bp = unreal.load_asset('/Game/ThirdPerson/Blueprints/BP_ThirdPersonCharacter')
if bp:
    s = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem); L = unreal.SubobjectDataBlueprintFunctionLibrary
    for h in s.k2_gather_subobject_data_for_blueprint(bp):
        o = L.get_object(L.get_data(h)); print('PROBE PART', o.get_name(), o.get_class().get_name())
