from head import *
import time, sys, os; os.makedirs(SHAPE, exist_ok=True)
h = float(sys.argv[1]) if len(sys.argv) > 1 else .11
t = time.time()
v, f = mesh(G, Pf, (-10.5, -25, -12), (10.5, 13, 13.5), h)
np.savez(SHAPE+'head.npz', v=v, f=f); print(len(v), len(f), time.time()-t)
