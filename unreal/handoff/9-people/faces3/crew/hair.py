"""Longer hair from cut-out cards that lie along a flow over the scalp, and the matching painted hair under them."""
from cap import *; from mathutils.bvhtree import BVHTree; from mathutils import Vector
class Flow:
    """the scalp as one smooth surface: nearest place, normal and picture place"""
    def __init__(s,H,n=2):
        pick=H.skin[H.F[:,0]]&~H.ear[H.F].any(1)&(H.Q[H.F][...,1].max(1)>-13); s.P,s.N,s.uv,s.F=shell(H,H.Q,H.M,pick,n); s.t=BVHTree.FromPolygons([Vector(p) for p in s.P],[tuple(map(int,f)) for f in s.F]); t=s.P[s.F]; s.A=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    def near(s,q):
        L=np.empty((len(q),3)); I=np.empty(len(q),int)
        for i,p in enumerate(q): l,_,k,_=s.t.find_nearest(Vector(p)); L[i]=l; I[i]=k
        f=s.F[I]; a,b,c=s.P[f[:,0]],s.P[f[:,1]],s.P[f[:,2]]; v0,v1,v2=b-a,c-a,L-a; d00,d01,d11,d20,d21=[(x*y).sum(1) for x,y in ((v0,v0),(v0,v1),(v1,v1),(v2,v0),(v2,v1))]; D=np.maximum(d00*d11-d01*d01,1e-12); v=(d11*d20-d01*d21)/D; w=(d00*d21-d01*d20)/D; B=np.stack([1-v-w,v,w],1)[...,None]; return L,norm((s.N[f]*B).sum(1)),(s.uv[f]*B).sum(1)
    def seeds(s,n,chance,r):
        C=s.P[s.F].mean(1); w=s.A*chance(C); i=r.choice(len(w),n,p=w/w.sum()); b=r.dirichlet((1,1,1),n)[...,None]; return (s.P[s.F[i]]*b).sum(1)
    def march(s,p,dirf,L,k,r,stray=.12,stop=None):
        """k+1 places on the scalp along the flow, their normals and picture places"""
        out=[]; j=r.normal(size=(len(p),3))*stray; q=p.copy(); alive=np.ones(len(p),bool); got=np.zeros(len(p)); 
        for i in range(k+1):
            l,n,u=s.near(q); 
            if stop is not None: alive&=(stop(l)|(i<1))
            out.append((l,n,u,alive.copy())); d=dirf(l)+j; d=norm(d-(d*n).sum(1,keepdims=True)*n); q=l+d*(L/k)[:,None]*alive[:,None]; 
        return [np.stack([o[i] for o in out],1) for i in range(4)]
def paintflow(fl,X,c,k,h,seeds,dirf,L,cols,seed,w=.8,al=.9,kk=7,grey=None):
    al=np.broadcast_to(al,len(seeds))
    r=np.random.default_rng(seed); p,n,u,_=fl.march(seeds,dirf,L,kk,r,.10); px=u*T; d=np.linalg.norm(np.diff(px,axis=1),axis=2); bad=(d>60).any(1); px=px[~bad]; m=len(px); A,I=strokes(px,np.full(m,w),np.full(m,.35),r.uniform(.6,1,m)*al[~bad]); cc=np.array(cols)[r.integers(len(cols),size=m)]*r.uniform(.7,1.3,(m,1)); cc=cc if grey is None else np.where(np.isfinite(grey[~bad][:,:1]),grey[~bad],cc); c[...,:3]=mix(c[...,:3],cc[I],A); lv=r.uniform(0,1,m); h+=A*(.006+.016*lv[I]); k[...,1]=k[...,1]*(1-A)+.97*A; return A
def curls(name=None,W=512,seed=8):
    """a repeating picture of tight little curls: small rings and hooks on nothing"""
    r=np.random.default_rng(seed); m=2300; t=np.linspace(0,1,12); a0=r.uniform(0,6.28,m); sp=r.uniform(3.5,6.0,m)*r.choice([-1,1],m); R=r.uniform(3.5,7.5,m); o=r.uniform(0,W,(m,2)); a=a0[:,None]+sp[:,None]*t; p=np.stack([o[:,:1]+R[:,None]*np.cos(a)*(1-.35*t),o[:,1:]+R[:,None]*np.sin(a)*(1-.35*t)],2); q=np.concatenate([p+np.array([i*W,j*W]) for i in (0,1) for j in (0,1)])-np.array([W/2,W/2])
    A,I=strokes(q,np.full(4*m,1.3),np.full(4*m,.9),shape=(W,W)); A=np.roll(A,(W//2,W//2),(0,1)); I=np.roll(I,(W//2,W//2),(0,1))%m; lv=r.uniform(.45,1.5,m)[I]; return A,lv
def atlas(out,name,cols,grey,seed=4,W=1024,nx=8,ny=2,num=64):
    """tufts, root at the top: row 0 full, row 1 thin; the last three of a row carry the grey hairs"""
    r=np.random.default_rng(seed); cw,ch=W//nx,W//ny; C=np.zeros((W,W,4)); HH=np.zeros((W,W)); C[...,:3]=np.mean(cols,0)*.8
    for j in range(ny):
        for i in range(nx):
            m=int(num*(1,.55)[j]); t=np.linspace(0,1,10); x0=r.uniform(.12,.88,m); g=r.uniform(.2,.8,4)[r.integers(4,size=m)]; pull=r.uniform(.05,.55,m); end=r.uniform(.45,.99,m)*(1-.25*np.abs(x0-.5)); wave=r.normal(size=m)*.05
            x=x0[:,None]+(g-x0)[:,None]*pull[:,None]*t**1.6+wave[:,None]*np.sin(t*np.pi*1.5); y=.004+end[:,None]*t; p=np.stack([np.clip(x,.03,.97)*cw,y*ch],2); o=np.argsort(r.uniform(size=m)); A,I=strokes(p,r.uniform(1.3,2.2,m),np.full(m,.5),shape=(ch,cw)); cc=np.array(cols)[r.integers(len(cols),size=m)]*r.uniform(.65,1.45,(m,1)); gm=r.uniform(size=m)<(grey if i>=nx-3 else grey*.12); cc[gm]=np.array([.21,.20,.19])*r.uniform(.8,1.3,(gm.sum(),1)); b=np.s_[j*ch:(j+1)*ch,i*cw:(i+1)*cw]; yy=np.linspace(0,1,ch)[:,None]; col=cc[I]*(.55+.45*ss(0,.35,yy))[...,None]; q=(A>.02)[...,None]; C[b][...,:3]=np.where(q,col,C[b][...,:3]); C[b][...,3]=np.clip(A*1.35,0,1); lv=r.uniform(.3,1,m); HH[b]=A*lv[I]
    q=(C[...,3:]>.05).astype(float); f=blur(C[...,:3]*q,5)/np.maximum(blur(q,5),1e-3); f=np.where(blur(q,5)>.004,f,np.mean(cols,0)); C[...,:3]=np.where(q>0,C[...,:3],f)
    gx,gy=np.gradient(HH,axis=1),np.gradient(HH,axis=0); N=norm(np.stack([-gx*1.6,gy*.5,np.ones_like(gx)],2))*.5+.5; R=np.stack([.55+.45*ss(0,.4,(np.mgrid[0:W,0:W][0]%ch)/ch),.88+.10*(1-HH),np.zeros((W,W))],2)
    for nm,a in (('color',C),('normal',N),('orm',R)): png(f'{out}/{name}-{nm}.png',a)
    return C,N,R
def cards(fl,p0,dirf,L,thick,layer,width,k,var,r,roll=.24,stop=None,rise=.35,nx=8,ny=2,dip=.42):
    """flat strips that leave the scalp, reach their layer of the hair and bend back to it at the tip"""
    P,N,U,al=fl.march(p0,dirf,L,k,r,.13,stop); q=al.sum(1)-1; go=(q>0)&(L*q/k>.35); p0,L,layer,width,var=p0[go],(L*q/k)[go],layer[go],width[go],var[go]; P,N,U,al=fl.march(p0,dirf,L,k,r,.08); ok=al[:,1]; P,N,al=P[ok],N[ok],al[ok]; layer,width,var=layer[ok],width[ok],var[ok]; m=len(P); t=np.linspace(0,1,k+1)[None,:]; th=np.stack([thick(P[:,i]) for i in range(k+1)],1); off=th*layer[:,None]*ss(-.05,rise,t)*(1-dip*t**2)+.03; Z=P+N*off[...,None]
    d=np.gradient(Z,axis=1); d=norm(d); w=norm(np.cross(N,d)); a=(r.normal(size=m)*roll)[:,None,None]; w=norm(w*np.cos(a)+N*np.sin(a)); nn=norm(np.cross(d,w)); nn=nn*np.sign((nn*N).sum(2,keepdims=True)+1e-9); wt=(width[:,None]*(1-.35*t**2)*ss(-.35,.15,t))[...,None]*.5
    A,Bb=Z-w*wt,Z+w*wt; V=np.stack([A,Bb],2).reshape(-1,3); side=np.stack([-w,w],2).reshape(-1,3); M=norm(np.repeat((N*.8+nn*.35).reshape(-1,3),2,0)+.28*side); cx=(var%nx)[:,None]/nx; cy=(var//nx)[:,None]/ny; v=cy+(.004+.985*t)/ny; uv=np.stack([np.stack([np.broadcast_to(cx+.03/nx,v.shape),v],2),np.stack([np.broadcast_to(cx+.97/nx,v.shape),v],2)],2).reshape(-1,2); b=np.arange(m)[:,None]*(2*(k+1))+np.arange(k)[None]*2; F=np.stack([b,b+1,b+2,b+1,b+3,b+2],2).reshape(-1,3); t_=V[F]; g=(np.cross(t_[:,1]-t_[:,0],t_[:,2]-t_[:,0])*M[F].mean(1)).sum(1)<0; F[g]=F[g][:,::-1]; return V,M,uv,F
def hairmat(g,out,who,mats):
    t=[]
    for nm,mime in (('color','image/png'),('normal','image/jpeg'),('orm','image/jpeg')): a=mats[nm]; t.append(addimg(g,f'{who}-hair-{nm}',png(None,a) if nm=='color' else jpg(a,92),mime))
    g.j['materials'].append(dict(name='Crew'+'Hair',alphaMode='MASK',alphaCutoff=.42,doubleSided=True,normalTexture=dict(index=t[1]),pbrMetallicRoughness=dict(baseColorTexture=dict(index=t[0]),metallicRoughnessTexture=dict(index=t[2])))); return len(g.j['materials'])-1
# ---- lashes: small curved strips that start at the very edge of the lids; picture in the free corner of the head picture
LASH=dict(up=(1624,884,2032,1076),lo=(1624,1100,2032,1190))
def lidedge(H,xs,up):
    f=H.F[H.skin[H.F[:,0]]]; t=BVHTree.FromPolygons([Vector(p) for p in H.Q],[tuple(map(int,q)) for q in f]); out={}
    for sg in (1,-1):
        pts=[]
        for x in xs:
            best=None
            for a in (np.arange(40,-6,-.25) if up else np.arange(-46,6,.25)):
                r=np.radians(a); d=Vector((0,np.sin(r),np.cos(r))); o=Vector((sg*(3.2+x),0,6.85)); l,_,_,_=t.ray_cast(o+d*2.6,-d,1.6)
                if l is None: 
                    if best is not None: break
                    continue
                l=np.array(l); R=np.hypot(l[1],l[2]-6.85)
                if np.hypot(R,x)<1.42 and abs(x)<1.2: break
                best=l
            pts.append(best if best is not None else [np.nan]*3)
        p=np.array(pts,float); g=np.isfinite(p[:,0]); out[sg]=np.stack([np.interp(xs,np.array(xs)[g],p[g,i]) for i in range(3)],1)
    m=np.array([-1,1,1]); a,b=out[1].copy(),out[-1]*m; far=np.abs(a-b).max(1)>.10; low=(a[:,1]<b[:,1])==up; best=np.where(low[:,None],a,b)      # where the two eyes disagree a look slipped past the edge: take the one nearer the opening
    for sg in (1,-1): p=np.where(far[:,None],best,(a if sg>0 else b)); q=p.copy(); q[1:-1]=(p[:-2]+2*p[1:-1]+p[2:])/4; q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4; out[sg]=q*(1 if sg>0 else m)
    return out
def lashstrips(H,c,n,k,up=.72,lo=.26,num=95,numlo=46,w=2.1,col=(.02,.016,.014),seed=1,clump=.5,lift=52,x0=-.95,x1=1.42,out=0.,fan=.42):
    r=np.random.default_rng(seed); b=np.s_[int(.214*T):int(.418*T),int(.775*T):T]; c[b][...,3]=0; c[b][...,:3]=col; parts=[]
    for key,cnt,L0 in (('up',num,up),('lo',numlo,lo)):
        if not cnt: continue
        a,b0,a1,b1=LASH[key]; W,Hh=a1-a,b1-b0; u=np.sort(r.uniform(.01,.99,cnt)); g=np.round(u*cnt/3.5)/cnt*3.5; t=np.linspace(0,1,8); ln=Hh*.95*r.uniform(.62,1,cnt)*(.62+.38*np.sin(np.pi*np.clip(u*.8+.05,0,1))); p=np.stack([np.clip((u*W)[:,None]+((g-u)*W*clump)[:,None]*t+r.normal(size=cnt)[:,None]*6*t**1.5,2,W-3),(ln[:,None]*t)],2); A,_=strokes(p,np.full(cnt,w if key=='up' else w*.62),np.full(cnt,.6),shape=(Hh,W)); q=np.s_[b0-6:b1+6,a-6:a1+6]; c[q][...,3]=0; c[q][...,:3]=col; c[b0:b1,a:a1,3]=np.clip(A*1.5,0,1); n[q][...,:3]=(.5,.5,1); k[q][...,:3]=(1,.9,0)
        xs=np.linspace(x0 if key=='up' else x0+.25,x1,19); ed=lidedge(H,xs,key=='up'); m=4; v=np.linspace(0,1,m+1); s_=1 if key=='up' else -1; an=np.radians(np.linspace(-14,lift,m)) if key=='up' else np.radians(np.linspace(-20,-42,m)); st=np.stack([np.cos(an),np.sin(an)],1)/m
        for sg in (1,-1):
            root=ed[sg]; L=L0*(.55+.45*ss(x0,-.1,xs))*(1-out*ss(.3,1.3,xs)); fn=fan*xs/1.3; P=np.zeros((len(xs),m+1,3)); P[:,0]=root+np.array([0,.0,-.015])
            for i in range(m): P[:,i+1]=P[:,i]+np.stack([sg*fn*L/m,st[i,1]*L,st[i,0]*L],1)
            uv=np.stack(np.meshgrid(a+(xs-xs[0])/(xs[-1]-xs[0])*W,b0+v*Hh*.985+.5,indexing='ij'),2)/T; i,j=np.meshgrid(np.arange(len(xs)-1),np.arange(m),indexing='ij'); o=(i*(m+1)+j).ravel(); F=np.concatenate([np.stack([o,o+m+1,o+1],1),np.stack([o+1,o+m+1,o+m+2],1)]); V=P.reshape(-1,3); N=np.tile(norm(np.array([[0,.25*s_,.97]])),(len(V),1)); z=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])@N[0]; F[z<0]=F[z<0][:,::-1]; parts.append((V,N,uv.reshape(-1,2),F))
    return parts
