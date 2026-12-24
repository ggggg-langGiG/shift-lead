"""The hem of one person, all three levels: reads src/<who>-source.blend and the GLBs, writes next/<who>-hi|mid|lo.glb.
WHO=crew blender -b --python fix_person.py -- folder [tune 480]        (who: lead when WHO is not set; tune looks for new numbers first and prints them)
Only the places and weights of vest and trouser points change inside the GLB; every other byte (clips, rest pose, pictures, materials) stays.
hi starts from next/<who>-hi.glb when make_lead_hi.py has made one, else from src/."""
import sys, struct, json, os, shutil; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig9; rig9.load(); from hemshow import *; import fix_hem as H
A = sys.argv[sys.argv.index('--')+1:]; OUT = A[0]; WHO = rig9.WHO; R = os.path.join(rig9.HERE, '..'); say = lambda *a: print('FIX', *a, flush=True)
KIND = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4), 5121: ('u1', 1)}; WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
def patch(src, dst, v, co, W):
    b = bytearray(open(src, 'rb').read()); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); base = 28+n
    def view(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; t, s = KIND[a['componentType']]; w = WIDE[a['type']]; assert bv.get('byteStride', s*w) == s*w
        return np.frombuffer(b, t, a['count']*w, base+bv.get('byteOffset', 0)+a.get('byteOffset', 0)).reshape(-1, w)
    names = [j['nodes'][k]['name'] for k in j['skins'][0]['joints']]; order = [rig9.B.index(x) for x in names]; old = np.c_[v.co[:, 0], v.co[:, 2], -v.co[:, 1]]; new = np.c_[co[:, 0], co[:, 2], -co[:, 1]]; moved = worst = 0
    for m in j['meshes']:
        for p in m['primitives']:
            q = p['attributes']; P, J, X = view(q['POSITION']), view(q['JOINTS_0']), view(q['WEIGHTS_0']); had = np.zeros((len(P), len(names))); np.add.at(had, (np.arange(len(P))[:, None], J.astype(int)), X)
            for i in range(len(P)):                                        # which point of the source this is: by place, and by its old weights where two share a place
                d = np.abs(old-P[i]).max(1); k = np.where(d < 2e-5)[0]; assert len(k), ('no source point for', i, d.min()); k = k[np.argmin(np.abs(v.W[k][:, order]-had[i]).sum(1))]; e = np.abs(v.W[k][order]-had[i]).max(); worst = max(worst, e)
                if not (v.vest[k] or v.jeans[k]): continue
                if np.abs(co[k]-v.co[k]).max() > 1e-7: P[i] = new[k]
                w = W[k][order]; o = np.argsort(-w)[:4]; w4 = w[o]/w[o].sum()
                if np.abs(w-v.W[k][order]).max() > 1e-6: J[i] = np.where(w4 > 0, o, 0); X[i] = w4; moved += 1
            a = j['accessors'][q['POSITION']]; lo, hi = P.min(0), P.max(0); assert (lo >= np.array(a['min'])-1e-6).all() and (hi <= np.array(a['max'])+1e-6).all()     # the outline stays, so the header stays
    open(dst+'.new', 'wb').write(b); os.replace(dst+'.new', dst); say(os.path.basename(dst), 'points changed', moved, 'old weights matched within', round(float(worst), 4))
TUCK = dict(hi=.004, mid=.009, lo=.012)                                    # m the hidden trousers go in: the coarser the shape, the more it needs
PO = {k: [mats(p) for p in v] for k, v in poses().items()}; SIT = [k for k in ('Drive', 'Forklift') if k in PO]
LV = {k: H.Level(bpy.data.objects[f'{rig9.NAME}_{k}']) for k in ('hi', 'mid', 'lo')}; c = dict(H.C)
if 'tune' in A:
    ms = [m for k in ('Run 650', 'Sprint 1040', 'Right 650', 'Left 650', 'Jump') for m in PO[k][1::4]]; c = H.tune([(LV['hi'], 1), (LV['mid'], 1), (LV['lo'], .6)], ([PO[k][0] for k in SIT], ms), {}, float(A[A.index('tune')+1]), say)
setup()
for lv, v in LV.items():
    co, W = v.solve({**c, 'tuck': TUCK[lv]}); say(lv, 'hidden trousers in by at most', round(float(np.abs(co-v.co).max()*100), 2), 'cm; vest places changed', int((np.abs(co-v.co).max(1) > 0)[v.vest].sum())); say(f'{lv:4}{"":18}cut line cm: before mean/worst -> after      seen cm2: before -> after')
    for k, m in PO.items(): x, y = v.cross(v.co, v.W, m), v.cross(co, W, m); w = int(np.argmax(x)); a, b = (seen(skin(q, u, m[w]), v.fo, v.Fj) for q, u in ((v.co, v.W), (co, W))); say(f'{lv:4}{k:18}{x.mean():6.1f}{x.max():6.1f} ->{y.mean():6.2f}{y.max():6.1f}      {a:6.0f} ->{b:6.0f}')
    src = f'{R}/next/{WHO}-hi.glb' if lv == 'hi' and os.path.exists(f'{R}/next/{WHO}-hi.glb') else f'{R}/src/{WHO}-{lv}.glb'
    keep = f'{OUT}/{WHO}-hi-unfixed.glb'
    if lv == 'hi' and 'next' in src: src = src if not os.path.exists(keep) else keep; shutil.copyfile(src, keep) if src != keep else None                      # so it can run twice
    patch(src, f'{R}/next/{WHO}-{lv}.glb', v, co, W); np.savez(f'{OUT}/fit_{lv}.npz', co=co, W=W)
say('DONE')
