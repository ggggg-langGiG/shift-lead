"""Game mesh + textures + skeleton + clips -> GLB (hi, mid, lo) and the source .blend.   usage: rig.py who outdir"""
import sys, os, json, math; WHO, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
from rigdef import *
import textures as TX
from people import PEOPLE
from scipy.spatial import cKDTree
import rigdef, bpy
CFG = PEOPLE[WHO]; NAME = CFG['name']; TMP = f'../work/{WHO}/tex'; os.makedirs(TMP, exist_ok=True); rng = np.random.default_rng(5)
D = dict(np.load(f'../work/{WHO}/low.npz')); HFD = np.load(f'../work/{WHO}/hairfield.npz')
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; sc.unit_settings.system = 'METRIC'
C_ = np.array([[1.,0,0],[0,0,-1],[0,1,0]]); SCALE = CFG['scale']; bl = lambda v: np.asarray(v)@C_.T*.01*SCALE
rigdef.set_lap(D['vest_v'], int(D['vest_n']), D['jeans_v'])
PARTS = {}                                              # name -> v, f, uv(per corner), kind for weights, material, normal or None
for k in [x[:-2] for x in D if x.endswith('_v')]:
    v, f, u = D[k+'_v'], D[k+'_f'], D[k+'_uv']; m = 0 if k == 'head' else 1; PARTS[k] = [v, f, u, {'cap': 'hair'}.get(k, k), m, None]
    if k in ('arm','boot'): PARTS[k+'_R'] = [v*[-1,1,1], f[:,::-1], u[:,::-1], k, m, None]
if WHO == 'driver':                                      # shaft of the boot stays inside the trouser leg when the foot is tilted
    for k, c in (('boot', AN), ('boot_R', AN*[-1,1,1])): v = PARTS[k][0] = PARTS[k][0].astype(float); t = ss_np(8.5, 12.5, v[:,1])*.3; v[:,0] += (c[0]-v[:,0])*t; v[:,2] += (c[2]-v[:,2])*t
def eyes(nr, na):
    o = []
    for sx in (1,-1):
        T, P = np.meshgrid(np.r_[0, .20, .36, .485, np.linspace(.7,1.5,max(1,nr-4))][:nr] if nr > 4 else np.linspace(0,1.5,nr), np.arange(na)*2*math.pi/na, indexing='ij'); R = ER-.012+.085*np.clip(1-(T/.485)**2,0,1); v = np.c_[(R*np.sin(T)*np.cos(P)).ravel(), (R*np.sin(T)*np.sin(P)).ravel(), (R*np.cos(T)).ravel()]; uv = np.c_[(T*np.cos(P)).ravel(), (T*np.sin(P)).ravel()]/1.55
        i, j = np.meshgrid(np.arange(nr-1), np.arange(na), indexing='ij'); a = (i*na+j).ravel(); b = (i*na+(j+1)%na).ravel(); f = np.vstack([np.c_[a,a+na,b+na], np.c_[a,b+na,b][na:]]); uv = np.array(TX.EYE[:2])+(uv*.5+.5)*TX.EYE[2]
        o.append((v@ry(-1.4*sx).T+HO+np.array([EX*sx,0,EZ]), f, uv[f]))
    v = np.vstack([o[0][0], o[1][0]]); return [v, np.vstack([o[0][1], o[1][1]+len(o[0][0])]), np.vstack([o[0][2], o[1][2]]), 'eye', 0, None]
def lashes(n=9):
    V, F, U = [], [], []; k = 0
    for sx in (1,-1):
        for up, ln in ((1,.50),(0,.26)):
            ln *= CFG.get('lash', 1); t = np.linspace(.05,.985,n); ex = -1.62+3.14*t; ey = np.array([(lid_u if up else lid_l)(a, float(sx)) for a in t]); r = ER+.12; ez = np.sqrt(np.maximum(r*r-ex**2-ey**2,.1)); o = np.c_[ex,ey,ez]; d = o/np.linalg.norm(o,axis=1,keepdims=True)*.9+np.c_[(t-.42)*.7, np.full(n,.42 if up else -.72), np.zeros(n)]; d /= np.linalg.norm(d,axis=1,keepdims=True)
            v = np.vstack([o-d*.03, o+d*ln]); v[:,0] = (v[:,0]+EX)*sx; i = np.arange(n-1); f = np.vstack([np.c_[i,i+1,i+n+1], np.c_[i,i+n+1,i+n]]); f = f if sx > 0 else f[:,::-1]; u = np.vstack([np.c_[TX.LASH[0]+t*TX.LASH[2], np.full(n,TX.LASH[1]+(.004 if up else .45*TX.LASH[3]))], np.c_[TX.LASH[0]+t*TX.LASH[2], np.full(n,TX.LASH[1]+TX.LASH[3]*.98)]]); V.append(v+HO+np.array([0,0,EZ])); F.append(f+k); U.append(u[f]); k += len(v)
    return [np.vstack(V), np.vstack(F), np.vstack(U), 'eye', 0, None]
def cards(N):
    """tufts lying on the hair body where the hair is long: broken edge instead of a cap"""
    p, n, d, ln, top, w, H = [HFD[k] for k in ('p','n','d','ln','top','w','H')]; ok = np.where((top > .30)&(ln > .8))[0]; pr = (.35+1.3*np.exp(-((w[ok]-.45)/.3)**2)); order = ok[np.argsort(rng.random(len(ok))**(1/pr))[::-1]]; got = []; R = CFG.get('cardgap', 1.05)
    for i in order:
        if len(got) >= N: break
        if not got or np.min(np.linalg.norm(p[got]-p[i],axis=1)) > R: got.append(i)
    i = np.array(got); p, n, d, ln, H = p[i], n[i], d[i], ln[i]*1.0, H[i]; M = len(i); sd = np.cross(d, n); sd /= np.linalg.norm(sd,axis=1,keepdims=True); wd = rng.uniform(1.1,1.7,M)*CFG.get('cardw',1); s = 3; c = p+n*(H*.55)[:,None]-d*(ln*.15)[:,None]; an = np.full(M,.24)+rng.normal(0,.12,M); V, U = [], []; ti = rng.integers(0,TX.NT,M)
    for q in range(s):
        for e in (-1,1): V.append(c+sd*(e*wd*.5)[:,None]); U.append(np.c_[TX.TUFT[0]+(ti+.5+e*.48)*TX.TUFT[2]/TX.NT, np.full(M,TX.TUFT[1]+.003+q/(s-1)*TX.TUFT[3]*.985)])
        c = c+(d*np.cos(an)[:,None]+n*np.sin(an)[:,None])*(ln/(s-1)*1.1)[:,None]; an = an-.45
    V = np.stack(V,1).reshape(-1,3); U = np.stack(U,1).reshape(-1,2); b = np.arange(M)[:,None]*2*s; F = np.vstack([b+[[2*q,2*q+1,2*q+3]] if h else b+[[2*q,2*q+3,2*q+2]] for q in range(s-1) for h in (0,1)]); print('cards', M, len(F)); return [V+HO, F, U[F], 'hair', 0, np.repeat(n, 2*s, 0)]
FULL = dict(PARTS); FULL['eyes'] = eyes(7, 13); FULL['lashes'] = lashes(); FULL.update({'cards': cards(CFG['cards'])} if CFG['cards'] else {})
def neck(p):                                             # open edge of the shirt round the neck
    v, f = p[0], np.asarray(p[1]); e, c = np.unique(np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), 1), axis=0, return_counts=True); m = np.zeros(len(v), bool); m[e[c == 1].ravel()] = True; return m&(v[:,1] > 143)&(np.abs(v[:,0]) < 13)
def dec(p, n, seam=False, hold=None):
    v, f, u, k, m, nn = p
    if len(f) <= n: return p
    me = bpy.data.meshes.new('t'); me.from_pydata(v.tolist(), [], f.tolist()); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', u.astype(np.float32).ravel()); o = bpy.data.objects.new('t', me); sc.collection.objects.link(o)
    d = o.modifiers.new('d','DECIMATE'); d.use_collapse_triangulate = True; d.ratio = n/len(f)
    if seam:                                             # points where the picture is cut stay put as long as possible
        key = {}
        for t, q in zip(f, np.round(u, 5)):
            for i in range(3): key.setdefault(int(t[i]), set()).add(tuple(q[i]))
        s_ = np.array([len(key.get(i, ())) > 1 for i in range(len(v))]); g = o.vertex_groups.new(name='w'); g.add(np.where(~s_)[0].tolist(), 1., 'REPLACE'); d.vertex_group = 'w'; d.vertex_group_factor = 1.; print('seam points kept', s_.sum())
    if hold is not None: g = o.vertex_groups.new(name='w'); g.add(np.where(~hold)[0].tolist(), 1., 'REPLACE'); d.vertex_group = 'w'; d.vertex_group_factor = 1.
    for _ in range(4):
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); q = sum(len(x.vertices)-2 for x in e.polygons)
        if abs(q-n) < .04*n: break
        d.ratio *= n/q
    a = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', a); e.calc_loop_triangles(); t = np.empty(len(e.loop_triangles)*3,int); e.loop_triangles.foreach_get('vertices', t); L = np.empty(len(e.loop_triangles)*3,int); e.loop_triangles.foreach_get('loops', L); U = np.empty(len(e.loops)*2); e.uv_layers[0].data.foreach_get('uv', U)
    r = [a.reshape(-1,3), t.reshape(-1,3), U.reshape(-1,2)[L].reshape(-1,3,2), k, m, None]; bpy.data.objects.remove(o); return r
MID = CFG.get('mid', dict(cap=230, collar=130, head=1300, arm=480 if CFG['sleeve'] == 'short' else 330, vest=600, tee=420 if CFG['sleeve'] == 'short' else 620, jeans=680, boot=270, watch=60, radio=60)); LOW = CFG.get('low', dict(cap=70, collar=30, head=400 if not CFG['cap'] else 340, arm=112 if CFG['sleeve'] == 'short' else 60, vest=155, tee=100 if CFG['sleeve'] == 'short' else 160, jeans=205, boot=84, watch=0, radio=12))
def bare(p, n): k = (p[1] < n).all(1); return [p[0][:n], p[1][k], p[2][k]]+p[3:]
def lod(t, e): r = {k: dec(p, t[k.split('_')[0]], k == 'head' and t['head'] > 1000) for k, p in PARTS.items() if t.get(k.split('_')[0], 0)}; r['eyes'] = e; return r
for part, p, rad in CFG.get('calm', ()):                  # single dents in the game mesh, see who.py
    v = PARTS[part][0] = np.array(PARTS[part][0], float); g = PARTS[part][1]; k = np.where(np.linalg.norm(v-np.array(p), axis=1) < rad)[0]
    for _ in range(6): q = {i: v[np.setdiff1d(np.unique(g[(g == i).any(1)]), i)].mean(0) for i in k}; print('calm', part, 'moved %.2f'%max(np.linalg.norm(q[i]-v[i]) for i in k)) if _ == 0 else 0; v[k] = [.5*v[i]+.5*q[i] for i in k]
NRIM = int(D['vest_n'])                                # vest points from here on are the folded-in rim
v = PARTS['vest'][0] = PARTS['vest'][0].astype(float); g = PARTS['vest'][1]; g = g[(g < NRIM).all(1)]; e, c = np.unique(np.sort(np.vstack([g[:,[0,1]],g[:,[1,2]],g[:,[2,0]]]),1), axis=0, return_counts=True); e = e[c == 1]; u_, i_ = np.unique(e, return_inverse=True); i_ = i_.reshape(-1,2)
if len(u_) == len(v)-NRIM:                               # folded-in edge: neighbours fold the same way, no single points sticking out
    o_ = v[NRIM:]-v[u_]; l_ = np.linalg.norm(o_, axis=1, keepdims=True).mean()
    for _ in range(8): q = o_*1.; np.add.at(q, i_[:,0], o_[i_[:,1]]); np.add.at(q, i_[:,1], o_[i_[:,0]]); o_ = q/(np.linalg.norm(q,axis=1,keepdims=True)+1e-9)*l_
    v[NRIM:] = v[u_]+o_; print('vest edge', len(u_), 'fold %.2f'%l_)
else: print('vest edge left alone')
if 'watch' in PARTS:                                     # the strap: a clean band laid round the wrist, coloured from one spot of the baked strap
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    wv, wf, wu = PARTS['watch'][:3]; _, l = cc(sp.coo_matrix((np.ones(len(wf)*2), (np.r_[wf[:,0],wf[:,1]], np.r_[wf[:,1],wf[:,2]])), shape=(len(wv),)*2), directed=False); q = (wv-WR)@HM.T; big = [i for i in range(l.max()+1) if np.ptp(q[l == i][:,2]) > 3.0]
    st = np.isin(l[wf[:,0]], big); K = 26; ang = np.arange(K)*2*math.pi/K; V = []
    for e, up in ((-.95,-.05),(-.88,.17),(.88,.17),(.95,-.05)):
        for a_ in ang:
            t = 1.; dr = np.array([0, math.cos(a_), math.sin(a_)])
            while arm_sdf(*(WR+HM.T@(np.array([-3.2+e,0,0])+dr*t))) < 0: t += .02
            V.append(WR+HM.T@(np.array([-3.2+e,0,0])+dr*(t+up)))
    STU = np.array([[k/K-.5, r_/3-.5] for r_ in range(4) for k in range(K)]); F = []
    for r_ in range(3):
        for i in range(K): j = (i+1)%K; F += [(r_*K+i,r_*K+j,r_*K+K+j),(r_*K+i,r_*K+K+j,r_*K+K+i)]
    V, F = np.array(V), np.array(F); n = np.cross(V[F[:,1]]-V[F[:,0]], V[F[:,2]]-V[F[:,0]]); c_ = V[F].mean(1)-V.mean(0)
    if (n*c_).sum() < 0: F = F[:,::-1]
    a3 = np.linalg.norm(np.cross(wv[wf[st][:,1]]-wv[wf[st][:,0]], wv[wf[st][:,2]]-wv[wf[st][:,0]]), axis=1); sp_ = wu[st][a3.argmax()].mean(0)
    keep = wf[~st]; ku, ki = np.unique(keep, return_inverse=True); PARTS['watch'][:3] = [np.vstack([V, wv[ku]]), np.vstack([F, ki.reshape(-1,3)+len(V)]), np.concatenate([sp_+STU[F]*.006, wu[~st]])]
SETS = {'hi': FULL, 'mid': lod(MID, eyes(4, 9)), 'lo': lod(LOW, eyes(3, 5))}; SETS['lo']['vest'] = dec(bare(PARTS['vest'], NRIM), LOW['vest'])
if 'collar' in PARTS:                                    # far mesh: no skin between collar and shirt
    SETS['lo']['tee'] = dec(PARTS['tee'], LOW['tee']+45, hold=neck(PARTS['tee'])); v = SETS['lo']['head'][0]; k = .32*ss_np(151.5, 148, v[:,1]); v[:,0] *= 1-k; v[:,2] -= (v[:,2]+3)*k
def tuck(q, o, gap, it=14):
    """few triangles cut corners: pull the inner layer q in until no point of its faces shows through the outer layer o"""
    v, f = q[0].copy(), q[1]; ov, of = o[0], o[1]; b = np.array([(i, j, 8-i-j) for i in range(9) for j in range(9-i)])/8.; sm = lambda V, F: np.einsum('kb,fbc->fkc', b, V[F])
    P = sm(ov, of); fn = np.cross(ov[of[:,1]]-ov[of[:,0]], ov[of[:,2]]-ov[of[:,0]]); fn /= np.linalg.norm(fn,axis=1,keepdims=True)+1e-9; N = np.repeat(fn, len(b), 0); P = P.reshape(-1,3); T = cKDTree(P); ed = np.sort(np.vstack([of[:,[0,1]],of[:,[1,2]],of[:,[2,0]]]),1); e, c = np.unique(ed, axis=0, return_counts=True); e = e[c == 1]
    B = np.concatenate([ov[e[:,0]]*(1-t)+ov[e[:,1]]*t for t in np.linspace(0,1,9)]) if len(e) else np.zeros((1,3))+1e3; inner = cKDTree(B).query(P)[0] > .25
    for k in range(it):
        S = sm(v, f); d, i = T.query(S.reshape(-1,3)); s = ((S.reshape(-1,3)-P[i])*N[i]).sum(1)+gap; gn = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); gn = np.repeat(gn/(np.linalg.norm(gn,axis=1,keepdims=True)+1e-9), len(b), 0); bad = np.where((d < 2.2)&inner[i]&((gn*N[i]).sum(1) > .5), np.clip(s, 0, 1.5), 0); mv = np.zeros(len(v)); dr = np.zeros((len(v),3)); w = (np.tile(b, (len(f),1))**.5*bad[:,None])
        for a in range(3): j = np.repeat(f[:,a], len(b)); np.maximum.at(mv, j, w[:,a]); np.add.at(dr, j, N[i]*w[:,a,None])
        if bad.max() < .02+gap*.3: break
        v -= dr/(np.linalg.norm(dr,axis=1,keepdims=True)+1e-9)*mv[:,None]; q_ = v-q[0]; v = q[0]+q_*np.minimum(1, 1.6/(np.linalg.norm(q_,axis=1,keepdims=True)+1e-9))      # never more than 1.6 cm
    print('tuck', k, 'left %.2f'%bad.max()); q[0] = v
for s_, g_ in (('mid', .10), ('lo', .25)):
    S_ = SETS[s_]; tuck(S_['tee'], S_['vest'], g_)
    if 'jeans' in S_: tuck(S_['jeans'], S_['vest'], g_)
    for k_ in ('head','arm','arm_R'): tuck(S_[k_], S_['tee'], g_)
# ---- skeleton
ad = bpy.data.armatures.new(NAME+'Skeleton'); arm = bpy.data.objects.new(NAME, ad); sc.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
for n in BN:
    b = ad.edit_bones.new(n); b.head = bl(POS[n]); b.tail = bl(tail(n)); b.align_roll((0,-1,0) if abs(nrm(tail(n)-POS[n])[2]) < .9 else (0,0,1)); 
    if PAR[n]: b.parent = ad.edit_bones[PAR[n]]
bpy.ops.object.mode_set(mode='OBJECT'); RB = {n: np.array(ad.bones[n].matrix_local.to_3x3()) for n in BN}
# ---- materials
def material(at, size, fmt):
    m = bpy.data.materials.new(f'{NAME}{at.title()}'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 0; b.inputs['IOR'].default_value = 1.5; T = {}
    for nm in ('color','normal','orm'):
        im = TEXS[size][at, nm]; al = im.mode == 'RGBA'; ext = fmt if fmt == 'webp' else ('png' if al else 'jpg'); fn = os.path.abspath(f'{TMP}/{WHO}-{at}-{nm}-{size}.{ext}'); im.save(fn, **({'quality': 93, 'method': 6} if ext == 'webp' else {'quality': 90, 'subsampling': 0} if ext == 'jpg' else {'optimize': True}))
        i = bpy.data.images.load(fn); i.name = f'{WHO}-{at}-{nm}'; i.pack(); i.filepath = f'//{WHO}-{at}-{nm}.{ext}'; i.colorspace_settings.name = 'sRGB' if nm == 'color' else 'Non-Color'; n = nt.nodes.new('ShaderNodeTexImage'); n.image = i; T[nm] = n; n.location = (-700, {'color':300,'orm':0,'normal':-300}[nm])
    nt.links.new(T['color'].outputs[0], b.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); s.location = (-300,0); nt.links.new(T['orm'].outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic']); n = nt.nodes.new('ShaderNodeNormalMap'); n.location = (-300,-300); nt.links.new(T['normal'].outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])
    if at == 'head': g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .42; g.location = (-300,300); nt.links.new(T['color'].outputs[1], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs['Alpha'])
    m.use_backface_culling = False; return m
SZ = {'hi': 1024, 'mid': 512, 'lo': 256}; TEXS = {}
for s in (2048, 1024, 512, 256): TEXS[s] = TX.build(WHO, CFG['iris'], CFG['hair'], s, lumtop=CFG['hairlum'], skin=CFG['skin'], topshade=CFG.get('topshade'), calm=CFG.get('calm', ()), rough=CFG.get('skinrough', 0), white=CFG.get('white', 1), vest=CFG['vest'], vest2=CFG.get('vest2')) if s == 2048 else {k: im.resize((s,s), 1) for k, im in TEXS[2048].items()}
if os.environ.get('VEST2'):
    for s in TEXS: TEXS[s]['body','color'] = TEXS[s]['body','color2']
elif CFG.get('vest2'):
    for s in (1024, 512): TEXS[s]['body','color2'].save(f"{OUT}/{WHO}-body-color-{CFG['vest2name']}-{s}.jpg", quality=90, subsampling=0)
TUCK = .2
def merged(S):
    V, F, U, W, M, N = [], [], [], [], [], []; k = 0; vv, vf = S['vest'][0], np.asarray(S['vest'][1]); ek = {}
    vw = weights(np.asarray(vv, float), 'vest'); v0 = PARTS['vest'][0]; nr = NRIM; ed = cKDTree(v0[nr:]).query(vv)[0]
    for nm, (v, f, u, kind, m, nn) in S.items():
        w = weights(np.asarray(v, float), kind); v, w = rigdef.armpit(np.asarray(v, float), np.asarray(f), w) if kind == 'tee' else (v, w)
        me = bpy.data.meshes.new('n'); me.from_pydata(v.tolist(), [], np.asarray(f).tolist()); me.shade_smooth(); q = np.empty(len(v)*3); me.vertex_normals.foreach_get('vector', q); q = q.reshape(-1,3) if nn is None else nn; bpy.data.meshes.remove(me)
        V.append(v); F.append(np.asarray(f)+k); U.append(u)
        if kind in ('tee','jeans'): w, t = follow(np.asarray(v, float), w, vv, vw, ed); V[-1] = v-q*(TUCK*t)[:,None]
        W.append(w); M.append(np.full(len(f), m)); N.append(q); k += len(v)
    return [np.concatenate(a) for a in (V, F, U, W, M, N)]
OBJ = {}; REP = {}
def make(lv, mats):
    global TUCK; TUCK = {'hi': .2, 'mid': .7, 'lo': 1.3}[lv]
    V, F, U, W, M, N = merged(SETS[lv]); me = bpy.data.meshes.new(f'{NAME}_{lv}'); me.from_pydata(bl(V).tolist(), [], F.tolist()); me.shade_smooth(); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', U.astype(np.float32).ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', M.astype(np.int32)); me.normals_split_custom_set_from_vertices((N@C_.T).tolist()); o = bpy.data.objects.new(f'{NAME}_{lv}', me); sc.collection.objects.link(o)
    for i, n in enumerate(BN):
        g = o.vertex_groups.new(name=n)
        for j in np.where(W[:,i] > 0)[0]: g.add([int(j)], float(W[j,i]), 'REPLACE')
    o.parent = arm; a = o.modifiers.new('Skeleton','ARMATURE'); a.object = arm; OBJ[lv] = o; me.validate(); REP[lv] = dict(triangles=len(me.polygons), vertices=len(V)); np.savez(f'../work/{WHO}/skin_{lv}.npz', V=V, F=F, U=U, W=W, M=M, N=N); return o
# ---- clips
arm.animation_data_create()
def key(name, f, T, loop):
    n = int(round(T*30)); act = bpy.data.actions.new(name); act.use_fake_user = True; arm.animation_data.action = act; sc.render.fps = 30; last = {}
    for i in range(n+1):
        p = f(i/n if not loop else (i/n)%1 if i < n else 0.)
        for b in BN:
            pb = arm.pose.bones[b]; pb.rotation_mode = 'QUATERNION'; r = C_@p.R.get(b, np.eye(3))@C_.T; m = RB[b].T@r@RB[b]; q = Matrix(m.tolist()).to_quaternion(); 
            if b in last and last[b].dot(q) < 0: q.negate()
            last[b] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=i*T*30/n)
            if 'Vest' in b and p.loc: pb.location = (RB[b].T@bl(p.loc.get(b, np.zeros(3)))).tolist(); pb.keyframe_insert('location', frame=i*T*30/n)
            if b == 'Hips': pb.location = (RB[b].T@bl(p.hip)).tolist(); pb.keyframe_insert('location', frame=i*T*30/n)
    return act
from mathutils import Matrix
if os.environ.get('CHECK'): CLIPS['Reach'] = (reach, 1., True)
for n, (f, T, loop) in CLIPS.items():
    a = key(n, f, T, loop); tr = arm.animation_data.nla_tracks.new(); tr.name = n; s = tr.strips.new(n, 0, a); s.name = n; tr.mute = True
arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_quaternion = (1,0,0,0); pb.location = (0,0,0)
def export(lv, anim):
    bpy.ops.object.select_all(action='DESELECT'); arm.select_set(True); OBJ[lv].select_set(True); fn = f'{OUT}/{WHO}-{lv}.glb'
    bpy.ops.export_scene.gltf(filepath=fn, export_format='GLB', use_selection=True, export_apply=False, export_yup=True, export_animations=anim, export_animation_mode='NLA_TRACKS' if anim else 'ACTIONS', export_skins=True, export_influence_nb=4, export_all_influences=False, export_morph=False, export_tangents=False, export_image_format='AUTO', export_optimize_animation_size=True, export_def_bones=False, export_rest_position_armature=True, export_extras=False, export_cameras=False, export_lights=False)
    REP[lv]['bytes'] = os.path.getsize(fn)
for lv in ('hi','mid','lo'):
    mats = [material('head', SZ[lv], 'glb'), material('body', SZ[lv], 'glb')]; o = make(lv, mats); 
    for m, n in zip(mats, ('Head','Body')): m.name = NAME+n
    export(lv, lv == 'hi')
    for m in mats: m.name += '_'+lv
# ---- source file: 2048 pictures, all three meshes, all clips
mats = [material('head', 2048, 'webp'), material('body', 2048, 'webp')]
for lv, o in OBJ.items():
    for i in range(2): o.data.materials[i] = mats[i]
    o.hide_set(lv != 'hi'); o.hide_render = lv != 'hi'
if CFG.get('vest2') and not os.environ.get('VEST2'):      # second vest colour as a spare material
    TEXS[2048]['body','color'] = TEXS[2048]['body','color2']; m2 = material('body', 2048, 'webp'); m2.name = f"{NAME}Body{CFG['vest2name'].title()}"; m2.use_fake_user = True
    for nd in [n for n in m2.node_tree.nodes if n.type == 'TEX_IMAGE']:
        kind = nd.image.name.split('.')[0].split('-')[-1]
        if kind == 'color': nd.image.name = f"{WHO}-body-color-{CFG['vest2name']}"; nd.image.filepath = f"//{WHO}-body-color-{CFG['vest2name']}.webp"
        else: nd.image = next(n.image for n in mats[1].node_tree.nodes if n.type == 'TEX_IMAGE' and n.image.name.split('.')[0].endswith('-'+kind))
bpy.data.orphans_purge(do_recursive=True)
for m, n in zip(mats, ('Head','Body')): m.name = NAME+n
for im in bpy.data.images: im.filepath = '//'+os.path.basename(im.filepath)
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'{OUT}/{WHO}-source.blend'), compress=False, relative_remap=False)
import zstandard, re                                     # the program writes the folder of this machine into the file: blank it, then compress
fn = f'{OUT}/{WHO}-source.blend'; b = open(fn, 'rb').read(); here = os.path.abspath('..').encode()
for p in sorted({os.path.abspath(OUT).encode(), os.path.abspath(TMP).encode(), here}, key=len, reverse=True): b = b.replace(p, b'/'+b'x'*(len(p)-1))
b = re.sub(b'[ -~]*'+here.split(b'/')[-2]+b'/'+here.split(b'/')[-1]+b'/[ -~]*', lambda m: b'x'*len(m.group()), b)
open(fn, 'wb').write(zstandard.ZstdCompressor(level=12).compress(b))
json.dump(REP, open(f'../work/{WHO}/report.json','w')); print(REP, 'blend', os.path.getsize(f'{OUT}/{WHO}-source.blend'))
