"""Hands and forearms against vest and trousers over whole clips: nearest distance and share of points inside.  WHO=x handcheck.py [clips]"""
import sys; sys.argv, A = ['x'], sys.argv[1:]
from hemfit import *
av = np.load(SHAPE+'arm.npz'); v = av['v']; j = np.unique(np.floor(v/.5).astype(int), axis=0, return_index=True)[1]; v = v[j]; lo = (v-WR)@HM.T; long = PP['sleeve'] == 'long'
v = np.vstack([v, v*[-1,1,1]]); hand = np.tile(lo[:,0] > -1, 2); fore = np.tile((lo[:,0] <= -1)&(lo[:,0] > (-3 if long else -26)), 2); w = weights(v, 'arm')
P_ = [('vest', vv, vf, VW)]+[('trousers', *G_['jeans'])]
for c in A or list(R.CLIPS):
    n = 24; best = {}
    for i in range(n):
        q = R.CLIPS[c][0](i/n); p = skin(v, w, q)
        for nm, V, F, W in P_:
            s = thin(V, .7); o = skin(V, W, q); N = nrmls(o, F); d, k = cKDTree(o[s]).query(p, k=3); sg = ((p[:,None]-o[s][k])*N[s][k]).sum(2).mean(1); sg = np.where(d[:,0] < 5, np.where(np.abs(sg) < d[:,0], np.sign(sg)*d[:,0], sg), d[:,0])
            for g, m in (('hand', hand), ('forearm', fore)): z = sg[m]; b = best.setdefault(g+'/'+nm, [99, 0., 0]); b[1] = max(b[1], 100*(z < 0).mean()); b[:] = [z.min(), b[1], i/n] if z.min() < b[0] else b
    print(c, ' '.join(f'{k}: {b[0]:.1f} cm at {b[2]:.2f}, inside {b[1]:.1f}%;' for k, b in best.items()), flush=True)
