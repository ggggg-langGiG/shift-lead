import unreal, json
R='C:/Users/justi/Desktop/Shift Lead Unreal'; W=json.load(open(R+'/handoff/8-detail/models.json')); D=json.load(open(R+'/build/full/plant.json')); bad=[]; size=[]; mat=[]; low=0
for n,w in W.items():
    a=unreal.load_asset('/Game/ShiftLead/Plant/Meshes/'+n)
    if 'Jug_Body' in n: print('SL jug', n, unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).get_lod_count(a), a.get_num_triangles(0), w['new'], w['old']); continue
    t=a.get_num_nanite_triangles() if hasattr(a,'get_num_nanite_triangles') else -1; f=a.get_num_triangles(0); low += f < w['new']*.97
    if abs(t-w['new'])>w['new']*.03: bad.append((n,t,f,w['new'],w['old']))
    b=a.get_bounding_box(); e=max(abs(x-y) for x,y in zip((b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z),w['box'])); size += [(n,round(e,2))] if e>.5 else []
    mat += [n for s in a.get_editor_property('static_materials') if not s.get_editor_property('material_interface') or 'World' in s.get_editor_property('material_interface').get_name()]
print('SL nanite count wrong', len(bad), bad[:12]); print('SL size off', size[:10], 'no material', mat[:10], '| simpler stand-in', low)
s=unreal.load_asset('/Game/ShiftLead/Plant/Meshes/SM_0095_LaneTag').get_editor_property('nanite_settings'); print('SL', s.export_text()[:500])
