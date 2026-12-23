from body import *
import sys
what = sys.argv[1:]
if 'hand' in what:       # skin arms, left one (right is mirrored)
    @njit(fastmath=True)
    def fn(x,y,z): return arm_sdf(x,y,z)
    G,P = make_eval(fn); v,f = mesh(G,P,(24,74,-10),(64,132,16),.12); v = relax(v,f,P,5); np.savez(SHAPE+'arm.npz',v=v,f=f); print('arm',len(v))
if 'boot' in what:
    (a,b),(c,d) = boot_parts(.16); np.savez(SHAPE+'boot.npz',uv=a,uf=b,sv=c,sf=d); print('boot',len(a),len(c))
