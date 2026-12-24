"""The coworker's hands: backs in the colour of his face, palms lighter. Which side is which comes from the mesh."""
from skin import *
def bake(F,uv,val,S):
    """a value per point -> picture"""
    o=np.full((S,S),np.nan)
    for f in F:
        a,b,c=uv[f]*S-.5; x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int); x,y=np.meshgrid(np.arange(max(x0,0),min(x1+1,S)),np.arange(max(y0,0),min(y1+1,S))); d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d)<1e-9: continue
        u=((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/d; v=((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/d; m=(u>-.06)&(v>-.06)&(u+v<1.06); o[y[m],x[m]]=(val[f[0]]*(1-u-v)+val[f[1]]*u+val[f[2]]*v)[m]
    return o
def hands(G,tone,palm):
    g=Glb(os.path.join(F2,'crew-hi.glb')); q=g.prims['CrewBody']; A=q['attributes']; P,N,uv,J,W=[g.acc(A[k]) for k in ('POSITION','NORMAL','TEXCOORD_0','JOINTS_0','WEIGHTS_0')]; F=g.acc(q['indices']).reshape(-1,3).astype(int); nm=[g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']]
    hv=(W*np.array(['Hand' in n or 'ForeArm' in n for n in nm])[J]).sum(1)>.5; S=G.shape[0]; low=(uv[:,0]>.775)&(uv[:,1]>.745); top=(uv[:,0]>.68)&(uv[:,1]<.385); b=np.zeros(len(P)); 
    for sd in (1,-1):
        s=hv&(P[:,0]*sd>0); d=norm(N[s&low].mean(0)); b[s]=N[s]@d
    b=ss(-.75,.05,b); b[low]=1.; pick=hv[F].all(1)&(low|top)[F].all(1); B=bake(F[pick],uv,b,S); ok=np.isfinite(B)[...,None].astype('f'); B=np.nan_to_num(B)[...,None]; w=blur(ok,6); B=np.where(ok>0,B,blur(B*ok,6)/np.maximum(w,1e-4))[...,0]; y,x=np.mgrid[0:S,0:S]/S
    skin=ss(1.12,1.28,G[...,0]/np.maximum(G[...,2],.01))*ss(.10,.17,G[...,0])*(w[...,0]>.02); skin=blur(skin[...,None],1.); l=lum(G); far=blur((l*skin[...,0])[...,None],9)[...,0]/np.maximum(blur(skin,9)[...,0],1e-3); det=np.clip(l/np.maximum(far,.05),.6,1.35)**1.1; t=mix(np.ones(G.shape[:2]+(3,))*np.array(palm),np.array(tone),B); O=G.copy(); O[...,:3]=mix(G[...,:3],np.clip(t*det[...,None]*(1+.025*noise(14,301)+.015*noise(4,302))[...,None],0,1),skin); return O
