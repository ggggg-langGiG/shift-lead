"""The round-3 heads: brings one person into /Game/ShiftLead/People/<Who>. Models and head/hair pictures: handoff/9-people/faces3/<who>. Can be run again.
bash <root>/tools/faces.sh lead   (lead, crew, driver, helper). SL_ROOT = the folder that holds ShiftLeadGame. tools/faces.sh sets it. The skeleton, the body pictures that did not change and the Jump clip stay as they are in the project."""
import unreal, os
R = 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people'; ROOT = os.environ['SL_ROOT']; who = os.environ.get('SL_WHO', 'lead').lower(); Who = who.capitalize()
TOP = '/Game/ShiftLead/People'; DST = f'{TOP}/{Who}'; IN = f'{TOP}/In{Who}'; SK = TOP + '/SKEL_People'
F3 = f'{R}/faces3/{who}'; HI = f'{ROOT}/build/tex-faces/{who}-hi-plain.glb'      # tools/faces.sh makes it, without the pictures
here = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); assert here.lower().startswith(ROOT.lower()), here      # never into another project
say = lambda *a: print('SL', *a); EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ML = unreal.MaterialEditingLibrary; P = unreal.MaterialProperty
SM = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); X = lambda o, **k: [o.set_editor_property(a, v) for a, v in k.items()]; bad = []
CLIPS = ('Idle', 'Walk', 'Run', 'Drive', 'Push', 'Carry', 'Jump', 'Forklift')

# ------------------------------------------------ pictures and materials
def picture(part, kind, f=None):
    n = f'T_{Who}{part.capitalize()}_{kind}'; f = f or f'{F3}/{who}-{part}-{kind.lower()}.png'
    if not os.path.exists(f): bad.append(('no picture', f)); return None
    t = unreal.AssetImportTask(); X(t, filename=f, destination_path=DST, destination_name=n, automated=True, save=False, replace_existing=True); AT.import_asset_tasks([t]); a = unreal.load_asset(f'{DST}/{n}')
    C = unreal.TextureCompressionSettings
    if kind == 'Normal': X(a, compression_settings=C.TC_NORMALMAP, srgb=False, flip_green_channel=True)      # glTF normals point up, Unreal's down
    elif kind == 'Orm': X(a, compression_settings=C.TC_MASKS, srgb=False)
    else:
        X(a, compression_settings=C.TC_BC7, srgb=True)
        if part != 'body': X(a, do_scale_mips_for_alpha_coverage=True, alpha_coverage_thresholds=unreal.Vector4(0, 0, 0, .42))    # hair does not thin out with distance
    X(a, address_x=unreal.TextureAddress.TA_WRAP, address_y=unreal.TextureAddress.TA_WRAP)      # the hair pictures repeat
    EA.save_loaded_asset(a); say(n, a.blueprint_get_size_x(), 'srgb', a.get_editor_property('srgb')); return a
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
HAIR = who != 'helper'; PARTS = ('head', 'hair', 'body') if HAIR else ('head', 'body')
def body(kind):      # new only where faces3 has a picture; the helper wears the crew's normal and orm
    if os.path.exists(f'{F3}/{who}-body-{kind.lower()}.png'): return picture('body', kind)
    w = 'Crew' if who == 'helper' else Who; n = f'{TOP}/{w}/T_{w}Body_{kind}'
    if not EA.does_asset_exist(n): bad.append(('no body picture', n)); return None
    return unreal.load_asset(n)
PIC = {(p, k): body(k) if p == 'body' else picture(p, k) for p in PARTS for k in ('Color', 'Normal', 'Orm')}; MI = {}
ONE_SIDED = ('CrewHair',)      # closed curls: the back faces only gave dark flecks
ROUGH = {'LeadHair': .1}      # added to the roughness picture: takes the grey cast off the crown; 0 for everyone else
def roughadd(m):      # Orm.G + RoughAdd -> roughness
    if 'RoughAdd' in [str(x) for x in ML.get_scalar_parameter_names(m)]: return
    o = ML.get_material_property_input_node(m, P.MP_ROUGHNESS)
    a = ML.create_material_expression(m, unreal.MaterialExpressionAdd, -200, 600); r = ML.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 850); X(r, parameter_name='RoughAdd', default_value=0.)
    if not (ML.connect_material_expressions(o, 'G', a, 'A') and ML.connect_material_expressions(r, '', a, 'B') and ML.connect_material_property(a, '', P.MP_ROUGHNESS)): bad.append('RoughAdd not connected')
    ML.recompile_material(m); EA.save_loaded_asset(m); say('RoughAdd added to', m.get_name())
def dress(slot, p, color):
    n = f'MI_{slot}'; m = unreal.load_asset(f'{DST}/{n}') if EA.does_asset_exist(f'{DST}/{n}') else AT.create_asset(n, DST, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(m, master('M_PersonBody' if p == 'body' else 'M_PersonHead', p != 'body'))
    for k in ('Color', 'Normal', 'Orm'): ML.set_material_instance_texture_parameter_value(m, k, color if k == 'Color' else PIC[p, k])
    if p != 'body':
        roughadd(master('M_PersonHead', True)); ML.set_material_instance_scalar_parameter_value(m, 'RoughAdd', ROUGH.get(slot, 0.)); say(n, 'RoughAdd', ML.get_material_instance_scalar_parameter_value(m, 'RoughAdd'))
    o = m.get_editor_property('base_property_overrides'); one = slot in ONE_SIDED; X(o, override_two_sided=one, two_sided=not one); X(m, base_property_overrides=o)      # the rest follows the master
    ML.update_material_instance(m); EA.save_loaded_asset(m); q = m.get_editor_property('base_property_overrides'); say(n, 'one-sided' if q.get_editor_property('override_two_sided') and not q.get_editor_property('two_sided') else 'two-sided as the master'); return m
for p in PARTS: MI[f'{Who}{p.capitalize()}'] = dress(f'{Who}{p.capitalize()}', p, PIC[p, 'Color'])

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
EA.save_loaded_asset(mesh, False); say('mesh', SM.get_num_verts(mesh, 0), 'slots', [(str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name()) for s in mesh.get_editor_property('materials')], 'skeleton', mesh.get_editor_property('skeleton').get_name(), 'box', mesh.get_bounds().box_extent)
for a in clips:
    n = next((c for c in CLIPS if a.get_name().endswith(c)), None)
    if n: put(a, f'{DST}/A_{Who}_{n}')
    else: bad.append(('clip without a known name', a.get_name()))
EA.save_asset(SK, False)
left = [p for p in EA.list_assets(IN)]; say('left over', left)
if EA.does_directory_exist(IN): EA.delete_directory(IN)
say(who, 'PROBLEMS', len(bad), bad); say('DONE')
