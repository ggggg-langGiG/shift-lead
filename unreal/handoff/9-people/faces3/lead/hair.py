"""Real hair: a closed under-layer (shell) over the skin and flat tapering cards on top. All in new-head cm; o = the same place on the old head, by which everything is steered."""
from lib import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9)
def az(o): return np.degrees(np.arctan2(np.abs(o[...,0]),o[...,2]+1))
def smoothn(p,t,w):
    f=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]); n=np.zeros_like(p); [np.add.at(n,t[:,i],f) for i in range(3)]; g=np.zeros((w.max()+1,3)); np.add.at(g,w,n); return unit(g[w])
def fill(T,p):
    """small open holes of the skin (one at the back of the head) closed with a fan"""
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); s=set(map(tuple,e)); nx={b:a for a,b in s if (b,a) not in s}; R=[]; seen=set()
    for a in list(nx):
        l=[a]; 
        while l[-1] in nx and nx[l[-1]] not in l and len(l)<14: l.append(nx[l[-1]])
        if 3<=len(l)<14 and nx.get(l[-1])==l[0] and not seen&set(l): seen|=set(l); R+= [(l[0],l[i],l[i+1]) for i in range(1,len(l)-1)]
    return np.array(R,int).reshape(-1,3)
def mend(p,o,n,T,far=.16):
    """slits of the bought scalp: points almost on top of each other become one, and the dent round them is smoothed"""
    from mathutils.kdtree import KDTree
    u=np.unique(T); k=KDTree(len(u)); [k.insert(Vector(p[i]),int(i)) for i in u]; k.balance(); m=np.arange(len(p)); hot=[]
    for i in u:
        c=[j for _,j,d in k.find_range(Vector(p[i]),far)]; a=min(m[j] for j in c)
        for j in c:
            if m[j]!=a: hot.append(p[j]); m[j]=a
    while (m[m]!=m).any(): m=m[m]
    T=m[T]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; T=np.r_[T,fill(T,p)]
    if hot:
        near=np.linalg.norm(p[:,None]-np.array(hot)[None],axis=2).min(1)<1.3; e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); e=np.r_[e,e[:,::-1]]
        for _ in range(6):
            so=np.zeros_like(p); np.add.at(so,e[:,0],o[e[:,1]]); s=np.zeros_like(p); c=np.zeros(len(p)); q=np.zeros_like(n); np.add.at(s,e[:,0],p[e[:,1]]); np.add.at(c,e[:,0],1); np.add.at(q,e[:,0],n[e[:,1]]); g=near&(c>0); p=p.copy(); n=n.copy(); o=o.copy(); o[g]=.4*o[g]+.6*so[g]/c[g][:,None]; p[g]=.4*p[g]+.6*s[g]/c[g][:,None]; n[g]=unit(n[g]+q[g])
        p[near]+=n[near]*.10
    return p,o,n,T
def patch(H,keep,div=1,fix=False):
    """skin triangles where keep(old middle) is true, welded, split div times and rounded (Phong)"""
    sk=H.skin[H.F[:,0]]; F=H.F[sk]; w=H.weld; first=np.unique(w,return_index=True)[1]; p=H.Q[first]; o=H.P[first]; T=w[F]; n=np.zeros_like(p); np.add.at(n,w,H.M); n=unit(n); T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]
    T=np.r_[T,fill(T,p)]; m=keep(o[T]).max(1)>0; T=T[m]
    if fix: p,o,n,T=mend(p,o,n,T)
    for _ in range(div):
        e=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); u,i=np.unique(e,axis=0,return_inverse=True); i=i.ravel(); k=len(T); a,b=p[u[:,0]],p[u[:,1]]; m=(a+b)/2; na,nb=n[u[:,0]],n[u[:,1]]
        pr=((m-((m-a)*na).sum(1,keepdims=True)*na)+(m-((m-b)*nb).sum(1,keepdims=True)*nb))/2; N0=len(p); p=np.r_[p,.35*m+.65*pr]; o=np.r_[o,(o[u[:,0]]+o[u[:,1]])/2]; n=np.r_[n,unit(na+nb)]; ab,bc,ca=i[:k]+N0,i[k:2*k]+N0,i[2*k:]+N0
        T=np.concatenate([np.c_[T[:,0],ab,ca],np.c_[ab,T[:,1],bc],np.c_[ca,bc,T[:,2]],np.c_[ab,bc,ca]])
    u,i=np.unique(T,return_inverse=True); return p[u],o[u],n[u],i.reshape(-1,3)
class Out:
    def __init__(s): s.p,s.n,s.u,s.t,s.c,s.part=[],[],[],[],0,{}
    def add(s,name,p,n,u,t): s.p.append(p); s.n.append(n); s.u.append(u); s.t.append(t+s.c); s.part[name]=s.part.get(name,0)+len(t); s.c+=len(p)
    def all(s): return [np.concatenate(x) for x in (s.p,s.n,s.u,s.t)]
def scatter(p,t,w,n,rng):
    """n even points over the triangles, weight per corner"""
    A=np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)*w[t].mean(1); M=n*6; f=rng.choice(len(t),M,p=A/A.sum()); b=rng.dirichlet((1,1,1),M); q=(p[t[f]]*b[...,None]).sum(1); ww=(w[t[f]]*b).sum(1)
    good=ww>.05*w.max(); keep=[]; r0=np.sqrt(A.sum()/n)*.62; G={}; 
    for i in np.arange(M):                                # no two roots on top of each other
        if not good[i]: continue
        r=r0/np.sqrt(max(ww[i],.05)); c=tuple((q[i]//1.5).astype(int)); ok=1
        for a in (-1,0,1):
            for d in (-1,0,1):
                for e in (-1,0,1):
                    for j in G.get((c[0]+a,c[1]+d,c[2]+e),()):
                        if ((q[j]-q[i])**2).sum()<r*r: ok=0; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok: keep.append(i); G.setdefault(c,[]).append(i)
        if len(keep)>=n: break
    return f[keep],b[keep]
def cards(out,name,base,o,t,w,count,flow,length,width,lift,tiles,uvbox,seed,tilt=.22,jit=.22,seg=None,sink=.16,drop=0.,both=False):
    """base/o/t: the shell; flow(o)->direction; length,width,lift: old places -> cm (lift = height of the tip above the shell, profile rises fast)"""
    r=np.random.default_rng(seed); T=BVHTree.FromPolygons([Vector(x) for x in base],[tuple(map(int,x)) for x in t]); E_,k_=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0,return_counts=True); E_=E_[k_==1]; rim=np.concatenate([base[E_[:,0]]*(1-v)+base[E_[:,1]]*v for v in np.linspace(0,1,7)]); f,b=scatter(base,t,w,count,r); q=(base[t[f]]*b[...,None]).sum(1); oo=(o[t[f]]*b[...,None]).sum(1); L=length(oo)*r.uniform(.72,1.2,len(q)); Wd=width(oo)*r.uniform(.8,1.2,len(q)); Hh=lift(oo)*r.uniform(.55,1.35,len(q)); D=unit(flow(oo)); P,N,U,F=[],[],[],[]; c=0
    for i in range(len(q)):
        x,n,_,_=T.find_nearest(Vector(q[i])); x,n=np.array(x),np.array(n); d=D[i]-n*(D[i]@n); d=unit(d); s=np.cross(n,d); a=r.normal()*jit; d=d*np.cos(a)+s*np.sin(a); K=seg or (3 if L[i]>1.9 else 2 if L[i]>.75 else 1); roll=r.normal()*tilt; tile=tiles[r.integers(len(tiles))]; u0,v0,u1,v1=uvbox(tile); fl=r.random()<.5
        x0=x; curl=r.normal()*.10
        for k in range(K+1):
            e=k/K
            if k:
                y=x0+d*(L[i]/K); y2,n2,_,_=T.find_nearest(Vector(y)); y2,n2=np.array(y2),np.array(n2); free=(y-y2)@n2       # past the edge of the shell the card goes on straight
                if np.linalg.norm(y-y2-n2*free)>.05 and ((rim-y2)**2).sum(1).min()<.02: x0=y
                else: x0=y2; n=unit(n*.3+n2*.7)
                d=unit(d-n*(d@n)); s0=np.cross(n,d); d=unit(d+s0*curl)
            s=np.cross(n,d); h=-sink+(Hh[i]+sink)*(1-(1-e)**2.0)-drop*e*e; side=s*np.cos(roll)+n*np.sin(roll); ww=Wd[i]*(1 if e<.7 else .8)/2; m=x0+n*h; nn=n if both else unit(n*np.cos(roll)-s*np.sin(roll)+d*.12)
            for g in (-1,1): P.append(m+side*g*ww); N.append(unit(nn+side*g*.28)); U.append((u0 if (g<0)^fl else u1,v1+(v0-v1)*e))
        for k in range(K): j=c+2*k; F+= [(j,j+1,j+3),(j,j+3,j+2)]
        c+=2*(K+1)
    P,N,F=np.array(P),np.array(N),np.array(F); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); bad=(fn*N[F].mean(1)).sum(1)<0; F[bad]=F[bad][:,[0,2,1]]; U=np.array(U)
    if both:                                             # a second face behind: seen from below or against the light a lock keeps the light of the hair round it, no black tips
        fn=unit(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])); g=np.zeros_like(P); [np.add.at(g,F[:,i],fn) for i in range(3)]; g=unit(g)*.006; P,N,U,F=np.r_[P+g,P-g],np.r_[N,N],np.r_[U,U],np.r_[F,F[:,[0,2,1]]+len(P)]
    out.add(name,P,N,U,F); return len(q)
def ball(out,c,r,uv,n=8,m=6):
    th=np.linspace(0,np.pi,m+1); ph=np.linspace(0,2*np.pi,n+1); T,Q=np.meshgrid(th,ph,indexing='ij'); d=np.stack([np.sin(T)*np.cos(Q),np.cos(T),np.sin(T)*np.sin(Q)],-1).reshape(-1,3); i=np.arange(m)[:,None]*(n+1)+np.arange(n); i=i.ravel(); F=np.concatenate([np.c_[i,i+1,i+n+2],np.c_[i,i+n+2,i+n+1]]); p=np.array(c)+d*np.array(r); nn=unit(d/np.array(r))
    fn=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); F=F[np.linalg.norm(fn,axis=1)>1e-9]; fn=np.cross(p[F[:,1]]-p[F[:,0]],p[F[:,2]]-p[F[:,0]]); b=(fn*nn[F].mean(1)).sum(1)<0; F[b]=F[b][:,[0,2,1]]; out.add('corner of the eye',p,nn,np.array(uv)+np.stack([(Q/np.pi/2-.5)*.012,(T/np.pi-.5)*.012],-1).reshape(-1,2),F)
def opening(H):
    """what of the eyeball is seen from the front: x (outer +), upper and lower edge, per side"""
    sk=H.F[H.skin[H.F[:,0]]]; T=BVHTree.FromPolygons([Vector(x) for x in H.Q],[tuple(map(int,x)) for x in sk]); R={}
    for s in (1,-1):
        X=np.linspace(-1.5,1.35,58); up,lo,zu,zl=[],[],[],[]
        for x in X:
            ys=np.arange(-1.1,1.1,.01); op=[]; zz=[]
            for y in ys:
                h=T.ray_cast(Vector((s*(3.2+x),y,16)),Vector((0,0,-1))); z=h[0][2] if h[0] else -9; q=1.32**2-x*x-y*y; ze=6.85+np.sqrt(q) if q>0 else -99; op.append(ze>z); zz.append(z)
            op=np.array(op); 
            if not op.any(): up.append(np.nan); lo.append(np.nan); zu.append(np.nan); zl.append(np.nan); continue
            i=np.flatnonzero(op); a,b=i.min(),i.max(); up.append(ys[b]); lo.append(ys[a]); zu.append(zz[min(b+2,len(ys)-1)]); zl.append(zz[max(a-2,0)])
        R[s]=np.array([X,up,lo,zu,zl])
    return R
def lashes(out,O,upbox,lobox,Lu,Ll,curl=.55):
    for s,a in O.items():
        ok=np.isfinite(a[1]); X,up,lo,zu,zl=a[:,ok]
        for top,L,(u0,v0,u1,v1) in ((1,Lu,upbox),(0,Ll,lobox)):
            x=np.linspace(X[0]+(.10 if top else .35),X[-1]-.02,11); y=np.interp(x,X,up if top else lo); z=np.interp(x,X,zu if top else zl); y=np.convolve(np.r_[y[0],y,y[-1]],(.25,.5,.25),'valid'); z=np.convolve(np.r_[z[0],z,z[-1]],(.25,.5,.25),'valid'); e=(x-x[0])/(x[-1]-x[0]); ln=L*(.55+.45*np.sin(np.pi*np.clip(e*.75+.18,0,1))); P,N,U,F=[],[],[],[]
            for i in range(11):
                b=np.array([x[i],y[i]+(.015 if top else -.01),z[i]+.015]); out_=np.array([.30*(e[i]-.35)*1.6,0,1.]); f=unit(out_)
                for k,(fw,hi) in enumerate(((0,0),(.55,.10 if top else -.25),(.92,curl if top else -.55))): q=b+f*fw*ln[i]+np.array([0,hi*ln[i],0]); P.append(q*[s,1,1]+[s*3.2,0,0]); N.append(unit(np.array([0,.35 if top else .2,1.]))); U.append((u0+(u1-u0)*(e[i] if s>0 else e[i]),v1+(v0-v1)*k/2))
            for i in range(10):
                for k in range(2): j=i*3+k; F+=[(j,j+3,j+4),(j,j+4,j+1)]
            out.add('lashes',np.array(P),np.array(N),np.array(U),np.array(F) if s>0 else np.array(F)[:,[0,2,1]])
# ---- pictures
def stroke(img,hgt,pts,w0,w1,col,hh=1.):
    """one tapering hair into a rgba picture; pts (n,2) px"""
    h,w=img.shape[:2]; n=len(pts)
    for i in range(n-1):
        a,b=pts[i],pts[i+1]; e0,e1=i/(n-1),(i+1)/(n-1); r=max(w0,w1)+1.5; x0,x1=int(max(0,min(a[0],b[0])-r)),int(min(w,max(a[0],b[0])+r+1)); y0,y1=int(max(0,min(a[1],b[1])-r)),int(min(h,max(a[1],b[1])+r+1))
        if x1<=x0 or y1<=y0: continue
        Y,X=np.mgrid[y0:y1,x0:x1]; d=b-a; L=d@d+1e-9; t=np.clip(((X-a[0])*d[0]+(Y-a[1])*d[1])/L,0,1); D=np.hypot(X-a[0]-t*d[0],Y-a[1]-t*d[1]); e=e0+(e1-e0)*t; R=w0+(w1-w0)*e; al=np.clip(R-D+.5,0,1); c=np.array(col[0])*(1-e[...,None])+np.array(col[1])*e[...,None]; z=hh*np.sqrt(np.clip(1-(D/np.maximum(R,.5))**2,0,1)); m=al>0
        s=img[y0:y1,x0:x1]; s[...,:3]=np.where((al>.35)[...,None],c*(.80+.28*z[...,None]/max(hh,.1)),s[...,:3]); s[...,3]=np.maximum(s[...,3],al); g=hgt[y0:y1,x0:x1]; g[:]=np.where(al>.35,z+hh,g)
def tile(img,hgt,box,n,col,seed,root=.96,tips=(.55,1.),wid=(4.5,1.),fan=.25,solid=.25,clump=3):
    """a lock of hair in a picture box (px), roots at the bottom"""
    x0,y0,x1,y1=box; r=np.random.default_rng(seed); W,Hh=x1-x0,y1-y0; sub=np.zeros((Hh,W,4),'f'); sh=np.zeros((Hh,W),'f'); sub[...,:3]=np.mean(col,0)[0]; cl=np.sort(r.uniform(.18,.82,clump))
    for i in range(n):
        u=(i+r.uniform(.1,.9))/n; u=.10+.80*u; e=r.uniform(*tips)*(1-.55*abs(2*u-1)**2.2); c=cl[np.argmin(np.abs(cl-u))]; pull=r.uniform(.35,.8); bend=r.normal()*.05; t=np.linspace(0,1,9); xx=u+(c-u)*pull*t**1.5+bend*np.sin(np.pi*t)+r.normal()*fan*.12*t**2; rt=r.uniform(0,.16); yy=1-rt-t*(e-rt)*.98; k=r.integers(len(col)); j=r.uniform(.82,1.18); w=W/256
        stroke(sub,sh,np.c_[np.clip(xx,.03,.97)*W,yy*Hh],wid[0]*w*r.uniform(.8,1.2),wid[1]*w,(np.array(col[k][0])*j,np.array(col[k][1])*j),r.uniform(.5,1))
    g=np.linspace(1,0,Hh)[:,None]*0+np.linspace(0,1,Hh)[:,None]; xs=np.abs(np.linspace(-1,1,W))[None]; ed=r.normal(size=W); ed=np.convolve(ed,np.ones(7)/7,'same')*.10; 
    m=sub[...,3]>.35; mm=m[...,None].astype('f'); q=blur(mm,9); mean=sub[...,:3][m].mean(0); near=blur(sub[...,:3]*mm,9)/np.maximum(q,1e-3); near=near*np.minimum(q*8,1)+mean*(1-np.minimum(q*8,1)); sub[...,:3]=np.where(m[...,None],sub[...,:3],near);      # between the hairs their own colour: from afar the small copies of the picture blend it in
    sub[...,:3]*=(1-.16*ss(.5,1.,g))[...,None]; img[y0:y1,x0:x1]=sub; hgt[y0:y1,x0:x1]=sh
def bump(h,amt):
    gy,gx=np.gradient(h); n=np.stack([-gx*amt,gy*amt,np.ones_like(h)],-1); return unit(n)*.5+.5
def comb(T,x,y,field,steps,cols,seed,width=1,img=None):
    """thousands of thin hairs at once: x,y start px, field(x,y)->dx,dy px, steps per hair"""
    h,w=T; r=np.random.default_rng(seed); out=np.zeros((h,w,4),'f') if img is None else img; hg=np.zeros((h,w),'f'); n=len(x); C=np.array(cols)[r.integers(len(cols),size=n)]*r.uniform(.8,1.22,(n,1)); zz=r.uniform(.4,1,n); x,y=x.astype(float).copy(),y.astype(float).copy(); M=int(np.max(steps))
    for k in range(M):
        dx,dy=field(x,y); live=(k<steps)&np.isfinite(dx)&(np.abs(dx)+np.abs(dy)>1e-6); m=np.hypot(dx,dy)+1e-9; e=k/np.maximum(steps,1)
        for g in range(width):
            j=(y+g*dx/m); q=(x-g*dy/m); j,q=np.round(j).astype(int),np.round(q).astype(int); v=live&(j>=0)&(j<h)&(q>=0)&(q<w); a=np.where(e<.75,1,(1-e)*4)[v]*(1 if g<width-1 or width==1 else .7); out[j[v],q[v],:3]=(C*(.82+.36*e[:,None]))[v]; out[j[v],q[v],3]=np.maximum(out[j[v],q[v],3],a); hg[j[v],q[v]]=zz[v]*(1 if g==0 else .6)
        x+=np.nan_to_num(dx/m)*live; y+=np.nan_to_num(dy/m)*live
    return out,hg
