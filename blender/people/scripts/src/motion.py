"""Numbers for the clips: foot sliding, sole under the floor, inner clothes coming through the vest."""
import sys
from ras import *
from scipy.spatial import cKDTree
W=sys.argv[1]; D=dict(np.load(f'../work/{W}/low.npz')); vv,vf=D['vest_v'],D['vest_f']; n0=int(D['vest_n']); vw=weights(vv,'vest'); ed=cKDTree(vv[n0:]).query(vv)[0]; keep=(vf<n0).all(1)
P={}
import rigdef; rigdef.set_lap(vv,n0,D['jeans_v'])
for k in ('tee','jeans'):
    if k+'_v' not in D: continue
    w,t=follow(D[k+'_v'],evened(D[k+'_v'],D[k+'_f'],weights(D[k+'_v'],k)) if k=='tee' else weights(D[k+'_v'],k),vv,vw,ed); P[k]=(D[k+'_v']-vn(D[k+'_v'],D[k+'_f'])*(.2*t)[:,None],w,t)
B=[(D['boot_v']*[s,1,1],weights(D['boot_v']*[s,1,1],'boot')) for s in (1,-1)]
for n,(f,T,loop) in CLIPS.items():
    N=48; Q=[f(i/N) for i in range(N)]; o=n
    if n in ('Walk','Run'):
        v={'Walk':WALK,'Run':RUN}[n]['v']; b=[skin(*B[0],q) for q in Q]; sl=[]
        for i in range(N-1):
            low=(b[i][:,1]<.25)&(b[i+1][:,1]<.25)
            if low.any(): d=(b[i+1]-b[i])[low]+[0,0,v*T/N]; sl.append(np.abs(np.median(d[:,2])))
        o+=' slide per 1/48 cycle: median %.2f worst %.2f cm;'%(np.median(sl),max(sl))
    o+=' lowest sole %.2f;'%min(skin(*b,q)[:,1].min() for q in Q for b in B)
    for k,(v,w,t) in P.items():
        bad=0
        for q in Q[::6]:
            a=skin(vv,vw,q); nn=vn(a,vf[keep]); p=skin(v,w,q)[t>.6]; d,i=cKDTree(a[:n0]).query(p); s=((p-a[i])*nn[i]).sum(1); bad=max(bad,((s>.15)&(d<3)).mean())
        o+=' %s through vest %.1f%%;'%(k,100*bad)
    print(o)
