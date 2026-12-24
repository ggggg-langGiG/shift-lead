"""The lead's hair as layered locks: strand pictures (14 locks), and cards that rise from the scalp and lie over each other. No closed under-layer; between the locks one sees the painted scalp."""
from hair import *
TX=2048
# picture boxes of the locks, px: upper row 8, lower row 6 (lashes and eye corner stand to the right of the lower row)
BOX=[(i*256+10,14,i*256+246,1010) for i in range(8)]+[(i*256+10,1040,i*256+246,2036) for i in range(6)]
def ubox(i): x0,y0,x1,y1=BOX[i]; return x0/TX,y0/TX,x1/TX,y1/TX
#      hairs strands width root/tip px  shade  length spread. One brown family: the locks differ by less than a tenth
KIND=[(120,7,5.2,2.4, .92,.34),(120,8,5.2,2.4, .98,.38),(115,7,5.0,2.3,1.00,.36),(115,8,5.0,2.3,1.01,.40),(110,7,5.0,2.3,1.04,.36),(105,7,5.0,2.3,1.04,.40),(100,7,5.0,2.3, .96,.42),(95,7,5.0,2.3,1.04,.42),
      (80,5,5.2,2.5, .97,.45),(74,4,5.2,2.5,1.05,.45),(48,4,5.4,2.6,1.00,.48),(42,4,5.4,2.6,1.05,.48),(15,8,6.5,3.0,1.00,.55),(9,6,6.5,3.0,1.03,.55)]
FULL=[0,1,2,3,4,5,6,7]; THIN=[8,9,10,11]; FINE=[12,13]
def lum1(o,size,seed):
    """uneven smooth noise in space, about -1..1, lumps of 'size' cm"""
    G=np.random.default_rng(seed).uniform(-1,1,(24,24,24)); q=np.asarray(o,float)/size+100; i=np.floor(q).astype(int); w=q-i; w=w*w*(3-2*w); r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+G[(i[...,0]+a)%24,(i[...,1]+b)%24,(i[...,2]+c)%24]*(w[...,0] if a else 1-w[...,0])*(w[...,1] if b else 1-w[...,1])*(w[...,2] if c else 1-w[...,2])
    return r*1.5
def lock(I,h,box,kind,base,seed,short=False):
    """one thin lock: many fine hairs side by side in loose strands, every hair with its own length, so the tip frays out instead of ending in a point"""
    n,k,w0,w1,shade,spread=kind; x0,y0,x1,y1=box; W,L=x1-x0,y1-y0; r=np.random.default_rng(seed); sub=np.zeros((L,W,4),'f'); sh=np.zeros((L,W),'f'); base=np.array(base)*shade
    ce=(np.arange(k)+.5+r.uniform(-.3,.3,k))/k; end=1-r.uniform(0,spread,k); end[r.integers(k)]=1; cs=1+.19*(((np.arange(k)*.618+r.random())%1)*2-1); bend=r.normal(size=k)*.035
    for i in r.permutation(n):
        u=(i+r.uniform(.1,.9))/n; j=int(np.abs(ce-u).argmin()); e=end[j]*(r.uniform(.72,1.) if r.random()<.7 else r.uniform(.40,.75))*(1-.22*np.abs(2*u-1)**3); t=np.linspace(0,1,12)
        x=.05+.90*u+(ce[j]-u)*.62*t**1.3+(.5-u)*.16*t**2+bend[j]*np.sin(np.pi*t*.9)+r.normal()*.020*t+r.normal()*.010*np.sin(t*5+r.uniform(0,6)); y=1-t*e*.985
        if r.random()<.06: x=x+r.normal()*.10*t**2.2
        q=r.uniform(.78,1.22)*cs[j]; stroke(sub,sh,np.c_[np.clip(x,.02,.98)*W,y*L],w0*r.uniform(.75,1.2),w1,(base*q,base*q*np.array([1.12,1.12,1.11])),r.uniform(.4,1))
    m=sub[...,3]>.35; t=np.linspace(1,0,L)[:,None]; ao=(.90+.10*ss(.02,.4,t)) if short else .90+.10*ss(.02,.55,t); sub[...,:3]*=ao[...,None]; mm=m[...,None].astype('f'); q=blur(mm,8); mean=sub[...,:3][m].mean(0); near=blur(sub[...,:3]*mm,8)/np.maximum(q,1e-3); fz=np.minimum(q*8,1); sub[...,:3]=np.where(m[...,None],sub[...,:3],near*fz+mean*(1-fz))
    I[y0-9:y1+9,x0-9:x1+9,:3]=mean; I[y0-9:y1+9,x0-9:x1+9,3]=0; I[y0:y1,x0:x1]=sub; h[y0:y1,x0:x1]=sh
def sheen(om,h):
    """hair shines a little along the strands: smoother on top of a hair and to the tips, dull at the roots and between"""
    for x0,y0,x1,y1 in BOX: t=np.linspace(1,0,y1-y0)[:,None]; om[y0:y1,x0:x1,1]=.86-.10*ss(.15,.6,t)-.09*np.clip(h[y0:y1,x0:x1]/.55,0,1); om[y0:y1,x0:x1,0]=.55+.45*ss(.0,.45,t)
class Scalp:
    """the skin the hair grows on, with a normal that follows the round of the head"""
    def __init__(s,p,o,n,t,cen,rad): s.p,s.o,s.n,s.t,s.cen,s.rad=p,o,n,t,np.array(cen),np.array(rad)**2; s.T=BVHTree.FromPolygons([Vector(x) for x in p],[tuple(map(int,x)) for x in t])
    def near(s,x):
        y,n,f,_=s.T.find_nearest(Vector(x)); i=s.t[f]; a,b,c=s.p[i]; v0,v1,v2=b-a,c-a,np.array(y)-a; d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1; D=d00*d11-d01*d01+1e-12; v=(d11*d20-d01*d21)/D; w=(d00*d21-d01*d20)/D; m=s.n[i[0]]*(1-v-w)+s.n[i[1]]*v+s.n[i[2]]*w; return np.array(y),m/(np.linalg.norm(m)+1e-9)
    def round_(s,x): m=(x-s.cen)/s.rad; return m/np.linalg.norm(m)
def grow_locks(out,name,S,w,count,flow,length,width,lift,tiles,seed,jit=.2,tilt=.2,seg=2,sink=.05,curl=.05,rise=2.0,both=False,soft=.88,taper=.55,inside=None):
    """lift: how far the lock stands off the skin (cm). It rises from the root and then lies along the head"""
    r=np.random.default_rng(seed); f,b=scatter(S.p,S.t,w,count,r); q=(S.p[S.t[f]]*b[...,None]).sum(1); oo=(S.o[S.t[f]]*b[...,None]).sum(1); L=length(oo)*r.uniform(.70,1.25,len(q)); Wd=width(oo)*r.uniform(.75,1.2,len(q)); H=lift(oo)*r.uniform(.78,1.18,len(q)); D=unit(flow(oo)); P,N,U,F=[],[],[],[]; c=0
    if inside: go=inside(oo,oo+D*(L*.9)[:,None]); q,oo,L,Wd,H,D=[v[go] for v in (q,oo,L,Wd,H,D)]      # no lock whose tip would lie alone on bare skin
    for i in range(len(q)):
        x,n=S.near(q[i]); d=D[i]-n*(D[i]@n); d=unit(d); s=np.cross(n,d); a=r.normal()*jit; d=d*np.cos(a)+s*np.sin(a); K=seg; roll=r.normal()*tilt; u0,v0,u1,v1=ubox(tiles[r.integers(len(tiles))]); fl=r.random()<.5; cu=r.normal()*curl; lean=r.normal()*.035
        for k in range(K+1):
            e=k/K
            if k: y=x+d*(L[i]/K); x,n=S.near(y); d=unit(d-n*(d@n)); d=unit(d+np.cross(n,d)*cu)
            s=np.cross(n,d); h=-sink+(H[i]+sink)*(1-(1-e)**rise); side=s*np.cos(roll)+n*np.sin(roll); ww=Wd[i]*(.85 if k==0 else 1 if k<K else taper)/2; m=x+n*h; g=unit(S.round_(x)*soft+n*(1-soft)); nn=unit(g+d*(.16*e-.05)+s*lean)
            for j in (-1,1): P.append(m+side*j*ww); N.append(unit(nn+s*j*.16)); U.append((u0 if (j<0)^fl else u1,v1+(v0-v1)*e))
        for k in range(K): j=c+2*k; F+=[(j,j+1,j+3),(j,j+3,j+2)]
        c+=2*(K+1)
    P,N,F,U=np.array(P),np.array(N),np.array(F),np.array(U); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); bad=(fn*N[F].mean(1)).sum(1)<0; F[bad]=F[bad][:,[0,2,1]]
    if both: g=N*.004; P,N,U,F=np.r_[P+g,P-g],np.r_[N,N],np.r_[U,U],np.r_[F,F[:,[0,2,1]]+len(P)]
    out.add(name,P,N,U,F); return len(q)
