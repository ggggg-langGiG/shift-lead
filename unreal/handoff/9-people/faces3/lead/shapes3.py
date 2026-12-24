"""The polish on top of the faces2 shapes: lids, mouth. Every man has his own numbers."""
from shapes2 import *
C=np.array([3.2,0,6.85])
def lidskin(P,thick,mar,w=1.75):
    """thicker lids: the skin next to the opening stands further off the eyeball (cm), upper lid most"""
    d=P-C; d[:,0]=np.abs(P[:,0])-3.2; R=np.linalg.norm(d,axis=1)+1e-9; a=np.degrees(np.arctan2(d[:,1],d[:,2])); f=np.clip(1-(d[:,0]/w)**2,0,1)*ss(2.5,1.75,R)*ss(1.47,1.58,R)*ss(0,.5,d[:,2])
    g=f*(thick*ss(4,14,a)*ss(60,28,a)+mar*ss(-6,-14,a)*ss(-45,-24,a)); D=d/R[:,None]; D[:,0]*=np.sign(P[:,0]); return P+D*g[:,None]
def droop(P,deg):
    """outer half of the upper lid a little lower than the inner half (older, heavier eye)"""
    X=np.abs(P[:,0])-3.2; y,z=P[:,1],P[:,2]-6.85; R=np.sqrt(X*X+y*y+z*z); a=np.degrees(np.arctan2(y,z)); t=np.radians(-deg*np.exp(-((X-.75)/.65)**2)*ss(3.0,1.9,R)*ss(-.2,.6,z)*ss(-3,8,a)*ss(62,20,a)); c,s=np.cos(t),np.sin(t); return np.stack([P[:,0],y*c+z*s,z*c-y*s+6.85],1)
def skull(P):
    """the bought head has the volume of a thick cap of hair built in: sides and back of the skull in, so that the real hair has room"""
    x,y,z=P.T; X=np.abs(x); a=ss(-3.6,2.6,y)*ss(12.,7.5,y)*ss(6.2,1.5,z)*ss(1.5,6.5,X); b=ss(-3.5,2.,y)*ss(12.5,8.,y)*ss(-3.,-9.,z)
    return np.stack([x-np.sign(x)*.72*a,y,z+.95*b],1)
def cheeks(P):
    """the cheekbone less proud and its fullest place lower, the hollow between it and the jaw filled, so the three run into each other: in or out from the middle axis by height. Lids, nose, mouth, chin and ear stay"""
    x,y,z=P.T; a=np.degrees(np.arctan2(np.abs(x),z)); t=np.arange(-13,0,.05); v=np.interp(t,CHEEK[0],CHEEK[1]); k=np.exp(-.5*(np.arange(-40,41)*.05/.55)**2); v=np.convolve(np.pad(v,40,mode='edge'),k/k.sum(),'valid')
    g=np.interp(y,t,v); g=g*ss(17,34,a)*np.where(g>0,ss(104,48,a),ss(80,40,a))*ss(-1.35,-2.6,y); r=np.maximum(np.hypot(x,z),1e-6); return P+np.stack([x/r*g,-.30*np.exp(-((y+3.2)/1.1)**2)*ss(24,38,a)*ss(80,62,a)*ss(-1.35,-2.6,y),z/r*g],1)
CHEEK=([-10.6,-9.4,-8.4,-7.4,-6.5,-5.6,-4.6,-3.6,-2.7,-1.6],[0,.08,.26,.42,.38,.17,-.08,-.24,-.19,0])
def lead3(P):
    P=lead(P); P=lid(P,-1.2,.2); P=lidskin(P,.075,.03)
    P=push(P,(2.55,-6.55,9.0),(.95,.85,1.6),(.02,-.155,.40))            # corners level, and less far back: else they dip when seen from below
    P=push(P,(0,-6.75,10.6),(1.3,.6,1.6),(0,-.07,0))
    P=push(P,(3.3,-5.3,8.4),(1.0,1.3,1.8),(0,-.05,-.10))              # the fold of the half-smile flatter
    P=cheeks(P)
    return skull(P)
def driver3(P):
    P=driver(P); P=lid(P,-1.6,-.4); P=droop(P,1.6); P=lidskin(P,.10,.045); return P
def unturn(H):
    """a sliver the cheek change turned over: its three corners move together by their mean"""
    f=H.F[H.skin[H.F[:,0]]]; c=lambda P: np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]])
    for _ in range(5):
        b=np.where((c(H.P)*c(H.Q)).sum(1)<0)[0]
        if not len(b): break
        for i in b:
            m=np.mean([H.Q[j]-H.P[j] for j in f[i]],0)
            for j in f[i]: g=H.weld==H.weld[j]; H.Q[g]=H.P[g]+m
    print('turned over left',len(b))
def cheekskin(H,n=5):
    """the coarse facets of the mesh between eye, ear and jaw: light rolls over them evenly"""
    x,y,z=H.P.T; a=np.degrees(np.arctan2(np.abs(x),z)); m=.75*ss(22,36,a)*ss(98,82,a)*ss(-1.5,-2.6,y)*ss(-10.5,-8.5,y); m=np.maximum(m,.6*ss(44,52,a)*ss(90,76,a)*ss(2.2,.8,y)*ss(-4,-2,y))*H.skin
    from mathutils.kdtree import KDTree
    K=KDTree(len(H.P)); [K.insert(p,i) for i,p in enumerate(H.P)]; K.balance(); w=np.array([min(j for _,j,_d in K.find_range(p,.10) if H.skin[j]==H.skin[i]) for i,p in enumerate(H.P)])      # points that nearly touch count as one
    while (w[w]!=w).any(): w=w[w]
    k=w.max()+1; F=w[H.F[H.skin[H.F[:,0]]]]; e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=np.r_[e,e[:,::-1]]; e=np.unique(e,axis=0); N=np.zeros((k,3)); np.add.at(N,w,H.M*H.skin[:,None]); c=np.bincount(w,H.skin.astype(float),k); bad=np.linalg.norm(N,axis=1)<.85*c; G=np.zeros((k,3)); f0=H.F[H.skin[H.F[:,0]]]; fn=np.cross(H.Q[f0[:,1]]-H.Q[f0[:,0]],H.Q[f0[:,2]]-H.Q[f0[:,0]]); [np.add.at(G,w[f0[:,i]],fn) for i in range(3)]; N[bad]=G[bad]      # slivers with normals against each other: from the faces round them
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); M=np.zeros(k); np.maximum.at(M,w,m)
    for _ in range(n):
        S=N.copy(); np.add.at(S,e[:,0],N[e[:,1]]); S/=np.maximum(np.linalg.norm(S,axis=1,keepdims=True),1e-9); N=N*(1-M[:,None])+S*M[:,None]; N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    g=m>1e-3; H.M=np.where(g[:,None],N[w],H.M); H.moved=H.moved|g
SHAPE=dict(lead=lead3,driver=driver3)
