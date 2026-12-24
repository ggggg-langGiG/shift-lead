"""Brings the shapes, pictures and materials from build/<set> into /Game/ShiftLead/<Set>.   SL_SET=test|full"""
import unreal, json, os, struct, zlib
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; SET = os.environ.get('SL_SET', 'test')
SRC = f'{R}/build/{SET}'; DST = '/Game/ShiftLead/' + ('Plant' if SET == 'full' else 'Test'); MAT = '/Game/ShiftLead/Materials'
D = json.load(open(SRC + '/plant.json'))
AT = unreal.AssetToolsHelpers.get_asset_tools(); EA = unreal.EditorAssetLibrary; ML = unreal.MaterialEditingLibrary
say = lambda *a: print('SL', *a)
# the finer pictures and shapes (handoff/8-detail) go back to the plain ones first, and come in again at the very end
if SET == 'full' and EA.does_asset_exist(DST + '/Meshes/SM_0495_Jug_Body_lo'):
    import runpy; os.environ['SL_DETAIL'] = 'old'; os.environ['SL_PARTS'] = 'pictures,shapes,jugs'; runpy.run_path(R + '/handoff/8-detail/apply.py', run_name='__main__')

# ------------------------------------------------ pictures
def png(path, rgb):
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    raw = b''.join(b'\0' + bytes(rgb) * 4 for _ in range(4))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', 4, 4, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))
def texture(file, dest, name, normal=False, fresh=False):
    if not fresh and EA.does_asset_exist(f'{dest}/{name}'): return unreal.load_asset(f'{dest}/{name}')
    t = unreal.AssetImportTask(); t.filename = file; t.destination_path = dest; t.destination_name = name; t.automated = True; t.save = False; t.replace_existing = True
    AT.import_asset_tasks([t]); a = unreal.load_asset(f'{dest}/{name}')
    if not a: say('PICTURE FAILED', file); return None
    if normal:
        a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_NORMALMAP); a.set_editor_property('srgb', False)
        a.set_editor_property('flip_green_channel', True)
    else: a.set_editor_property('srgb', True); a.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_DEFAULT)
    EA.save_loaded_asset(a); return a
os.makedirs(f'{R}/build/base', exist_ok=True)
png(f'{R}/build/base/white.png', (255, 255, 255)); png(f'{R}/build/base/flat.png', (128, 128, 255))
WHITE = texture(f'{R}/build/base/white.png', MAT, 'T_White'); FLAT = texture(f'{R}/build/base/flat.png', MAT, 'T_Flat', True)

# ------------------------------------------------ four base materials; every plant material is a small copy of one
def master(name, blend):
    p = f'{MAT}/{name}'
    m = unreal.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset(name, MAT, unreal.Material, unreal.MaterialFactoryNew()); P = unreal.MaterialProperty
    if 'ScrollU' in [str(n) for n in ML.get_scalar_parameter_names(m)]: return m          # up to date; an older one is drawn again in place
    ML.delete_all_material_expressions(m)
    m.set_editor_property('blend_mode', blend); clear = blend == unreal.BlendMode.BLEND_TRANSLUCENT
    if clear: m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    row = [0]
    def node(c, **k):
        n = ML.create_material_expression(m, c, -1400, row[0]); row[0] += 160
        for a, v in k.items(): n.set_editor_property(a, v)
        return n
    sc = lambda n, v: node(unreal.MaterialExpressionScalarParameter, parameter_name=n, default_value=v)
    ve = lambda n, v: node(unreal.MaterialExpressionVectorParameter, parameter_name=n, default_value=unreal.LinearColor(*v))
    def link(a, ao, b, bi):
        if not ML.connect_material_expressions(a, ao, b, bi): say('LINK FAILED', name, a.get_class().get_name(), ao, bi)
    def mul(a, ao, b, bo): n = node(unreal.MaterialExpressionMultiply); link(a, ao, n, 'A'); link(b, bo, n, 'B'); return n
    one = node(unreal.MaterialExpressionConstant, r=1.0)
    def switch(src, out, amount): n = node(unreal.MaterialExpressionLinearInterpolate); link(one, '', n, 'A'); link(src, out, n, 'B'); link(amount, '', n, 'Alpha'); return n
    def out(n, o, prop):
        if not ML.connect_material_property(n, o, prop): say('OUTPUT FAILED', name, prop)
    tex = node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name='Picture', texture=WHITE)
    nor = node(unreal.MaterialExpressionTextureSampleParameter2D, parameter_name='NormalPicture', texture=FLAT, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    # where on the picture: (own place + ScrollU along U) x TileU, TileV. ScrollU 1 = once round, so a belt can wrap 0..1
    pair = lambda a, b: (lambda n: (link(a, '', n, 'A'), link(b, '', n, 'B'), n)[2])(node(unreal.MaterialExpressionAppendVector))
    slide = node(unreal.MaterialExpressionAdd); link(node(unreal.MaterialExpressionTextureCoordinate), '', slide, 'A'); link(pair(sc('ScrollU', 0), node(unreal.MaterialExpressionConstant, r=0.0)), '', slide, 'B')
    where = mul(slide, '', pair(sc('TileU', 1), sc('TileV', 1)), '')
    for s in (tex, nor): link(where, '', s, 'UVs')
    vc = node(unreal.MaterialExpressionVertexColor)
    tint = node(unreal.MaterialExpressionPerInstanceCustomData3Vector); tint.set_editor_property('const_default_value', unreal.LinearColor(1, 1, 1, 1))
    c = mul(ve('Colour', (1, 1, 1, 1)), '', tex, 'RGB')
    c = mul(c, '', switch(vc, '', sc('UsePaint', 0)), ''); c = mul(c, '', switch(tint, '', sc('UseTint', 0)), '')
    out(c, '', P.MP_BASE_COLOR); out(sc('Metal', 0), '', P.MP_METALLIC); out(sc('Rough', .6), '', P.MP_ROUGHNESS); out(nor, 'RGB', P.MP_NORMAL)
    glow = mul(mul(ve('Glow', (0, 0, 0, 1)), '', switch(tex, 'RGB', sc('GlowFromPicture', 0)), ''), '', sc('GlowPower', 1), '')
    out(glow, '', P.MP_EMISSIVE_COLOR)
    if blend != unreal.BlendMode.BLEND_OPAQUE:
        a = mul(sc('Solid', 1), '', switch(tex, 'A', sc('UsePictureAlpha', 0)), ''); a = mul(a, '', switch(vc, 'A', sc('UsePaintAlpha', 0)), '')
        out(a, '', P.MP_OPACITY if clear else P.MP_OPACITY_MASK)
    for u in ('MATUSAGE_INSTANCED_STATIC_MESHES', 'MATUSAGE_NANITE'):
        if not (clear and 'NANITE' in u): ML.set_base_material_usage(m, getattr(unreal.MaterialUsage, u))
    ML.recompile_material(m); EA.save_loaded_asset(m); return m
B = unreal.BlendMode
MASTER = dict(solid=master('M_Solid', B.BLEND_OPAQUE), cut=master('M_CutOut', B.BLEND_MASKED), clear=master('M_Clear', B.BLEND_TRANSLUCENT))

# Steel this shiny and this metallic only shows what it mirrors, and a dark hall has little to mirror: it went near black, and its
# mirror rays (traced below roughness 0.4) left grain. Half metal, a touch rougher: it takes the lamps' light, and no grain.
# The ceiling lamps' shade and lens are modelled facing up, so from below they were not drawn at all: show both sides.
for n, d in D['materials'].items():
    if n.startswith('StainlessSteel'): d['metal'] = .5; d['rough'] = .45
    if n.startswith(('WarmLamp', 'LampHousing')): d['twoSided'] = True
    if n == 'WarmLamp_002': d['emit'] = [1.0, .8, .5]           # the hall lamps: warm, not a white disc
# the washer's chain bed came without a picture, so nobody could see it move: the other chains' picture, at their size (one U = 5 m here)
b = D['materials'].get('ChainBelt_002')
if b and not b['tex']: b['tex'] = D['materials']['ChainBelt']['tex']; b['color'] = [1, 1, 1]; b['tile'] = (17, 11)

def kind(n, d):
    if d['mask'] or n.startswith('FenceMesh'): return 'cut'
    return 'clear' if d['alpha'] < 1 or d['texAlpha'] or d['vAlpha'] else 'solid'
MI = {}; DONE = set()        # pictures are always read in again: a number can stand for another picture after an export
for n, d in D['materials'].items():
    p = f'{DST}/Materials/MI_{n}'
    m = unreal.load_asset(p) if EA.does_asset_exist(p) else AT.create_asset('MI_' + n, DST + '/Materials', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    ML.set_material_instance_parent(m, MASTER[kind(n, d)])
    S = lambda k, v: ML.set_material_instance_scalar_parameter_value(m, k, float(v))
    ML.set_material_instance_vector_parameter_value(m, 'Colour', unreal.LinearColor(*d['color'], 1))
    ML.set_material_instance_vector_parameter_value(m, 'Glow', unreal.LinearColor(*d['emit'], 1))
    S('Metal', d['metal']); S('TileU', d.get('tile', (1, 1))[0]); S('TileV', d.get('tile', (1, 1))[1]); S('Rough', d['rough']); S('UsePaint', d['vcol']); S('UseTint', d['tint']); S('GlowFromPicture', d.get('emitTex', False))
    if kind(n, d) != 'solid': S('Solid', d['alpha']); S('UsePictureAlpha', d['texAlpha']); S('UsePaintAlpha', d['vAlpha'])
    if d['tex']: ML.set_material_instance_texture_parameter_value(m, 'Picture', texture(f"{SRC}/textures/{d['tex']}.png", DST + '/Textures', d['tex'], fresh=d['tex'] not in DONE)); DONE.add(d['tex'])
    if d['normal']: ML.set_material_instance_texture_parameter_value(m, 'NormalPicture', texture(f"{SRC}/textures/{d['normal']}.png", DST + '/Textures', d['normal'], True, d['normal'] not in DONE)); DONE.add(d['normal'])
    o = m.get_editor_property('base_property_overrides'); o.set_editor_property('override_two_sided', True); o.set_editor_property('two_sided', bool(d['twoSided'])); m.set_editor_property('base_property_overrides', o)
    ML.update_material_instance(m); EA.save_loaded_asset(m); MI[n] = m
say('materials', len(MI))

# ------------------------------------------------ shapes
pipe = unreal.InterchangeGenericAssetsPipeline(); X = lambda o, **k: [o.set_editor_property(a, v) for a, v in k.items()]
X(pipe, asset_type_sub_folders=False, scene_name_sub_folder=False)
X(pipe.get_editor_property('material_pipeline'), import_materials=False)
X(pipe.get_editor_property('mesh_pipeline'), import_static_meshes=True, import_skeletal_meshes=False, build_nanite=False, collision=False, generate_lightmap_u_vs=False)
X(pipe.get_editor_property('common_meshes_properties'), force_all_mesh_as_type=unreal.InterchangeForceMeshType.IFMT_STATIC_MESH, vertex_color_import_option=unreal.InterchangeVertexColorImportOption.IVCIO_REPLACE, bake_meshes=True, recompute_normals=False)
par = unreal.ImportAssetParameters(); par.set_editor_property('is_automated', True); par.set_editor_property('replace_existing', True)
par.set_editor_property('override_pipelines', [unreal.SoftObjectPath(pipe.get_path_name())])
ok = unreal.InterchangeManager.get_interchange_manager_scripted().import_asset(DST + '/Meshes', unreal.InterchangeManager.create_source_data(SRC + '/meshes.glb'), par)
say('import returned', len(ok) if hasattr(ok, '__len__') else ok)
SM = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem); found = {}
for p in EA.list_assets(DST + '/Meshes'):
    a = unreal.load_asset(p)
    if isinstance(a, unreal.StaticMesh): found[a.get_name()] = a
say('shapes', len(found), 'expected', len(D['meshes']), 'missing', [n for n in D['meshes'] if n not in found][:10], list(found)[:3])
bad = 0
for n, i in D['meshes'].items():
    a = found.get(n)
    if not a: continue
    b = a.get_bounding_box(); e = max(abs(x - y) for x, y in zip((b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z), i['min'] + i['max']))
    if e > .5:
        bad += 1
        if bad < 8: say('SIZE OFF', n, round(e, 2), 'got', b.min, b.max, 'want', i['min'], i['max'])
    clear = False
    for k, s in enumerate(a.get_editor_property('static_materials')):
        slot = str(s.get_editor_property('imported_material_slot_name'))
        if slot in MI: a.set_material(k, MI[slot]); clear |= kind(slot, D['materials'][slot]) == 'clear'
        else: say('NO MATERIAL FOR', n, slot)
    SM.set_collision_complexity(a, unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    s = SM.get_nanite_settings(a); s.set_editor_property('enabled', not clear)
    s.set_editor_property('fallback_percent_triangles', 1.0); s.set_editor_property('fallback_relative_error', 0.0)
    SM.set_nanite_settings(a, s, True); EA.save_loaded_asset(a)
say('sizes wrong', bad, 'of', len(D['meshes'])); say('DONE')
# last of all, or this import would undo them: finer pictures and shapes, then the gloss (strength: "use" in gloss.json)
if SET == 'full':
    import runpy; os.environ['SL_DETAIL'] = 'new'; os.environ['SL_PARTS'] = 'pictures,shapes,jugs'; runpy.run_path(R + '/handoff/8-detail/apply.py', run_name='__main__')
    runpy.run_path(R + '/handoff/7-gloss/gloss.py', run_name='__main__')
    runpy.run_path(R + '/handoff/10-fixes/1-barcodes/apply.py', run_name='__main__')
    runpy.run_path(R + '/handoff/11-standalone/hall-panel/apply.py', run_name='__main__')
