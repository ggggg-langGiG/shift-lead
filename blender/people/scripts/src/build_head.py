from head import *
import time, sys, os; os.makedirs(SHAPE, exist_ok=True)
h = float(sys.argv[1]) if len(sys.argv) > 1 else .11
t = time.time()
v, f = mesh(G, Pf, (-10.5, -25, -12), (10.5, 13, 13.5), h)
if PP.get('straight'):                    # weld slivers: they render as dark specks on the skin
    from scipy.spatial import cKDTree
    m = np.arange(len(v)); pr = cKDTree(v).query_pairs(h*.12, output_type='ndarray'); pr.sort(1); pr = pr[np.argsort(-pr[:,1])]
    for a, b in pr: m[b] = min(m[b], a)
    for _ in range(8): m = m[m]
    f = m[f]; f = f[(f[:,0] != f[:,1])&(f[:,1] != f[:,2])&(f[:,2] != f[:,0])]; u, i = np.unique(f, return_inverse=True); print('welded', len(v)-len(u)); v = v[u]; f = i.reshape(-1,3)
np.savez(SHAPE+'head.npz', v=v, f=f); print(len(v), len(f), time.time()-t)
