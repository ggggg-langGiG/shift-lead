"""Hem of the vest over the thighs: solves the five hem bones per moment, writes hem.json, prints how much comes through.
usage: WHO=x hemfit.py [fit] clips...      needs work/<who>/rest.npz (prev.py with DUMP=1)"""
import sys, os, json; sys.path.append('../pylib')
import rigdef as R
from rigdef import *
from scipy.spatial import cKDTree
A = sys.argv[1:]; FIT = 'fit' in A; A = [a for a in A if a != 'fit'] or list(R.RAW)
D = np.load(f'../work/{WHO}/rest.npz'); vv, vf, vr = D['vest'], D['vestf'], D['vestr']
if os.environ.get('GAMEMESH'):     # fit the finished game mesh in place of the detailed cloth
    L = dict(np.load(f'../work/{WHO}/low.npz')); n_ = int(L['vest_n'])
    def fine(v, f, k):
        for _ in range(k):
            e = np.sort(np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]), 1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.ravel()+len(v); m = len(f); a, b, c = i[:m], i[m:2*m], i[2*m:]; v = np.vstack([v, v[u].mean(1)]); f = np.vstack([np.c_[f[:,0],a,c], np.c_[a,f[:,1],b], np.c_[c,b,f[:,2]], np.c_[a,b,c]])
        return v, f
    vf = L['vest_f']; vv, vf = fine(L['vest_v'][:n_], vf[(vf < n_).all(1)], 2); vr = vv; D = {k: D[k] for k in ('tee','teef')}; D['jeans'], D['jeansf'] = fine(L['jeans_v'], L['jeans_f'], 2)
    e_, c_ = np.unique(np.sort(np.vstack([vf[:,[0,1]], vf[:,[1,2]], vf[:,[2,0]]]), 1), axis=0, return_counts=True); D['ved'] = cKDTree(vv[np.unique(e_[c_ == 1])]).query(vv)[0]
def nrmls(v, f):
    n = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); o = np.zeros_like(v)
    for i in range(3): np.add.at(o, f[:,i], n)
    return o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-12)
def thin(v, h):                    # one point per cube
    k = np.unique(np.floor(v/h).astype(int), axis=0, return_index=True)[1]; return np.sort(k)
R.set_lap(vv, len(vv), D['jeans']); VW = weights(vv, 'vest'); ed = D['ved']; ks = thin(vv, 1.0)
G_ = {}
for k in ('jeans','tee'):
    v, f = D[k], D[k+'f']; HID = globals().setdefault('HID', {}); HID[k] = covered(v, k, vv[ks], ed[ks]); w, t = follow(v, R.evened(v, f, weights(v, k)) if k == 'tee' else weights(v, k), vv[ks], VW[ks], ed[ks]); G_[k] = (v, f, w)
hy = vr[:,1].min(); s1 = thin(vv, 1.7); s1 = s1[vv[s1,1] < 119]; Vs, Ws = vv[s1], VW[s1]; T0 = cKDTree(Vs); dd, ii = T0.query(Vs, k=7); E_ = np.array(sorted({(min(a,b),max(a,b)) for a, r_ in enumerate(ii) for b in r_[1:]})); E_ = E_[(np.linalg.norm(Vs[E_[:,0]]-Vs[E_[:,1]],axis=1) < 3.2)]; L0 = np.linalg.norm(Vs[E_[:,0]]-Vs[E_[:,1]],axis=1)
Vn = nrmls(vv, vf)[s1]; Es = ed[s1]; _j = D['jeans']; js = thin(_j, .9); js = js[(_j[js,1] > 74)&(_j[js,1] < 97)&(_j[js,2] > 2)]
JI = [IX[n] for n in HEM]
def fast(P0):                      # posed vest as a function of the hem bones only
    G, T = P0.fk(); base = np.zeros_like(Vs)
    for i, n in enumerate(BN):
        if i in JI: continue
        w = Ws[:,i]
        if w.any(): base += w[:,None]*((Vs-POS[n])@G[n].T+T[n])
    par = [(G[PAR[n]], T[PAR[n]], np.asarray(P0.loc.get(n, np.zeros(3))), P0.R.get(n, np.eye(3))) for n in HEM]
    bn = np.zeros_like(Vs)
    for i, n in enumerate(BN):
        if i not in JI and Ws[:,i].any(): bn += Ws[:,i,None]*(Vn@G[n].T)
    def f(q, nn=False):
        o = base.copy(); m = bn.copy()
        for (Gp, Tp, l, r0), n, d, i in zip(par, HEM, q, JI):
            g = Gp@r0@expm(d[3:]); t = Tp+Gp@(POS[n]-POS[PAR[n]]+l+d[:3]); o += Ws[:,i,None]*((Vs-POS[n])@g.T+t); m += Ws[:,i,None]*(Vn@g.T)
        return (o, m/(np.linalg.norm(m,axis=1,keepdims=True)+1e-9)) if nn else o
    return f
def obstacle(P0):
    V, N = [], []
    for k, (v, f, w) in G_.items():
        p = skin(v, w, P0); n = nrmls(p, f); s = thin(v, .9); s = s[v[s,1] < 122]; s = s[(v[s,1] > 45)&~HID[k][s]]; V.append(p[s]); N.append(n[s])
    V, N = np.vstack(V), np.vstack(N); return cKDTree(V), V, N
_B = []                            # seated: left and right mirror each other, the zip stays in the middle
for k in (0, 2):
    for c, m in enumerate((-1,1,1,1,-1,-1)): e = np.zeros(30); e[k*6+c] = 1; e[(k+1)*6+c] = m; _B.append(e)
for c in (1,2,3): e = np.zeros(30); e[24+c] = 1; _B.append(e)
SYM = np.array(_B).T; GAP = float(os.environ.get('GAP', .85))
def solve(P0, q0, prior, lam):
    f = fast(P0); T, OV, ON = obstacle(P0); S = np.array([1,1,1,.12,.12,.12]); x = (q0/S).ravel(); pr = (prior/S).ravel()
    st = 6. if seated else 5.
    JP = skin(_j[js], G_['jeans'][2][js], P0)
    def res(x):
        p, pn = f(x.reshape(5,6)*S, True); dj, ij = cKDTree(p).query(JP, k=3); sj = ((JP[:,None]-p[ij])*pn[ij]).sum(2).mean(1); jt = np.where((dj[:,0]**2-sj*sj < 5.)&(dj[:,0] < 6)&(Es[ij].min(1) > .8), np.clip(sj+(1.0 if WHO != 'driver' else .45), 0, 4), 0); d, i = T.query(p, k=3); s = ((p[:,None]-OV[i])*ON[i]).sum(2).mean(1); a = np.where((d[:,0]**2-s*s < 4.)&(d[:,0] < 7), np.clip(GAP-s, 0, 5), 0); l = np.linalg.norm(p[E_[:,0]]-p[E_[:,1]],axis=1)/L0-1
        hi = np.where((d[:,0] < 30), np.clip(d[:,0]-6, 0, 20)*.05, 0) if seated else 0*a
        return np.r_[jt*(2.5 if WHO != 'driver' else 1.2), a*1.0, st*.35*l, hi, lam*(x-pr)]
    res0 = res; B = SYM if seated else np.eye(30); x0 = x; y = np.zeros(B.shape[1]); m_ = len(y); res = lambda y: res0(x0+B@y); x = y; r = res(x); mu = 1.
    for it in range(30 if seated else 14):
        J = np.stack([(res(x+e)-r)/.05 for e in np.eye(m_)*.05], 1); 
        for _ in range(5):
            dx = np.linalg.solve(J.T@J+mu*np.eye(m_), -J.T@r); r2 = res(x+dx)
            if r2@r2 < r@r: x = x+dx; mu *= .4; break
            mu *= 4
        else: break
        if r@r-r2@r2 < 1e-3*(r@r): r = r2; break
        r = r2
    return (x0+B@x).reshape(5,6)*S
def measure(q):
    """share of the covered cloth that shows through the vest, and by how much"""
    a = skin(vv, VW, q); n = nrmls(a, vf); K = ks; T = cKDTree(a[K]); o = []
    for k, (v, f, w) in G_.items():
        c = COV[k]; p = skin(v[c], w[c], q); d, i = T.query(p, k=3); s = ((p[:,None]-a[K][i])*n[K][i]).sum(2).mean(1); bad = (s > .12)&(d[:,0] < 4); o += [100*bad.mean(), s[bad].max() if bad.any() else 0.]
    p = skin(v0_ := D['jeans'][js], G_['jeans'][2][js], q); d, i = cKDTree(a).query(p); s_ = ((p-a[i])*n[i]).sum(1); bad = (s_ > .1)&(d < 5)&(d*d-s_*s_ < 1.)&(ed[i] > 1.2); o[0] += 100*bad.mean(); o[1] = max(o[1], s_[bad].max() if bad.any() else 0)
    O, OV, ON = obstacle(q); b = s1; d, i = O.query(a[b], k=3); s = ((a[b][:,None]-OV[i])*ON[i]).sum(2).mean(1); bad = (s < -.12)&(d[:,0] < 9)&(d[:,0]**2-s*s < 1.5); return o+[100*bad.mean(), -s[bad].min() if bad.any() else 0.]
COV = {}                           # what lies under the vest on the resting body, a finger inside its rim
Tv = cKDTree(vv[ks])
for k, (v, f, w) in G_.items():
    d, i = Tv.query(v); i = ks[i]; c = np.where((d < 5)&(ed[i] > 1.2)&~HID[k])[0]; COV[k] = c[thin(v[c], .8)]
if __name__ == '__main__':
    HF = f'../work/{WHO}/hem.json'; me = json.load(open(HF)) if os.path.exists(HF) else {}
    for n in A:
        fn, T_, loop = R.RAW[n]; seated = n in ('Drive','Forklift'); m = 24 if n in ('Walk','Run') else 1
        if FIT:
            q = np.zeros((m,5,6)); z = np.zeros((5,6))
            for i in range(m): q[i] = solve(fn(i/m), z if i == 0 else q[i-1], z, .10 if not seated else .05)
            if m > 1:
                for _ in range(2):
                    sm = q.copy()
                    for _k in range(2): sm = .5*sm+.25*(np.roll(sm,1,0)+np.roll(sm,-1,0))
                    for i in range(m): q[i] = solve(fn(i/m), sm[i], sm[i], .6)
                sm = .5*q+.25*(np.roll(q,1,0)+np.roll(q,-1,0)); q = sm
            me[n] = np.round(q, 3).tolist(); json.dump(me, open(HF,'w'))
        N = 48 if n in ('Walk','Run') else 12
        for lab, F in (('before', fn), ('after', dressed(n, fn, loop) if not FIT else (lambda K: (R.HEMT.__setitem__(n, K), dressed(n, fn, loop))[1])(me[n]))) if n in me else (('before', fn),):
            M = np.array([measure(F(i/N)) for i in range(N)]); print(WHO, n, lab, 'jeans through %% mean %.2f worst %.2f (at %.2f) depth %.1f | shirt mean %.2f worst %.2f depth %.1f | vest inside mean %.2f worst %.2f depth %.1f'%(M[:,0].mean(), M[:,0].max(), M[:,0].argmax()/N, M[:,1].max(), M[:,2].mean(), M[:,2].max(), M[:,3].max(), M[:,4].mean(), M[:,4].max(), M[:,5].max()), flush=True)
