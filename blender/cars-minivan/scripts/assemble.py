"""Textures + light meshes -> the game GLB."""
exec(open('game.py').read()); import json
R = np.load('bake.npz'); enc = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6)**(1 / 2.4) - .055)
COL = dict(Cladding=((.030, .029, .028), .6, 0), GlossBlack=((.008, .008, .009), .15, 0), SatinSilver=((.42, .43, .44), .34, .9), SatinDark=((.05, .052, .055), .4, .5), Chrome=((.78, .79, .80), .12, 1), Black=((.008, .008, .008), .85, 0), CabinDark=((.022, .022, .024), .85, 0), Seat=((.27, .24, .20), .8, 0),
 ChildSeat=((.09, .15, .32), .7, 0), ChildPad=((.38, .38, .38), .85, 0), MirrorGlass=((.70, .73, .77), .04, 1), RimFace=((.55, .56, .58), .28, .9), RimDark=((.10, .10, .11), .4, .7), Disc=((.30, .30, .31), .35, .9), Paint=((.52, .415, .29), .30, .42), Amber=((.60, .20, .02), .3, 0), LampRedInner=((.16, .006, .01), .3, 0), GlassDark=((.018, .021, .022), .06, .2), Steel=((.32, .32, .33), .35, .9), Cat=((.82, .82, .80), .5, 0), Shade=((.05, .15, .18), .85, 0))
ao = np.clip(R['ao'][..., 0], 0, 1); a = (R['col'][..., 3] > .5) & (R['ao'][..., 3] > .5); col = np.clip(R['col'][..., :3], 0, 1); orm = np.ones((NTEX, NTEX, 3)) * [1, .6, 0]; orm[a, 1:] = R['orm'][a][:, 1:3]
pt = (orm[..., 2] > .5) & (orm[..., 2] < .8); orm[pt, 2] *= .55                                    # paint a little less metallic: the game's sky is small
col = np.where(a[..., None], col * (.45 + .55 * ao[..., None]), [.52 * .8, .415 * .8, .29 * .8]); orm[a, 0] = ao[a]; nrm = np.where(a[..., None], R['nrm'][..., :3], [.5, .5, 1.]); bad = np.linalg.norm(nrm * 2 - 1, axis=2) < .5; nrm[bad] = [.5, .5, 1.]
have = a.copy()
for n_ in ('side', 'front', 'rear', 'door'):              # below the paint everything is the black plastic
    x, y, s, g_ = ISL[n_]; w_ = dict(side=982, front=308, rear=252, door=330)[n_]; y1 = int(y + ((.29 if n_ != 'door' else .24) - (.15 if n_ != 'door' else .2)) * s); q_ = np.zeros_like(have); q_[max(y - 3, 0):y1, x:x + w_] = 1; q_ &= ~a; col[q_] = (.028, .026, .024); orm[q_] = (1, .7, 0); have |= q_
for _ in range(14):                                       # spread the edges outwards into the empty texels
    acc = [np.zeros_like(x) for x in (col, orm, nrm)]; cnt = np.zeros((NTEX, NTEX, 1))
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        h_ = np.roll(have, d, (0, 1))[..., None]; cnt += h_
        for q_, x in zip(acc, (col, orm, nrm)): q_ += np.roll(x, d, (0, 1)) * h_
    new = ~have & (cnt[..., 0] > 0)
    for q_, x in zip(acc, (col, orm, nrm)): x[new] = q_[new] / cnt[new]
    have |= new
nrm = nrm * 2 - 1; nrm = unit(nrm) * .5 + .5
for m, (c, r, k) in COL.items(): x, y = swc(m); s = np.s_[y - 8:y + 8, x - 8:x + 8]; col[s] = c; orm[s] = (1, r, k); nrm[s] = (.5, .5, 1)
def im(name, A, srgb):
    i = bpy.data.images.new(name, NTEX, NTEX, alpha=False); i.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; i.pixels.foreach_set(np.dstack([enc(A) if srgb else A, np.ones((NTEX, NTEX))]).astype('f').ravel()); i.update(); i.filepath_raw = os.path.abspath(f'tex_{name}.png'); i.file_format = 'PNG'; i.save(); i.pack(); return i
I = im('minivan_color', col, True), im('minivan_normal', nrm, False), im('minivan_orm', orm, False)
m = bpy.data.materials.new('MinivanBody'); m.use_nodes = True; m.use_backface_culling = True; t = m.node_tree; p = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); L = t.links.new; X_ = [t.nodes.new('ShaderNodeTexImage') for _ in I]
for n, i in zip(X_, I): n.image = i
L(X_[0].outputs[0], p.inputs['Base Color']); nm = t.nodes.new('ShaderNodeNormalMap'); L(X_[1].outputs[0], nm.inputs[1]); L(nm.outputs[0], p.inputs['Normal']); s = t.nodes.new('ShaderNodeSeparateColor'); L(X_[2].outputs[0], s.inputs[0]); L(s.outputs[1], p.inputs['Roughness']); L(s.outputs[2], p.inputs['Metallic'])
g = bpy.data.materials.new('CarGlass'); g.use_nodes = True; g.use_backface_culling = True; q = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value = (.035, .042, .044, 1); q.inputs['Alpha'].default_value = .42; q.inputs['Roughness'].default_value = .04; g.surface_render_method = 'BLENDED'
stat = {}
for lv in LV:
    b = LV[lv]; o = obj(f'minivan_{lv}', b, [m, g] if lv != 'lo' else [m]); stat[lv] = b.tris() + 4 * WL[lv].tris(); w = {}
    W2 = Bag(); P, T, N, U, M_ = WL[lv].cat(); W2.add(P * [-1, 1, 1], T[:, ::-1], N[:, ::-1] * [-1, 1, 1], U[:, ::-1]); ml = obj('t1', WL[lv], [m]); mr = obj('t2', W2, [m]); ml.data.name = f'wheel_{lv}_left'; mr.data.name = f'wheel_{lv}_right'
    for n, sx, z in (('FL', 1, S.ZF), ('FR', -1, S.ZF), ('RL', 1, S.ZR), ('RR', -1, S.ZR)): x = bpy.data.objects.new(f'minivan_{lv}_wheel_{n}', (ml if sx > 0 else mr).data); SC = bpy.context.scene; SC.collection.objects.link(x); x.parent = o; x.location = K.B(np.array([.782 * sx, S.RW, z]))
    bpy.data.objects.remove(ml); bpy.data.objects.remove(mr)
for o in [o for o in bpy.context.scene.objects if not o.name.startswith('minivan')]: bpy.data.objects.remove(o)
os.makedirs('../out', exist_ok=True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath('../out/minivan.glb'), export_format='GLB', export_yup=True, export_image_format='JPEG', export_jpeg_quality=92, export_animations=False, export_apply=False)
print(json.dumps(stat), os.path.getsize('../out/minivan.glb'))
