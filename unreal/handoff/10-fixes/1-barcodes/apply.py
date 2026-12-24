"""Puts the new lane tag (barcode as a picture) in the place of SM_0095_LaneTag. The map is not touched: it uses the shape by name.
   bash tools/ue.sh ../handoff/10-fixes/1-barcodes/apply.py tags          Unreal closed; run from the project's root folder
Can be run again at any time, and must be after tools/import_assets.py or handoff/8-detail/apply.py (they bring the old shape back)."""
import unreal, json, os, shutil
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; H = R + '/handoff/10-fixes/1-barcodes'; J = json.load(open(H + '/tag.json')); N = J['mesh']
MESHES = '/Game/ShiftLead/Plant/Meshes'; NEW = '/Game/ShiftLead/Tags'        # own folder: build_level.py deletes what it does not know from Plant/Textures and Plant/Materials
EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); ML = unreal.MaterialEditingLibrary; SM = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bad = []
say = lambda *a: print('SL', *a)
rel = f'ShiftLeadGame/Content/ShiftLead/Plant/Meshes/{N}.uasset'; safe = f'{R}/build/backup-before-fixes-1/{rel}'
if not os.path.exists(safe): os.makedirs(os.path.dirname(safe), exist_ok=True); shutil.copy2(f'{R}/{rel}', safe); say('kept the old shape in', safe)

# ---- the picture: sRGB, BC7, with its smaller sizes (mips)
t = unreal.AssetImportTask(); t.filename = H + '/T_LaneTag.png'; t.destination_path = NEW; t.destination_name = 'T_LaneTag'; t.automated = True; t.save = False; t.replace_existing = True
AT.import_asset_tasks([t]); tex = unreal.load_asset(NEW + '/T_LaneTag')
for k, v in dict(srgb=True, compression_settings=unreal.TextureCompressionSettings.TC_BC7, mip_gen_settings=unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE, filter=unreal.TextureFilter.TF_DEFAULT).items(): tex.set_editor_property(k, v)
EA.save_loaded_asset(tex); size = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
if size != J['picture']: bad.append(('picture size', size))

# ---- its own small copy of the plant's plain material; no other sign uses it
p = NEW + '/MI_LaneTag'; m = unreal.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset('MI_LaneTag', NEW, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
ML.set_material_instance_parent(m, unreal.load_asset('/Game/ShiftLead/Materials/M_Solid')); ML.set_material_instance_texture_parameter_value(m, 'Picture', tex)
ML.set_material_instance_vector_parameter_value(m, 'Colour', unreal.LinearColor(1, 1, 1, 1)); ML.set_material_instance_vector_parameter_value(m, 'Glow', unreal.LinearColor(0, 0, 0, 1))
for k, v in dict(Metal=0, Rough=.6, TileU=1, TileV=1, UsePaint=0, UseTint=0, GlowFromPicture=0).items():
    ML.set_material_instance_scalar_parameter_value(m, k, float(v))
    if abs(ML.get_material_instance_scalar_parameter_value(m, k) - v) > 1e-4: bad.append(('did not take', k))
ML.update_material_instance(m); EA.save_loaded_asset(m)

# ---- the shape: same import settings as tools/import_assets.py
pipe = unreal.InterchangeGenericAssetsPipeline(); X = lambda o, **k: [o.set_editor_property(a, v) for a, v in k.items()]
X(pipe, asset_type_sub_folders=False, scene_name_sub_folder=False); X(pipe.get_editor_property('material_pipeline'), import_materials=False)
X(pipe.get_editor_property('mesh_pipeline'), import_static_meshes=True, import_skeletal_meshes=False, build_nanite=False, collision=False, generate_lightmap_u_vs=False)
X(pipe.get_editor_property('common_meshes_properties'), force_all_mesh_as_type=unreal.InterchangeForceMeshType.IFMT_STATIC_MESH, vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, bake_meshes=True, recompute_normals=False)
par = unreal.ImportAssetParameters(); par.set_editor_property('is_automated', True); par.set_editor_property('replace_existing', True); par.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(MESHES, unreal.InterchangeManager.create_source_data(f'{H}/{N}.glb'), par)
a = unreal.load_asset(f'{MESHES}/{N}'); b = a.get_bounding_box(); off = max(abs(x - y) for x, y in zip((b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z), J['box_cm']))
if off > .1: bad.append(('size or place off, cm', round(off, 3), b.min, b.max))
slots = a.get_editor_property('static_materials')
if len(slots) != 1: bad.append(('slots', len(slots)))
for k in range(len(slots)): a.set_material(k, m)
SM.set_collision_complexity(a, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); s = SM.get_nanite_settings(a)
# position_precision 7 = corners kept to 0.08 mm. Left to itself the engine picked 0.6 mm here, which pressed the old ink into the plate
for k, v in dict(enabled=True, position_precision=7, fallback_percent_triangles=1.0, fallback_relative_error=0.0).items(): s.set_editor_property(k, v)
SM.set_nanite_settings(a, s, True); EA.save_loaded_asset(a); tri = a.get_num_nanite_triangles()
if abs(tri - J['tris']) > 5: bad.append(('triangles', tri, 'not', J['tris']))
if SM.get_num_uv_channels(a, 0) < 1: bad.append('no picture coordinates')
say('lane tag: picture', size, 'triangles', tri, 'was', J['old_tris'], 'size off by', round(off, 3), 'cm | material', a.get_material(0).get_name(), '| PROBLEMS', len(bad), bad); say('DONE')
