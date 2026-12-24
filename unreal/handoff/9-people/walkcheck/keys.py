import sys,glob,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walkcheck')
from glb import *
R='C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/'
ref={k:G(R+f) for k,f in dict(walk2lead='walk2/lead-hi.glb',walk2crew='walk2/crew-hi.glb',srclead='src/lead-hi.glb',srccrew='src/crew-hi.glb',srcdriver='src/driver-hi.glb').items()}
rot=lambda q:np.array([[1-2*(q[1]**2+q[2]**2),2*(q[0]*q[1]-q[2]*q[3]),2*(q[0]*q[2]+q[1]*q[3])],[2*(q[0]*q[1]+q[2]*q[3]),1-2*(q[0]**2+q[2]**2),2*(q[1]*q[2]-q[0]*q[3])],[2*(q[0]*q[2]-q[1]*q[3]),2*(q[1]*q[2]+q[0]*q[3]),1-2*(q[0]**2+q[1]**2)]])
def cmp(a,b,c):
    if c not in a.names() or c not in b.names(): return None
    A,B=a.clip(c),b.clip(c); ta=max(v[0][-1] for v in A.values()); tb=max(v[0][-1] for v in B.values())
    if abs(ta-tb)>1e-3: return 'length %.3f/%.3f'%(ta,tb)
    d=0
    for t in np.linspace(0,ta,13):
        P,Q=a.world(A,t),b.world(B,t); d=max(d,max(np.linalg.norm(P[k][:3,3]-Q[k][:3,3])*100 for k in P if k in Q))
    return '%.3f cm'%d
for f in sorted(glob.glob(R+'faces3/*/*-hi.glb')):
    g=G(f); L={c:round(max(v[0][-1] for v in g.clip(c).values()),4) for c in g.names()}; r=g.rest(); print('\n'+f[len(R):],len(g.j),'bones',L)
    for k,h in ref.items():
        s=h.rest(); same=set(r)==set(s); print('  vs',k,'| bones same',same,'parents',g.parents()==h.parents(),'| rest joint max off cm','%.3f'%max(np.linalg.norm(g.rw[b][:3,3]-h.rw[b][:3,3])*100 for b in r if b in s),'|',{c:cmp(g,h,c) for c in ('Walk','Run','Idle','Jump','Carry')})
