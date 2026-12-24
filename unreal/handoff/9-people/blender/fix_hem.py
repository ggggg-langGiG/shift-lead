"""Keeps the trousers under the vest when a thigh lifts, for all three levels of one person. Bones, clips, pictures and the standing look stay.
The hem bones move by themselves only in the sitting clips; everywhere else LeftVest = thigh and VestWaist = hips. So:
 - which part of the hem goes with a thigh (and how softly that changes between the legs) decides running, jumping and strafing;
 - which part of that share sits on the hem bones decides sitting: only the front lies on the lap, the sides ride with the thigh;
 - the hidden top of the trousers takes the vest's weights and goes in a little."""
from hemtest import *
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
# m. split: half width of the change from left to right thigh at the front. share: thigh's part at the front hem. bsplit, bshare: the same at the back, bup: how much higher it starts there. fx, fw / wx, ww: |x| where the hem bones / the waist bone let go, and over what width.
# fz: how far forward they start. tuck: hidden trousers go in. under, over: trousers follow the vest from here to here above the hem line, at the front; bunder, bover: at the back.
C = dict(split=.14, share=.726, bsplit=.136, bshare=.8, bup=.051, fx=.078, fw=.02, wx=.17, ww=.03, fz=.051, tuck=.012, under=-.16, over=-.03, bunder=-.12, bover=-.02, smooth=1.)
def best4(w): k = np.argsort(-w, 1)[:, 4:]; w = w.copy(); np.put_along_axis(w, k, 0, 1); w[w < .012] = 0; return w/w.sum(1, keepdims=True)
class Level:
    def __init__(s, o):
        s.o, s.co, s.W, s.F = o, verts(o), weights(o), tris(o); q = parts(o); s.vest, s.jeans = q['vest'], q['jeans']; s.fo = outer(s.co, s.F, s.vest); s.Fj = s.F[s.jeans[s.F].all(1)]; n = len(s.co)
        s.ov = np.unique(s.fo); s.inner = np.setdiff1d(np.where(s.vest)[0], s.ov); s.pair = np.array([s.ov[np.argmin(((s.co[s.ov]-s.co[i])**2).sum(1))] for i in s.inner], int)
        e = np.concatenate([s.fo[:, [0, 1]], s.fo[:, [1, 2]], s.fo[:, [2, 0]]]); e = np.unique(np.sort(e, 1), axis=0); s.ab = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
        ed = edge_of(s.fo); s.hem = np.unique(ed[s.co[ed].mean(1)[:, 2] < 1.]); s.u = np.where(s.jeans)[0]; bv = BVHTree.FromPolygons(s.co.tolist(), s.fo.tolist()); s.tri, s.bar, z = [], [], []
        for i in s.u:                                                     # the vest above each trouser point, and the hem's height there
            h = bv.find_nearest(V(s.co[i])); t = s.fo[h[2]]; a, b, c = s.co[t]; m = np.linalg.lstsq(np.c_[np.stack([a, b, c], 1).T, np.ones(3)].T, np.r_[np.array(h[0]), 1], rcond=None)[0]; m = np.clip(m, 0, 1); s.tri.append(t); s.bar.append(m/m.sum())
            d = np.linalg.norm(s.co[s.hem][:, :2]-s.co[i, :2], axis=1); k = np.argsort(d)[:3]; w = 1/(d[k]+.004); z.append((s.co[s.hem][k, 2]*w).sum()/w.sum())
        s.tri, s.bar, s.above = np.array(s.tri), np.array(s.bar), s.co[s.u][:, 2]-np.array(z); s.nj = normals(s.co, s.Fj); s.I = {b: i for i, b in enumerate(rig9.B)}
        s.ed, (s.T, s.S) = ed, points(s.co, s.F, s.jeans)
    def solve(s, c=None):
        """new rest places and weights"""
        c = {**C, **(c or {})}; I = s.I; W = s.W.copy(); co = s.co.copy(); v = s.ov; x, y, z = s.co[v].T; f = -y; X = np.abs(x); w = W[v]
        L, R, LV, RV, H, VW = (I[k] for k in ('LeftUpLeg', 'RightUpLeg', 'LeftVest', 'RightVest', 'Hips', 'VestWaist')); leg = w[:, [L, R, LV, RV]].sum(1); front = ss(-.02, .06, f)
        new = leg*(1-(1-c['share'])*front); w[:, H] += w[:, VW]; w[:, VW] = 0
        y0 = .885+c['bup']+.38*np.clip(f, -.13, .11); new = np.minimum(new+ss(y0+.085, y0-.085, z)*(1-ss(-.13, .01, f))*c['bshare'], leg+w[:, H])      # the rear hem had none
        w[:, H] += leg-new; w[:, [LV, RV]] = 0; sp = c['bsplit']+(c['split']-c['bsplit'])*ss(-.05, .03, f); l = ss(-sp, sp, x); w[:, L] = new*l; w[:, R] = new*(1-l)
        full = np.zeros((len(co), w.shape[1])); full[v] = w; a, b = s.ab; n = np.bincount(a, minlength=len(co))[:, None]; low = ss(1.16, 1.06, s.co[:, 2])[:, None]
        for _ in range(int(c['smooth'])): m = np.zeros_like(full); np.add.at(m, a, full[b]); full = full*(1-.5*low)+.5*low*m/np.maximum(n, 1)
        jw = full.copy()                                                  # what the trousers follow: thighs and hips only
        w = full[v]; k = ss(c['fx']+c['fw'], c['fx'], X)*ss(c['fz']-.03, c['fz']+.04, f)
        for A, B in ((L, LV), (R, RV)): m = w[:, A]*k; w[:, A] -= m; w[:, B] += m
        m = w[:, H]*ss(1.12, 1.02, z)*ss(c['wx']+c['ww'], c['wx'], X)*ss(c['fz']-.05, c['fz']+.02, f); w[:, H] -= m; w[:, VW] += m; W[v] = best4(w); W[s.inner] = W[s.pair]
        g = ss(-.03, .05, -s.co[s.u][:, 1]); t = ss(c['bunder'], c['bover'], s.above)*(1-g)+ss(c['under'], c['over'], s.above)*g; lead = (jw[s.tri]*s.bar[:, :, None]).sum(1); W[s.u] = best4(s.W[s.u]*(1-t)[:, None]+lead*t[:, None])
        co[s.u] -= s.nj[s.u]*np.array([1, 1, .2])*(c['tuck']*ss(.0, .02, s.above))[:, None]; return co, W
    def shape(s, co, W, Ms):
        """how torn the cloth looks, cm a pose: hem edges stretched past a quarter, and trouser edges folded past 60 degrees that are not in the standing pose"""
        if not hasattr(s, 'fe'):
            d = {}
            for i, t in enumerate(s.Fj):
                if s.co[t][:, 2].max() < .66: continue
                for k in range(3): d.setdefault(tuple(sorted((t[k], t[k-1]))), []).append(i)
            q = [(e[0], e[1], *f) for e, f in d.items() if len(f) == 2]; s.fe = np.array(q); s.he = s.ed[s.co[s.ed].mean(1)[:, 2] < 1.]
        def fold(p): n = np.cross(p[s.Fj[:, 1]]-p[s.Fj[:, 0]], p[s.Fj[:, 2]]-p[s.Fj[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; return np.maximum(.5-(n[s.fe[:, 2]]*n[s.fe[:, 3]]).sum(1), 0)*np.linalg.norm(p[s.fe[:, 0]]-p[s.fe[:, 1]], axis=1)
        r = np.linalg.norm(co[s.he[:, 0]]-co[s.he[:, 1]], axis=1); z = fold(s.co); a = b = 0
        for M in Ms: p = skin(co, W, M); a += np.maximum(np.linalg.norm(p[s.he[:, 0]]-p[s.he[:, 1]], axis=1)-r*1.25, 0).sum()*100; b += np.maximum(fold(p)-z, 0).sum()*100
        return a/len(Ms), b/len(Ms)
    def cross(s, co, W, Ms): return np.array([crossing(skin(co, W, M), s.fo, s.Fj) for M in Ms])
    def through(s, co, W, Ms): return np.array([(poke(skin(co, W, M), s.fo, s.ed, s.T, s.S) > .001).sum() for M in Ms])
def tune(levels, sets, start, seconds, log):
    """looks for better numbers in C: random steps, one set for all levels. sets: (sitting poses, other poses)"""
    import time
    B = dict(split=(.02, .14), share=(.6, 1.), bsplit=(.02, .14), bshare=(0, 1.2), bup=(-.02, .06), fx=(.0, .17), fw=(.02, .1), wx=(.0, .17), ww=(.03, .15), fz=(-.04, .09), tuck=(0, .018), under=(-.16, .0), over=(-.03, .05), bunder=(-.12, .02), bover=(-.02, .06), smooth=(0, 6))
    def score(c):
        t = 0; o = []
        for v, w in levels:
            co, W = v.solve(c); a, b = v.cross(co, W, sets[0]).mean(), v.cross(co, W, sets[1]).mean(); h, f = v.shape(co, W, sets[1]); h2, f2 = v.shape(co, W, sets[0]); t += w*(a*.4+b+.4*h+1.*f+.25*f2); o.append([round(float(x), 1) for x in (a, b, h, f, f2)])
        return t, o
    c = {**C, **start}; b = score(c); log('start', b); rs = np.random.RandomState(1); t0 = time.time(); n = 0
    while time.time()-t0 < seconds:
        n += 1; d = dict(c); q = .3*(1-(time.time()-t0)/seconds)+.05
        for k in rs.choice(list(B), rs.randint(1, 4), replace=False): lo, hi = B[k]; d[k] = float(np.clip(d[k]+rs.randn()*(hi-lo)*q, lo, hi))
        if d['over'] < d['under']+.02 or d['bover'] < d['bunder']+.02: continue
        s = score(d)
        if s[0] < b[0]: b, c = s, d
    log('tries', n, 'best', b); log('numbers', {k: round(v, 3) for k, v in c.items()}); return c
