"""Extra pieces: a finely divided shell over the scalp that lifts the hair off the skin, and writing extra points into the glb."""
from skin import *; import subprocess
def pn(P,N,f,n):
    """points of a curved triangle over f (k,3) at an n x n grid"""
    b=[(i/n,j/n) for i in range(n+1) for j in range(n+1-i)]; B=np.array([(1-u-v,u,v) for u,v in b]); idx={(i,j):q for q,(i,j) in enumerate([(i,j) for i in range(n+1) for j in range(n+1-i)])}; tr=[]
    for i in range(n):
        for j in range(n-i):
            tr.append((idx[i,j],idx[i+1,j],idx[i,j+1])); 
            if j<n-i-1: tr.append((idx[i+1,j],idx[i+1,j+1],idx[i,j+1]))
    p=P[f]; q=N[f]; e=lambda i,j: (2*p[:,i]+p[:,j]-((p[:,j]-p[:,i])*q[:,i]).sum(1,keepdims=True)*q[:,i])/3
    b210,b120,b021,b012,b102,b201=e(0,1),e(1,0),e(1,2),e(2,1),e(2,0),e(0,2); E=(b210+b120+b021+b012+b102+b201)/6; V=p.mean(1); b111=E+(E-V)/2
    w,u,v=[B[:,i][None,:,None] for i in range(3)]; X=lambda a: a[:,None]
    S=X(p[:,0])*w**3+X(p[:,1])*u**3+X(p[:,2])*v**3+3*(X(b210)*w*w*u+X(b120)*w*u*u+X(b021)*u*u*v+X(b012)*u*v*v+X(b102)*v*v*w+X(b201)*w*w*v)+6*X(b111)*w*u*v
    return S,norm(np.einsum('bk,fkc->fbc',B,q)),B,np.array(tr)
def shell(H,P,N,pick,n):
    """pick: which triangles. Returns points, normals, uv, triangles; points at the same place are one unless their uv differ"""
    f=H.F[pick]; S,M,B,tr=pn(P,N,f,n); uv=np.einsum('bk,fkc->fbc',B,H.uv[f]); k=len(B); F=(tr[None]+np.arange(len(f))[:,None,None]*k).reshape(-1,3); S,M,uv=S.reshape(-1,3),M.reshape(-1,3),uv.reshape(-1,2)
    _,i,inv=np.unique(np.round(np.c_[S*200,uv*4e4]).astype(int),axis=0,return_index=True,return_inverse=True); return S[i],M[i],uv[i],inv.ravel()[F]
def smooth(P,F,V,it):
    _,g=np.unique(np.round(P*200).astype(int),axis=0,return_inverse=True); g=g.ravel(); t=g[F]; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); m=g.max()+1; W=np.zeros((m,V.shape[1])); c=np.bincount(g,minlength=m); np.add.at(W,g,V); W/=c[:,None]; d=np.maximum(np.bincount(e[:,0],minlength=m),1)
    for _ in range(it): A=np.zeros_like(W); np.add.at(A,e[:,0],W[e[:,1]]); W=.5*W+.5*A/d[:,None]
    return W[g]
def normals(P,F):
    _,g=np.unique(np.round(P*200).astype(int),axis=0,return_inverse=True); g=g.ravel(); n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); o=np.zeros((g.max()+1,3)); [np.add.at(o,g[F[:,i]],n) for i in range(3)]; return norm(o)[g]
def addview(g,data,target=None):
    g.views.append(data); v=dict(buffer=0,byteOffset=0,byteLength=len(data)); 
    if target: v['target']=target
    g.j['bufferViews'].append(v); return len(g.views)-1
def addacc(g,a,kind,ct,t,target=None,mm=False):
    a=np.asarray(a,t); d=dict(bufferView=addview(g,a.tobytes(),target),componentType=ct,count=len(a),type=kind)
    if mm: d.update(min=[float(x) for x in a.min(0)],max=[float(x) for x in a.max(0)])
    g.j['accessors'].append(d); return len(g.j['accessors'])-1
def addgeo(g,k,parts,mat):
    """parts: (points in head units, normals, uv, triangles). Weight 1 on the Head bone. A new primitive; nothing that was there changes."""
    P=np.concatenate([p[0] for p in parts]); N=np.concatenate([p[1] for p in parts]); U=np.concatenate([p[2] for p in parts]); o=np.cumsum([0]+[len(p[0]) for p in parts]); F=np.concatenate([p[3]+o[i] for i,p in enumerate(parts)]); nm=[g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']]; J=np.zeros((len(P),4),'u1'); J[:,0]=nm.index('Head'); W=np.zeros((len(P),4)); W[:,0]=1
    big=len(P)>65535; at=dict(POSITION=addacc(g,(P+[0,167,1.3])*k/100,'VEC3',5126,'<f4',34962,True),NORMAL=addacc(g,norm(N),'VEC3',5126,'<f4',34962),TEXCOORD_0=addacc(g,U,'VEC2',5126,'<f4',34962),JOINTS_0=addacc(g,J,'VEC4',5121,'u1',34962),WEIGHTS_0=addacc(g,W,'VEC4',5126,'<f4',34962)); ix=addacc(g,F.reshape(-1,1),'SCALAR',5125 if big else 5123,'<u4' if big else '<u2',34963)
    g.j['meshes'][0]['primitives'].append(dict(attributes=at,indices=ix,material=mat)); return len(F)
def addimg(g,name,data,mime): 
    g.j['images'].append(dict(bufferView=addview(g,data),mimeType=mime,name=name)); g.j['textures'].append(dict(sampler=0,source=len(g.j['images'])-1)); return len(g.j['textures'])-1
def shellhair(H,HAIR,thickf,n,lo=.02):
    d=HAIR.dens(H.Q); 
    f=H.F; pick=H.skin[f[:,0]]&~H.ear[f].any(1)&(d[f].max(1)>lo)&(HAIR.f(H.Q)[0][f].max(1)>-3); P,N,uv,F=shell(H,H.Q,H.M,pick,n); d=HAIR.dens(P); t=thickf(P,d); Z=P+N*t[:,None]; keepf=t[F].max(1)>-.02; F=F[keepf]; u,i=np.unique(F,return_inverse=True); Z,uv,N0,t=Z[u],uv[u],N[u],t[u]; F=i.reshape(-1,3); M=normals(Z,F); w=ss(0,.12,t)[:,None]; return Z,norm(M*w+N0*(1-w)),uv,F
def write(H,out,who,c,n,k,extra,body=None):
    g=Glb(os.path.join(F2,'crew-hi.glb')); q=g.prims['CrewHead']; A=q['attributes']; mv=np.abs(H.Q-H.P).max(1)>1e-7; mn=np.abs(H.M-H.N).max(1)>1e-6; o,no_=g.acc(A['POSITION']),g.acc(A['NORMAL']); g.setacc(A['POSITION'],np.where(mv[:,None],(H.Q+[0,167,1.3])*H.k/100,o)); g.setacc(A['NORMAL'],np.where(mn[:,None],H.M,no_))
    for nm,v in (('color',c),('normal',n),('orm',k)): png(f'{out}/{who}-head-{nm}.png',v if nm=='color' else v[...,:3]); s=half(v); g.setimg(f'crew-head-{nm}',png(None,s) if nm=='color' else jpg(s),'image/png' if nm=='color' else 'image/jpeg')
    tri=0
    for parts,mat in extra(g): tri+=addgeo(g,H.k,parts,mat)
    if body: body(g)
    if who!='crew':
        for i in g.j['images']: i['name']=i['name'].replace('crew',who)
        for m_ in g.j['materials']: m_['name']=m_['name'].replace('Crew',who.capitalize())
    raw=out+'/_raw.glb'; g.save(raw); py=os.path.join(sys.prefix,'bin','python.exe'); W2=os.path.join(HERE,'..','..','walk2'); r=subprocess.run([py,W2+'/put_clips.py',raw,W2+'/crew-walkrun.json',f'{out}/{who}-hi.glb'],capture_output=True,text=True); print(r.stdout,r.stderr); os.remove(raw); print('EXTRA triangles',tri)
