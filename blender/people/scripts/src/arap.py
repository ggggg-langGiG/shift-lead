"""Flattening of a chart: start from a simple projection, then as-rigid-as-possible steps (local turn, global solve)."""
import numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
def arap(v, f, uv, it=40):
    n = len(v); P = v[f]; e1 = P[:,1]-P[:,0]; X = e1/np.linalg.norm(e1,axis=1,keepdims=True).clip(1e-9); N = np.cross(e1, P[:,2]-P[:,0]); N /= np.linalg.norm(N,axis=1,keepdims=True).clip(1e-12); Y = np.cross(N, X)
    q = np.stack([np.stack([((P[:,i]-P[:,0])*X).sum(1), ((P[:,i]-P[:,0])*Y).sum(1)], 1) for i in range(3)], 1)      # each triangle laid flat
    W = np.zeros((len(f),3)); E = []
    for i in range(3):
        a, b, c = (i+1)%3, (i+2)%3, i; u, w = q[:,a]-q[:,c], q[:,b]-q[:,c]; W[:,i] = np.clip((u*w).sum(1)/np.abs(u[:,0]*w[:,1]-u[:,1]*w[:,0]).clip(1e-6), .08, 8)*.5; E.append((a, b))
    I, J, D = [], [], []
    for i, (a, b) in enumerate(E):
        for s, t, k in ((a,a,1),(b,b,1),(a,b,-1),(b,a,-1)): I.append(f[:,s]); J.append(f[:,t]); D.append(k*W[:,i])
    L = sp.coo_matrix((np.concatenate(D), (np.concatenate(I), np.concatenate(J))), shape=(n,n)).tocsc()+sp.identity(n)*1e-8; S = splu(L.tocsc()); uv = uv.copy()
    for _ in range(it):
        C = np.zeros((len(f),2,2))
        for i, (a, b) in enumerate(E): C += W[:,i,None,None]*(uv[f[:,a]]-uv[f[:,b]])[:,:,None]*(q[:,a]-q[:,b])[:,None,:]
        U, _s, V = np.linalg.svd(C); d = np.linalg.det(U@V); U[:,:,1] *= d[:,None]; R = U@V; r = np.zeros((n,2))
        for i, (a, b) in enumerate(E): t = W[:,i,None]*np.einsum('nij,nj->ni', R, q[:,a]-q[:,b]); np.add.at(r, f[:,a], t); np.add.at(r, f[:,b], -t)
        uv = S.solve(r+uv*1e-8)
    a = uv[f]; A = (a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); return uv, float((A < 0).mean())
def start(lab, q):
    """head-local cm -> first guess per chart"""
    x, y, z = q.T
    if lab == 0: t = np.arctan2(x, z-1.0); return np.c_[t*8.5, y-.35*np.maximum(-y-9, 0)*0]
    if lab in (2, 3): s = 1 if lab == 2 else -1; return np.c_[-z*s, y]
    if lab in (4, 5): c = -2.2; t = np.arctan2(x, z-c) if lab == 4 else np.arctan2(-x, c-z); return np.c_[t*6, y]
    d = q-np.array([0,1.,0]); d = d/np.linalg.norm(d,axis=1,keepdims=True); c = np.array([0,.55,-.835]); u = np.array([-1.,0,0]); w = np.cross(c, u); a = np.arccos(np.clip(d@c,-1,1)); k = np.arctan2(d@w, d@u); return np.c_[np.cos(k), np.sin(k)]*(a*9.5)[:,None]
