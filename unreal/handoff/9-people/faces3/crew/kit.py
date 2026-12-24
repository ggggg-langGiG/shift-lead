"""Tools for the faces3 round, on top of lib.py (faces2). Head units: cm of the un-scaled head, x = their left, y = up from the middle of the eyes, z = forward."""
from lib import *
F2=os.path.join(HERE,'..','..','faces2'); T=2048; UP=np.array([.299,.587,.114]); EYE=np.array([3.2,0,6.85])
def norm(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def lum(c): return c[...,:3]@UP
def noise(s,seed,T=T):
    f=max(1,int(s/3)); n=np.random.default_rng(seed).normal(size=(T//f+2,)*2+(1,)).astype('f'); n=blur(n,max(.6,s/f)); n=(n-n.mean())/n.std(); return (sample(n,*np.meshgrid(np.arange(T)/f,np.arange(T)/f)) if f>1 else n[:T,:T])[...,0]
class Man(Head):
    """the crew head as it was in faces2 (P,N) and as it becomes (Q,M)"""
    def __init__(s):
        Head.__init__(s,'crew'); s.P0=s.P; f2=Glb(os.path.join(F2,'crew-hi.glb')); A=f2.prims['CrewHead']['attributes']; s.P=(f2.acc(A['POSITION'])*100/s.k-[0,167,1.3]).astype(float); s.N=f2.acc(A['NORMAL']).astype(float); s.Q=s.P.copy(); s.M=s.N.copy(); s.f2=f2
        s.ear=(s.uv[:,0]<.376)&(s.uv[:,1]<.375)&s.skin; s.vf=f2
    def geo(s,P):
        n=np.cross(P[s.F[:,1]]-P[s.F[:,0]],P[s.F[:,2]]-P[s.F[:,0]]); o=np.zeros((s.weld.max()+1,3)); [np.add.at(o,s.weld[s.F[:,i]],n) for i in range(3)]; return norm(o)[s.weld]
    def turn(s):
        """normals follow the change of the surface: the old normal turned the way the plain surface normal turned"""
        a,b=s.geo(s.P),s.geo(s.Q); v=np.cross(a,b); c=(a*b).sum(1,keepdims=True); m=np.abs(s.Q-s.P).max(1)>1e-6; m=np.isin(s.weld,np.unique(s.weld[s.F[m[s.F].any(1)]])); n=s.N*c+np.cross(v,s.N)+v*(v*s.N).sum(1,keepdims=True)/np.maximum(1+c,.2); s.M=np.where(m[:,None],norm(n),s.N)
    def pmap(s,P,T=T):
        q=s.P; s.P=P; X=s.posmap(T); s.P=q; return X
class Front:
    """from a place on the front of the face (x,y) to its place in the picture"""
    def __init__(s,H,P): 
        f=H.F[H.skin[H.F[:,0]]]; c=P[f]; n=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0]); s.f=f[(n[:,2]>0)&(c[...,2].min(1)>1)]; s.P=P; s.uv=H.uv; s.tri=P[s.f]
    def __call__(s,p,want=False):
        p=np.asarray(p,float); sh=p.shape[:-1]; p=p.reshape(-1,2); out=np.full((len(p),3),np.nan); best=np.full(len(p),-1e9); 
        for i in range(0,len(p),2000):
            q=p[i:i+2000]; a,b,c=s.tri[:,0],s.tri[:,1],s.tri[:,2]; d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1]); d=np.where(np.abs(d)<1e-9,1e-9,d)
            x=q[:,None,0]-a[None,:,0]; y=q[:,None,1]-a[None,:,1]; u=(x*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*y)/d; v=((b[:,0]-a[:,0])*y-x*(b[:,1]-a[:,1]))/d; z=a[:,2]+u*(b[:,2]-a[:,2])+v*(c[:,2]-a[:,2]); z=np.where((u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001),z,-1e9); k=z.argmax(1); r=np.arange(len(q)); ok=z[r,k]>-1e8; U=s.uv[s.f[k]]; uu,vv=u[r,k][:,None],v[r,k][:,None]; w=U[:,0]*(1-uu-vv)+U[:,1]*uu+U[:,2]*vv; out[i:i+2000]=np.where(ok[:,None],np.c_[w,z[r,k]],np.nan)
        out=out.reshape(sh+(3,)); return out if want else out[...,:2]
def strokes(pts,w0,w1,a=1.,T=T,shape=None):
    """soft lines: pts n,k,2 in pixels; w0,w1 half widths at root and tip (n). Returns the covering 0..1 and the number of the line on top"""
    H,W=shape or (T,T); n,k,_=pts.shape; L=np.linalg.norm(np.diff(pts,axis=1),axis=2).sum(1); m=int(np.nanmax(L)*1.6)+2; t=np.linspace(0,1,m); i=np.minimum((t*(k-1)).astype(int),k-2); f=(t*(k-1)-i)[None,:,None]; p=pts[:,i]*(1-f)+pts[:,i+1]*f; w=(np.asarray(w0).reshape(-1,1)*(1-t)+np.asarray(w1).reshape(-1,1)*t); A=np.zeros(H*W,'f'); I=np.zeros(H*W,int); r=int(np.max(w)+1.5); al=np.broadcast_to(np.asarray(a).reshape(-1,1),(n,1)); ids=np.broadcast_to(np.arange(n)[:,None],(n,m)); good=np.isfinite(p).all(2)
    p=np.nan_to_num(p,nan=-99); bx,by=np.floor(p[...,0]).astype(int),np.floor(p[...,1]).astype(int)
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            d=np.hypot(bx+dx-p[...,0],by+dy-p[...,1]); c=np.clip(w+.5-d,0,1)*al*good; q=(c>0)&(bx+dx>=0)&(bx+dx<W)&(by+dy>=0)&(by+dy<H); j=((by+dy)*W+bx+dx)[q]; cc=c[q]; old=A[j]; np.maximum.at(A,j,cc.astype('f')); hit=A[j]<=cc+1e-6; I[j[hit]]=ids[q][hit]
    return A.reshape(H,W),I.reshape(H,W)
def bump(n,h,X,amt=1.,keep=1.):
    """add a height picture (cm along the skin) to the tangent normals; X gives the size of a pixel"""
    g=lambda a: (np.gradient(a,axis=1),np.gradient(a,axis=0)); XX=np.nan_to_num(X); xu,xv=g(XX); lu=np.linalg.norm(xu,axis=2); lv=np.linalg.norm(xv,axis=2); ok=np.isfinite(X[...,0])&(lu<.2)&(lv<.2); lu=np.where(ok,np.maximum(lu,.006),1e9); lv=np.where(ok,np.maximum(lv,.006),1e9); hu,hv=g(h); k=np.asarray(keep)[...,None] if np.ndim(keep) else keep
    v=(n[...,:3]*2-1)*np.array([1,1,1]); v[...,:2]*=k; s=np.stack([-hu/lu,hv/lv],2)*(np.asarray(amt)[...,None] if np.ndim(amt) else amt); z=np.maximum(v[...,2],.3); v=np.concatenate([v[...,:2]/z[...,None]+s,np.ones_like(z)[...,None]],2); n[...,:3]=norm(v)*.5+.5
def relaxn(n,s): v=blur(n[...,:3],s); return norm(v*2-1)*.5+.5
def heal(c,bad,s=20,ok=None):
    """the colour under what is painted on: hair, brows, lips filled from the skin around"""
    m=(1-np.clip(blur(bad.astype('f')[...,None],2)*4,0,1)); m=np.where(m>.6,m,0)
    if ok is not None: m=m*ok[...,None]
    a=blur(c[...,:3]*m,s); w=blur(m,s); A=blur(c[...,:3]*m,s*4); Wd=blur(m,s*4); far=A/np.maximum(Wd,1e-4); k=np.clip(w*6,0,1); return (a/np.maximum(w,1e-4))*k+far*(1-k)
def mix(a,b,w): w=np.asarray(w)[...,None] if np.ndim(w)==a.ndim-1 else w; return a*(1-w)+np.asarray(b)*w
# ---- lids
def polar(P): X=np.abs(P[...,0])-3.2; y,z=P[...,1],P[...,2]-6.85; return X,np.degrees(np.arctan2(y,z)),np.sqrt(X*X+y*y+z*z)
def thick(P,up=.07,lo=.05,lash=None):
    """fuller lid edges: the outer layer moves away from the eyeball, the inner one that touches it stays"""
    X,a,R=polar(P); g=ss(1.95,1.4,np.abs(X))*ss(1.38,1.47,R)*ss(2.1,1.6,R)*(P[...,2]>6.9); d=g*(up*np.exp(-((a-14)/15)**2)+lo*np.exp(-((a+24)/11)**2))
    if lash is not None: d=np.where(lash,(up+.10)*ss(5,10,a)+(lo+.05)*ss(-5,-10,a),d)
    v=P.copy(); v[...,0]=(np.abs(P[...,0])-3.2); v[...,2]-=6.85; v=v*(1+d/R)[...,None]; v[...,0]=(v[...,0]+3.2)*np.sign(P[...,0]); v[...,2]+=6.85; return np.where((d>0)[...,None],v,P)
# ---- mouth as a height above a rounded base
class Mouth:
    def __init__(s,w=2.25,c=-6.36,hu=.72,hl=.95,pu=.62,pl=.68,corner=0.,cupid=.10,B=((-4.8,9.75),(-5.3,9.80),(-6.36,9.95),(-7.3,9.90),(-8.1,9.66),(-8.9,9.66)),bend=.13,oldw=2.7,oldc=-6.37,wide=.7,tall=1.9,sm=0.,under=.16): s.__dict__.update({k:v for k,v in locals().items() if k!='s'})
    def line(s,x): a=np.abs(x); t=a/s.w; return s.c-.05*np.exp(-(a/.4)**2)+.04*np.exp(-((a-.95)/.5)**2)+s.corner*ss(.45,1.05,t)
    def tops(s,x): t=np.clip(np.abs(x)/s.w,0,1); a=np.abs(x); return s.hu*(1-t**1.9)*(1-s.cupid*1.1*np.exp(-(a/.26)**2)+s.cupid*np.exp(-((a-.5)/.3)**2))+.03, s.hl*(1-t**2.4)+.03
    def base(s,x,y): b=np.array(s.B)[::-1]; q=0; 
    def z(s,x,y,deep=.42):
        b=np.array(s.B)[::-1]; q=np.zeros_like(x); ks=(-.36,-.18,0,.18,.36)
        for k in ks: q=q+np.interp(y+k,b[:,0],b[:,1])/len(ks)
        t=np.clip(np.abs(x)/s.w,0,1.2); tap=np.clip(1-t**2.4,0,1)**.8; d=y-s.line(x); hu,hl=s.tops(x); hu=np.maximum(hu,.25); hl=np.maximum(hl,.3); U=s.pu*(1-ss(.35*hu,2.1*hu,d)); L=s.pl*(1-ss(.45*hl,1.9*hl,-d)); k=ss(-.12,.12,d); r=1-deep*np.exp(-np.abs(d)/.13); return q-s.bend*x*x+tap*(U*k+L*(1-k))*r
    def mask(s,x,y): return ss(1.32,.95,np.sqrt((np.abs(x)/(s.w+s.wide))**2+((y-s.c)/s.tall)**2))*ss(-4.75,-5.25,y)
    def shape(s,P):
        x,y,z=P.T; m=s.mask(x,y+(s.c-s.oldc))*(z>7); ax=np.abs(x); far=ss(4.6,2.6,ax)*ss(2.6,1.2,np.abs(y-s.oldc))*(z>6)*ss(-4.7,-5.2,y); x1=x*(1-(1-s.w/s.oldw)*far); y1=y+(s.c-s.oldc)*far; m=s.mask(x1,y1)*(z>7); Z=s.z(x1,y1); s.m=m; return np.stack([x1,y1,z*(1-m)+Z*m],1)
    def normals(s,Q,M):
        x,y,z=Q.T; h=.02; f=lambda a,b: s.z(a,b,0.); n=norm(np.stack([-(f(x+h,y)-f(x-h,y))/(2*h),-(f(x,y+h)-f(x,y-h))/(2*h),np.ones_like(x)],1)); d=y-s.line(x); hu,hl=s.tops(x); q=ss(-.10,.05,d)*ss(1.5,.75,d/np.maximum(hu,.2))*ss(s.w*1.02,s.w*.7,np.abs(x)); n=norm(n+q[:,None]*np.array([0,-.48,0])); return norm(M*(1-s.m[:,None])+n*s.m[:,None])
    def paint(s,X,c,n,k,up,lo,amt=.85,line=(.13,.07,.06),seed=3,rough=.52,soft=1.):
        Y=np.nan_to_num(X); x,y=Y[...,0],Y[...,1]; f=(Y[...,2]>7)&(np.abs(y-s.c)<3)&(np.abs(x)<5); d=y-s.line(x); hu,hl=s.tops(x); q=np.where(d>0,d/hu,-d/hl); q=q+.05*noise(9,seed); M=ss(1+.17*soft,1-.20*soft,q)*ss(s.w*1.03,s.w*.88,np.abs(x))*f
        u=ss(-.05,.05,d); col=np.array(up)*u[...,None]+np.array(lo)*(1-u[...,None]); wr=np.sin(x*21+3*noise(14,seed+1)+1.5*np.sign(x)*np.abs(d))*np.exp(-((np.abs(d)-.35)/.3)**2); tone=1+.05*noise(12,seed+2)+.045*wr+.10*np.exp(-((d+.45*s.hl)/(.25*s.hl))**2)-.12*np.exp(-(d/.16)**2)
        old=c[...,:3].copy(); c[...,:3]=mix(c[...,:3],col*tone[...,None],M*amt); 
        L=np.exp(-(d/.070)**2)*ss(s.w*1.05,s.w*.8,np.abs(x))*f+.45*np.exp(-(d/.11)**2-((np.abs(x)-s.w)/.20)**2)*f; c[...,:3]=mix(c[...,:3],np.array(line),np.clip(L,0,1)*.88)
        sh=np.exp(-((d+1.32*s.hl)/.32)**2)*np.exp(-(x/1.3)**2)*f; c[...,:3]*=1-s.under*sh[...,None]
        m=s.mask(x,y)*f; det=(s.z(x,y,.28)-s.z(x,y,0.)); h=(det+.004*M*wr+.02*M*ss(.75,1.,q)*0)*f; k[...,1]=k[...,1]*(1-M)+(rough+.05*noise(5,seed+4))*M; cr=np.exp(-(np.abs(d)/.17)**4)*ss(s.w*1.15,s.w*.95,np.abs(x))*f; k[...,1]=mix(k[...,1],1.,cr); k[...,0]=k[...,0]*(1-.75*cr); return m,h
def noise3(Y,s,seed,oct=1):
    """noise by place on the head (cells of s cm), so it is even everywhere and runs across the seams of the picture"""
    if oct>1: return (noise3(Y,s,seed)+.55*noise3(Y,s*.5,seed+77))/1.14
    G=np.random.default_rng(seed).normal(size=(64,64,64)).astype('f'); q=np.nan_to_num(Y).astype('f')/s+1000*np.array([.13,.37,.71],'f'); q=q@np.array([[.8,.6,0],[-.48,.64,.6],[.36,-.48,.8]],'f').T; i=np.floor(q).astype(int); f=q-i; f=f*f*(3-2*f); i&=63; j=(i+1)&63; o=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): o=o+G[(j if a else i)[...,0],(j if b else i)[...,1],(j if c else i)[...,2]]*(f[...,0] if a else 1-f[...,0])*(f[...,1] if b else 1-f[...,1])*(f[...,2] if c else 1-f[...,2])
    return o*1.9
def lower(P,up,lo,w=1.85): return lid(P,-up,-lo,w=w)      # lib.lid counts upwards: here up = degrees the upper lid comes DOWN, lo = degrees the lower one comes up
def corner(P,d=.26,skin=None):
    """the inner corner of the eye closer to the eyeball, so no gap shows beside it"""
    x=np.abs(P[...,0]); g=np.exp(-(((x-1.55)/.42)**2+((P[...,1]-.08)/.55)**2+((P[...,2]-7.6)/.9)**2)); Q=P.copy(); Q[...,0]+=np.sign(P[...,0])*d*g; Q[...,2]+=.17*g; return Q if skin is None else np.where(skin[:,None],Q,P)
def edges(ok,r=9): return ss(.80,.995,blur(ok.astype('f')[...,None],r)[...,0])
def lashnormals(H):
    """lower lashes look forward and down, or the lamps turn them grey"""
    X,a,R=polar(H.Q); m=H.lash&(a<0); H.M=np.where(m[:,None],norm(np.stack([H.Q[:,0]*0,np.full(len(a),-.5),np.full(len(a),.86)],1)),H.M)
def softlids(H,it=4):
    """even out the shading of the upper lid, where the points are few"""
    X,a,R=polar(H.Q); w=ss(2.5,2.1,R)*ss(1.40,1.46,R)*(H.Q[:,2]>6.4)*ss(-4,6,a)*H.skin; g=H.weld; t=g[H.F]; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); m=g.max()+1; V=np.zeros((m,3)); np.add.at(V,g,H.M); V=norm(V); inn=np.zeros(m,bool); inn[g[R<1.40]]=1; q=~inn[e[:,1]]; e=e[q]; W=np.zeros(m); W[g]=w
    for _ in range(it): A=np.zeros((m,3)); np.add.at(A,e[:,0],V[e[:,1]]); A=norm(A+1e-9); V=norm(V*(1-.6*W[:,None])+A*.6*W[:,None])
    H.M=np.where((w>.01)[:,None],V[g],H.M)
