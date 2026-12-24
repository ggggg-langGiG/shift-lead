"""Softer cheeks: the cheekbone lower and rounder, the middle of the cheek fuller, one slope down to the jaw. Eyes, nose, mouth, ears and neck stay out of it."""
from skin import *
def region(P):
    """0..1: where the cheeks may change"""
    x,y,z=np.abs(P[...,0]),P[...,1],P[...,2]; R=np.sqrt((x-3.2)**2+y*y+(z-6.85)**2); return ss(2.75,3.9,x)*ss(2.1,3.3,R)*ss(.3,2.6,z)*ss(-12.5,-9.5,y)*ss(1.2,-1.,y)
def cheeks(H,Q,bone,full,it,nrm):
    """bone, full: (middle, reach, move) of the cheekbone and the mid cheek; it: rounds of smoothing. Returns the new points and how far normals should be evened out"""
    w=region(Q)*H.skin; A=Q
    for m in (bone,full): A=push(A,*m)
    A=Q+(A-Q)*w[:,None]; t=H.weld[H.F[H.skin[H.F[:,0]]]]; m=H.weld.max()+1; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e=np.unique(np.concatenate([e,e[:,::-1]]),axis=0); d=np.maximum(np.bincount(e[:,0],minlength=m),1)[:,None]; c=np.maximum(np.bincount(H.weld,minlength=m),1)[:,None]
    def av(V): o=np.zeros((m,3)); np.add.at(o,H.weld,V); return o/c
    def step(W): o=np.zeros((m,3)); np.add.at(o,e[:,0],W[e[:,1]]); return o/d
    V=av(A); k=av(np.repeat(w[:,None],3,1))
    for _ in range(it): V=V+.5*k*(step(V)-V); V=V-.40*k*(step(V)-V)*1.02      # Taubin: rounds the edges without shrinking the cheek
    A=np.where(w[:,None]>0,V[H.weld],Q)
    def normals(M):
        N=av(M); G=N.copy()
        for _ in range(6): G=norm(G+step(G))
        return norm(M+(G[H.weld]-M)*(nrm*w)[:,None])
    return A,normals
def calmrelief(n,Y,amt,s=22):
    """the broad slopes in the normal picture that draw the edge of the cheekbone; pores and fine relief stay"""
    w=region(Y)*amt; low=blur(n[...,:3],s)*2-1; v=n[...,:3]*2-1; v[...,:2]-=low[...,:2]*w[...,None]; return norm(v)*.5+.5
