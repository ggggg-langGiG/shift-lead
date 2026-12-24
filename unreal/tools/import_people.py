"""Brings one person into /Game/ShiftLead/People/<Who>: the close-up mesh, clips, pictures, materials. Can be run again.
bash tools/people.sh lead      (lead, crew, driver: all share SKEL_People; it first takes away the mesh and clips of last time)
Files: handoff/9-people/src/<who>-hi.glb and handoff/9-people/tex (tools/people_textures.py makes the pictures from <who>-source.blend). The mid and lo files are not used."""
import unreal, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people'; who = os.environ.get('SL_WHO', 'lead').lower(); Who = who.capitalize()
TOP = '/Game/ShiftLead/People'; DST = f'{TOP}/{Who}'; IN = f'{TOP}/In{Who}'; SK = TOP + '/SKEL_People'
HI = f'{R}/tex/{who}-hi-plain.glb'      # tools/people.sh makes it from src/, without the pictures
say = lambda *a: print('SL', *a); EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ML = unreal.MaterialEditingLibrary; P = unreal.MaterialProperty
SM = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); X = lambda o, **k: [o.set_editor_property(a, v) for a, v in k.items()]; bad = []
CLIPS = ('Idle', 'Walk', 'Run', 'Drive', 'Push', 'Carry', 'Jump', 'Forklift')

# ------------------------------------------------ pictures and materials
def picture(part, kind, f=None):
    n = f'T_{Who}{part.capitalize()}_{kind}'; f = f or f'{R}/tex/{who}-{part}-{kind.lower()}.png'
    if not os.path.exists(f): f = f[:-3] + 'jpg'          # not in the .blend: tools/people_missing.py took it from the GLB
    if not os.path.exists(f): bad.append(('no picture', f)); return None
    t = unreal.AssetImportTask(); X(t, filename=f, destination_path=DST, destination_name=n, automated=True, save=False, replace_existing=True); AT.import_asset_tasks([t]); a = unreal.load_asset(f'{DST}/{n}')
    C = unreal.TextureCompressionSettings
    if kind == 'Normal': X(a, compression_settings=C.TC_NORMALMAP, srgb=False, flip_green_channel=True)      # glTF normals point up, Unreal's down
    elif kind == 'Orm': X(a, compression_settings=C.TC_MASKS, srgb=False)
    else:
        X(a, compression_settings=C.TC_BC7, srgb=True)
        if part == 'head': X(a, do_scale_mips_for_alpha_coverage=True, alpha_coverage_thresholds=unreal.Vector4(0, 0, 0, .42))    # hair does not thin out with distance
    EA.save_loaded_asset(a); return a
def master(name, cut):
    p = f'{TOP}/{name}'
    if EA.does_asset_exist(p): return unreal.load_asset(p)
    m = AT.create_asset(name, TOP, unreal.Material, unreal.MaterialFactoryNew()); X(m, two_sided=True)
    if cut: X(m, blend_mode=unreal.BlendMode.BLEND_MASKED, opacity_mask_clip_value=.42)
    T = unreal.MaterialSamplerType; E = '/Engine/EngineMaterials/'
    def tex(par, st, d, y):
        e = ML.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -500, y); X(e, parameter_name=par, sampler_type=st, texture=unreal.load_asset(d)); return e
    c = tex('Color', T.SAMPLERTYPE_COLOR, E + 'DefaultDiffuse', 0); n = tex('Normal', T.SAMPLERTYPE_NORMAL, E + 'DefaultNormal', 300); o = tex('Orm', T.SAMPLERTYPE_MASKS, f'{DST}/T_{Who}Body_Orm', 600)
    for a, b, q in ((c, 'RGB', P.MP_BASE_COLOR), (n, 'RGB', P.MP_NORMAL), (o, 'G', P.MP_ROUGHNESS), (o, 'B', P.MP_METALLIC)) + (((c, 'A', P.MP_OPACITY_MASK),) if cut else ()):
        if not ML.connect_material_property(a, b, q): bad.append(('not connected', name, b))
    ML.set_base_material_usage(m, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH); ML.recompile_material(m); EA.save_loaded_asset(m); return m
PIC = {(p, k): picture(p, k) for p in ('head', 'body') for k in ('Color', 'Normal', 'Orm')}; MI = {}
def dress(slot, p, color):
    n = f'MI_{slot}'; m = unreal.load_asset(f'{DST}/{n}') if EA.does_asset_exist(f'{DST}/{n}') else AT.create_asset(n, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(m, master('M_PersonHead' if p == 'head' else 'M_PersonBody', p == 'head'))
    for k in ('Color', 'Normal', 'Orm'): ML.set_material_instance_texture_parameter_value(m, k, color if k == 'Color' else PIC[p, k])
    ML.update_material_instance(m); EA.save_loaded_asset(m); return m
for p in ('head', 'body'): MI[f'{Who}{p.capitalize()}'] = dress(f'{Who}{p.capitalize()}', p, PIC[p, 'Color'])
if who == 'crew': dress('CrewBodyGreen', 'body', picture('body', 'ColorGreen', f'{R}/tex/crew-body-color-green.png'))     # the second crew member's vest: same mesh, one other picture

# ------------------------------------------------ mesh and clips: into an empty folder, then to their own names
if EA.does_directory_exist(IN): EA.delete_directory(IN)
pipe = unreal.InterchangeGenericAssetsPipeline(); X(pipe, asset_type_sub_folders=False, scene_name_sub_folder=False); com = pipe.get_editor_property('common_skeletal_meshes_and_animations_properties')
X(pipe.get_editor_property('material_pipeline'), import_materials=False); X(pipe.get_editor_property('material_pipeline').get_editor_property('texture_pipeline'), import_textures=False)
X(pipe.get_editor_property('common_meshes_properties'), recompute_normals=False, recompute_tangents=True)
X(pipe.get_editor_property('mesh_pipeline'), import_static_meshes=False, import_skeletal_meshes=True, create_physics_asset=False, build_nanite=False); X(pipe.get_editor_property('animation_pipeline'), import_animations=True)
if EA.does_asset_exist(SK): X(com, skeleton=unreal.load_asset(SK))
par = unreal.ImportAssetParameters(); X(par, is_automated=True, replace_existing=True, override_pipelines=[unreal.SoftObjectPath(pipe.get_path_name())])
bring = lambda f: say('import', f, unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(IN, unreal.InterchangeManager.create_source_data(f), par))
bring(HI)
got = [unreal.load_asset(p) for p in EA.list_assets(IN)]; say('got', [(a.get_name(), a.get_class().get_name()) for a in got])
def put(a, to):
    if not EA.rename_loaded_asset(a, to): bad.append(('could not name', to))
    EA.save_loaded_asset(a, False)
mesh = next(a for a in got if isinstance(a, unreal.SkeletalMesh)); clips = [a for a in got if isinstance(a, unreal.AnimSequence)]
for a in got:
    if isinstance(a, unreal.Skeleton) and not EA.does_asset_exist(SK): put(a, SK)
put(mesh, f'{DST}/SK_{Who}')
slots = []
for s in mesh.get_editor_property('materials'):
    n = str(s.get_editor_property('imported_material_slot_name')).split('.')[0]
    if n in MI: s.set_editor_property('material_interface', MI[n])
    else: bad.append(('no material for', n))
    slots.append(s)
X(mesh, materials=slots)
if any(s.get_editor_property('material_interface') not in MI.values() for s in mesh.get_editor_property('materials')): bad.append('materials did not take')
EA.save_loaded_asset(mesh, False)
for a in clips:
    n = next((c for c in CLIPS if a.get_name().endswith(c)), None)
    if n: put(a, f'{DST}/A_{Who}_{n}')
    else: bad.append(('clip without a known name', a.get_name()))
J = f'{R}/next/A_{Who}_Jump.glb'      # a clip that came on its own: only the clip is kept, its simple body goes
if os.path.exists(J):
    X(com, skeleton=unreal.load_asset(SK)); bring(J); new = [unreal.load_asset(p) for p in EA.list_assets(IN)]; say('jump file', [(a.get_name(), a.get_class().get_name()) for a in new])
    a = [a for a in new if isinstance(a, unreal.AnimSequence)]
    if len(a) == 1 and not any(isinstance(b, unreal.Skeleton) for b in new): put(a[0], f'{DST}/A_{Who}_Jump')
    else: bad.append(('jump file is not one clip on our skeleton', len(a)))
EA.save_asset(SK, False)
left = [p for p in EA.list_assets(IN)]; say('left over', left)
if EA.does_directory_exist(IN): EA.delete_directory(IN)
say(who, 'PROBLEMS', len(bad), bad); say('DONE')
