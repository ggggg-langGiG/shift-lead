"""Sharper pictures and finer shapes for the plant, or the old ones back. For lane 5, with Unreal closed:
   SL_DETAIL=new bash tools/ue.sh ../handoff/8-detail/apply.py detail          SL_DETAIL=old  puts everything back
   SL_PARTS=pictures,shapes,jugs   one or more of these (default all three)
Same names, so the map, the materials (also handoff/7-gloss) and the lanes' code need nothing. tools/import_assets.py brings the old ones in again: run this after it."""
import unreal, json, os, shutil
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; H = R + '/handoff/8-detail'; DST = '/Game/ShiftLead/Plant'; DISK = R + '/ShiftLeadGame/Content/ShiftLead/Plant'
MODE = os.environ.get('SL_DETAIL', 'new'); PARTS = os.environ.get('SL_PARTS', 'pictures,shapes,jugs').split(','); assert MODE in ('new', 'old') and not set(PARTS) - {'pictures', 'shapes', 'jugs'}
D = json.load(open(R + '/build/full/plant.json')); W = json.load(open(H + '/models.json')); say = lambda *a: print('SL', *a)
EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); SM = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); bad = []
names = [f[:-4] for f in sorted(os.listdir(H + '/textures'))]; jug = lambda n: 'Jug_Body' in n
# the files as they are before the first run, once: the plainest way back (copy over, Unreal closed)
SAFE = R + '/build/backup-before-detail'
if MODE == 'new' and not os.path.exists(SAFE):
    for sub, L in (('Textures', names), ('Meshes', list(W))):
        os.makedirs(f'{SAFE}/{sub}')
        for n in L: shutil.copy2(f'{DISK}/{sub}/{n}.uasset', f'{SAFE}/{sub}/')
    say('kept the old files in', SAFE)

# ------------------------------------------------ pictures
if 'pictures' in PARTS:
    for n in names:
        t = unreal.AssetImportTask(); t.filename = f"{H if MODE == 'new' else R + '/build/full'}/textures/{n}.png"; t.destination_path = DST + '/Textures'; t.destination_name = n; t.automated = True; t.save = False; t.replace_existing = True
        AT.import_asset_tasks([t]); a = unreal.load_asset(f'{DST}/Textures/{n}')
        if not a: bad.append(n); continue
        # BC7: the default (BC1) has only 32 steps of red and blue, too few for grey concrete and steel: blocks and faint tints
        a.set_editor_property('srgb', True); a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_BC7 if MODE == 'new' else unreal.TextureCompressionSettings.TC_DEFAULT)
        EA.save_loaded_asset(a)
        if n.endswith(('_floor', '_wall', 'brush', 'paint')): say(n, a.blueprint_get_size_x(), 'x', a.blueprint_get_size_y())
    say('pictures', len(names), 'failed', bad)

# ------------------------------------------------ shapes: same import settings as tools/import_assets.py
def bring(file):
    pipe = unreal.InterchangeGenericAssetsPipeline(); X = lambda o, **k: [o.set_editor_property(a, v) for a, v in k.items()]
    X(pipe, asset_type_sub_folders=False, scene_name_sub_folder=False); X(pipe.get_editor_property('material_pipeline'), import_materials=False)
    X(pipe.get_editor_property('mesh_pipeline'), import_static_meshes=True, import_skeletal_meshes=False, build_nanite=False, collision=False, generate_lightmap_u_vs=False)
    X(pipe.get_editor_property('common_meshes_properties'), force_all_mesh_as_type=unreal.InterchangeForceMeshType.IFMT_STATIC_MESH, vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, bake_meshes=True, recompute_normals=False)
    par = unreal.ImportAssetParameters(); par.set_editor_property('is_automated', True); par.set_editor_property('replace_existing', True); par.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
    unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(DST + '/Meshes', unreal.InterchangeManager.create_source_data(f'{H}/{file}.glb'), par)
def finish(n):
    a = unreal.load_asset(f'{DST}/Meshes/{n}')
    if not a: bad.append(n); return
    want = W[n]['box'] if MODE == 'new' else D['meshes'][n]['min'] + D['meshes'][n]['max']; b = a.get_bounding_box(); e = max(abs(x - y) for x, y in zip((b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z), want))
    if e > .5: bad.append((n, 'size off', round(e, 2)))
    clear = False
    for k, s in enumerate(a.get_editor_property('static_materials')):
        slot = str(s.get_editor_property('imported_material_slot_name')); m = unreal.load_asset(f'{DST}/Materials/MI_{slot}') if slot in D['materials'] else None
        if m: a.set_material(k, m); clear |= D['materials'][slot]['alpha'] < 1
        else: bad.append((n, 'no material', slot))
    SM.set_collision_complexity(a, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE); s = SM.get_nanite_settings(a); s.set_editor_property('enabled', not clear)
    s.set_editor_property('fallback_percent_triangles', 1.0); s.set_editor_property('fallback_relative_error', 0.0); SM.set_nanite_settings(a, s, True)
    t = a.get_num_triangles(0) if clear else a.get_num_nanite_triangles(); w = W[n]['new' if MODE == 'new' else 'old']
    if abs(t - w) > w * .03: bad.append((n, 'triangles', t, 'not', w))
    return a
do = [n for n in W if ('jugs' if jug(n) else 'shapes') in PARTS]
for n in [n for n in do if jug(n)]:          # back to one level first, so an import never meets the extra ones
    a = unreal.load_asset(f'{DST}/Meshes/{n}')
    if a and SM.get_lod_count(a) > 1: SM.remove_lods(a)
if do and MODE == 'old': bring('old')        # one file: it holds all of them, so finish them all
if do and MODE == 'old' and len(do) < len(W): say('note: "old" always puts all shapes back, jugs too'); do = list(W)
if MODE == 'new' and 'shapes' in PARTS: bring('fine')
if MODE == 'new' and 'jugs' in PARTS: bring('jugs')
for n in do:
    a = finish(n)
    if a and MODE == 'new' and jug(n):       # round bottle within about 4 m, the old ones beyond
        for k, far in enumerate(('Far1_BottleShape', 'Far2_BottleShape') if n.endswith('_lo') else ('Far1_BottleShape',)):
            f = unreal.load_asset(f'{DST}/Meshes/{far}'); f.set_material(0, a.get_material(0))
            if SM.set_lod_from_static_mesh(a, k + 1, f, 0, True) != k + 1: bad.append((n, 'level', k + 1))
        SM.set_lod_screen_sizes(a, [1.0, .17, .056][:SM.get_lod_count(a)]); say(n, 'levels', [a.get_num_triangles(k) for k in range(SM.get_lod_count(a))], 'slots', len(a.get_editor_property('static_materials')))
    if a: EA.save_loaded_asset(a)
for n in ('Far1_BottleShape', 'Far2_BottleShape'):
    if EA.does_asset_exist(f'{DST}/Meshes/{n}'): EA.delete_asset(f'{DST}/Meshes/{n}')
say(MODE, 'shapes', len(do), '| PROBLEMS', len(bad), bad[:20]); say('DONE')
