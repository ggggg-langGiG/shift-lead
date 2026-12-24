"""The two men: skin, eyes, mouth, hair, beard. All numbers that belong to one man stand here."""
from paint3 import *; from hair import *; from locks import *; import hair as hr
TX=2048
def uvbox(i): i=min(i,5); return (i*256+4)/TX,1026/TX,(i*256+252)/TX,2040/TX
LASHU=(1542/TX,1030/TX,2042/TX,1290/TX); LASHL=(1542/TX,1300/TX,2042/TX,1420/TX); CAR=(2025/TX,1700/TX)
def hairpics(cols,shell,lash,car,seed,n=(20,20,18,16,13,11,9),lashn=(46,20),wid=5.,extra=None,tip=1.4):
    """2048 picture of the extra piece: upper half = lying hair for the under-layer (repeats sideways), lower half = 7 locks, lashes, eye corner"""
    I=np.zeros((TX,TX,4),'f'); h=np.zeros((TX,TX),'f'); r=np.random.default_rng(seed); I[...,:3]=np.mean([c[0] for c in cols],0)
    N=42000; x,y=r.uniform(0,TX,N),r.uniform(-60,1024,N); a=r.normal(size=N)*.16; W=np.zeros((1024,TX+160,4),'f'); base=np.array(shell[0],'f')*1.05*(1+.07*noise(26,seed)[:1024,:]+.10*noise(8,seed+1)[:1024]); o,g=comb((1024,TX+160),x+80,y,lambda px,py:(np.sin(a+.35*np.sin(py/70+a*9)),np.ones(N)),r.uniform(60,150,N),shell[1:],seed,1); 
    o[:,80:160]=np.where(o[:,TX+80:TX+160,3:]>0,o[:,TX+80:TX+160],o[:,80:160]); o[:,TX:TX+80]=np.where(o[:,:80,3:]>0,o[:,:80],o[:,TX:TX+80]); o,g=o[:,80:TX+80],g[:,80:TX+80]; A=blur(o[...,3:],.6); I[:1024,:,:3]=base*(1-A)+blur(o[...,:3]*o[...,3:],.6)/np.maximum(A,1e-3)*A; I[:1024,:,3]=1;  h[:1024]=blur(g[...,None],.8)[...,0]
    for i in range(6): tile(I,h,(i*256+4,1026,i*256+252,2040),n[i],cols,seed+i,solid=(.22,.2,.18,.12,.08,.05,.03)[i],tips=(.6,1.) if i<5 else (.45,1.),wid=(wid,tip),clump=(4,3,4,3,3,2,2)[i])
    for (u0,v0,u1,v1),m,top in ((LASHU,lashn[0],1),(LASHL,lashn[1],0)):
        x0,y0,x1,y1=[int(v*TX) for v in (u0,v0,u1,v1)]; H_=y1-y0; W_=x1-x0; I[y0-4:y1+4,x0-4:,:3]=lash
        for i in range(m):
            u=(i+r.uniform(.1,.9))/m; e=r.uniform(.6,1.)*(1. if top else .9); t=np.linspace(0,1,7); lean=(u-.40)*.16+r.normal()*.018; stroke(I,h,np.c_[x0+(np.clip(.03+u*.94+lean*t**1.6,.01,.99))*W_,y1-t*H_*e*.97],2.3 if top else 1.7,.8,(lash,np.array(lash)*1.5),.6)
        if top: I[y1-9:y1+2,x0-2:x1+2,3]=1; I[y1-9:y1+2,x0-2:x1+2,:3]=lash
    if extra: extra(I,h)
    p=np.s_[1500:1960,2006:2046]; I[p][...,:3]=car; I[p][...,3]=1
    h[1024:,:1536]*=.55                                  # flatter relief on the locks: no black rims round single hairs
    nm=np.ones((TX,TX,4),'f'); nm[...,:3]=bump(blur(h[...,None],.7)[...,0],1.1); om=np.ones((TX,TX,4),'f'); om[...,0]=1; om[...,1]=.93-.05*np.clip(h,0,1); om[...,2]=0; om[1026:,:1536,0]=np.linspace(1,.6,1022)[:,None]; om[p][...,1]=.42; om[1026:1430,1538:,1]=.75
    return dict(color=I,normal=nm,orm=om)
def shell(out,H,keep,thick,uvf,div=1,floor=-.06,fix=False,per=1.,cap=None):
    """the under-layer: the skin itself lifted by thick(o); where thick<=0 it dives under the skin, so its edge is never a step"""
    p,o,n,t=patch(H,keep,div,fix); h=np.maximum(thick(o),floor); q=p+n*h[:,None]; w=np.arange(len(q)); m=smoothn(q,t,w); m=unit(m*(1 if (m*n).sum()>0 else -1)); j=(.85*ss(.45,.0,h)+.10)[:,None]; m=unit(m*(1-j)+n*j); vis=h[t].max(1)>-.02; t=t[vis]
    u=uvf(o); U=u[t]; c=U[...,0]; hi=c.max(1,keepdims=True); c=np.where(hi-c>per/2,c+per,c); U=np.stack([c,U[...,1]],-1); U=np.where(cap[0](o)[t].all(1)[:,None,None],cap[1](o)[t],U) if cap else U; key=np.round(np.c_[t.ravel(),U.reshape(-1,2)*1e5]).astype(np.int64); k,i,j=np.unique(key,axis=0,return_index=True,return_inverse=True); V=t.ravel()[i]
    out.add('under-layer',q[V],m[V],U.reshape(-1,2)[i],j.reshape(-1,3)); u,i=np.unique(t,return_inverse=True); return q[u],o[u],i.reshape(-1,3)
# ================================================================ shift lead
CROWN=unit(np.array([-.20,.90,-.40])); CEN=np.array([0,3.,-2.]); E1=unit(np.cross(CROWN,[1.,0,0])); E2=np.cross(CROWN,E1)
LY2=[8.35,8.42,8.6,8.72,8.5,7.75,6.95,5.95,4.4,2.6,1.0,-.7,-1.6,-1.4,1.2,2.0,1.2,-.4,-2.9,-4.3,-4.8]      # this round: the corner at the temple rounded; LY still says where the bare skin was painted
LA=[0,14,22,30,36,40,43,46,50,55,60,66,72,79,85,95,105,115,130,150,180]; LY=[8.35,8.5,8.9,9.3,9.2,8.2,6.8,5.1,3.5,2.1,.7,-.7,-1.6,-1.4,1.2,2.0,1.2,-.4,-2.9,-4.3,-4.8]
AA=np.arange(181.); LL,LN=[np.convolve(np.r_[np.full(3,l[0]),np.interp(AA,LA,l),np.full(3,l[-1])],np.array([1,2,3,4,3,2,1])/16,'valid') for l in (LY,LY2)]; SL=np.sqrt(1+(np.gradient(LL)*6.7)**2)
def wob(o):  s=o[...,0]*1.0; return .20*np.sin(s*2.3+.6)+.14*np.sin(s*5.1+1.9)+.10*np.sin(s*9.7+o[...,1]*3)
def edge(o,old=False):
    """distance inside the hairline, cm along the skin"""
    G,lo,st=GRID[1 if old else 0]; q=np.clip((np.stack([np.abs(o[...,0]),o[...,1],o[...,2]],-1)-lo)/st,0,np.array(G.shape)-1.001); i=q.astype(int); w=q-i; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+G[i[...,0]+a,i[...,1]+b,i[...,2]+c]*(w[...,0] if a else 1-w[...,0])*(w[...,1] if b else 1-w[...,1])*(w[...,2] if c else 1-w[...,2])
    r=r-.75*wob(o)-.10*np.sin(o[...,1]*3.1+o[...,2]); return r if old else r-.10*np.sin(o[...,0]*6.3+o[...,1]*4.1)*np.sin(o[...,1]*7.7+o[...,2]*3.3+1)
GRID=[None,None]
def measure(H):
    GRID[0]=lay(H,LN); GRID[1]=lay(H,LL)
def lay(H,LL):
    """signed distance to the hairline, laid out once in a box round the head"""
    F=H.F[H.skin[H.F[:,0]]]; B=BVHTree.FromPolygons([Vector(x) for x in H.P],[tuple(map(int,x)) for x in F]); C=[]
    for a in np.arange(0,180.1,.75):
        y=np.interp(a,AA,LL); d=np.array([np.sin(np.radians(a)),0,np.cos(np.radians(a))]); h=B.ray_cast(Vector(np.array([0,y,-1])+d*25),Vector(-d))
        if h[0]: C.append(h[0])
    C=np.array(C); C=np.concatenate([C[:-1]+(C[1:]-C[:-1])*t for t in (0,.25,.5,.75)]); lo=np.array([0,-9.,-14]); st=.4; g=np.stack(np.meshgrid(*[np.arange(l,u,st) for l,u in ((0,11.5),(-9,15),(-14,12.5))],indexing='ij'),-1); q=g.reshape(-1,3); D=np.concatenate([np.sqrt(((q[i:i+4000,None]-C[None])**2).sum(-1).min(1)) for i in range(0,len(q),4000)]); s=q[:,1]-np.interp(az(q),AA,LL); return (D*np.sign(s)).reshape(g.shape[:3]),lo,st
FA=[0,30,38,46,55,70,95,115,140,180]
def full(o):
    """0 = shaved close, 1 = full length: the fade. Lower limit and height change round the head"""
    a=az(o); return ss(np.interp(a,FA,[5,5,5.5,4.4,3.6,3.2,3.4,2.4,1.0,.2]),np.interp(a,FA,[8.6,8.8,10.2,10.6,10.8,10.8,10.6,10.2,9.6,9.2]),o[...,1]+.25*wob(o))
def grow(o):
    """the shaved part: 0 = bare skin shows through, 1 = as dark as the hair above"""
    a=az(o); lo=np.interp(a,FA,[4,4,4,3.4,3.4,3.2,3.6,2.4,1.0,.2]); return ss(lo-np.interp(a,FA,[1,1,1,3,4.4,4.8,3.4,4.6,5.2,5.4]),lo+1.4,o[...,1]+.4*wob(o))
def crn(o): return np.degrees(np.arccos(np.clip(unit(o-CEN)@CROWN,-1,1)))
def lflow(o):
    q=unit(o-CEN); f=unit(q*(q@CROWN)[...,None]-CROWN); front=ss(2,8,o[...,2])*ss(6,9.5,o[...,1]); sw=np.exp(-(crn(o)/20)**2)
    return f+1.25*sw[...,None]*np.cross(q,f)+np.array([-1.0,.2,0])*front[...,None]+np.array([0,-.35,-.25])*(ss(8,3,o[...,1])*ss(40,60,az(o)))[...,None]
HC=[((.215,.160,.113),(.32,.243,.172)),((.19,.141,.10),(.285,.215,.152)),((.235,.175,.123),(.355,.27,.191)),((.205,.153,.108),(.30,.227,.16))]
SHL=[(.205,.152,.106),(.265,.198,.138),(.23,.17,.119),(.315,.237,.166),(.18,.133,.093)]
BASE=(.215,.160,.115)      # middle brown of the locks
def comb1(o): return comb_(o,21,.55)
def comb_(o,sd=11,am=1.):
    """which way it is combed: from the crown outwards, at the front up and over to his left, in locks that wander"""
    q=unit(o-CEN); d=lflow(o); fr=ss(2.5,8.,o[...,2])*ss(5.5,9.,o[...,1]); d=unit(d)*(1-.45*fr[...,None])+np.array([.50,.05,.55])*fr[...,None]; s=np.cross(q,unit(d)); return unit(d)+s*(am*(.17*lum1(o,2.4,sd)+.07*lum1(o,1.1,sd+1))*ss(8,34,crn(o)))[...,None]
def leadhair(H,O):
    out=Out(); ear=lambda o: (np.abs(o[...,0])>8.3)&(o[...,1]<3.4)&(o[...,2]<1.5)&(o[...,2]>-4)
    p,o,n,t=patch(H,lambda o:(edge(o)>-3.)&(full(o)+grow(o)>-1)&~ear(o),0,True)
    # the mended scalp dips under the real skin in places: lift it back, or the locks there would be buried
    fs=H.F[H.skin[H.F[:,0]]]; B=BVHTree.FromPolygons([Vector(x) for x in H.Q],[tuple(map(int,x)) for x in fs]); mid=np.r_[p,p[t].mean(1)]; nm=np.r_[n,unit(n[t].mean(1))]; up=np.zeros(len(mid))
    for i,(a,b) in enumerate(zip(mid,nm)):
        z=B.ray_cast(Vector(a+b*.8),Vector(-b),1.6); up[i]=.8-z[3] if z[0] else 0
    h=np.clip(up[:len(p)],0,.6); np.maximum.at(h,t.ravel(),np.repeat(np.clip(up[len(p):],0,.6),3)); print('SCALP lifted',(h>.05).sum(),'most',h.max().round(2)); p=p+n*h[:,None]; S=Scalp(p,o,n,t,(0,1.5,-1.8),(8.2,10.,10.4))
    f=full(o); e=edge(o); a=az(o); g=grow(o); sd=ss(36,46,a); w=ss(-.15+.5*sd,.8+.5*sd,e)*~ear(o)*(1+1.1*np.exp(-(crn(o)/26)**2)); top=ss(.16,.62,f); hi=lambda q: full(q)**1.25*ss(-.3,2.6,edge(q))*(1-.45*np.exp(-(crn(q)/22)**2)); tu=lambda q: np.clip(1+.55*lum1(q,1.5,13)+.3*lum1(q,.7,14),.45,1.8)
    ins=lambda r,t: (edge(t)>-.75+1.0*ss(34,44,az(t)))|(edge(t)>edge(r)+.15)&(edge(r)>.3)
    # layers that lie along the head; length, lift and width run out evenly from the top down to the fade, so there is no step at the side
    top=ss(.02,.60,f); wid=lambda q:.10+.075*full(q); fe=ss(.35,2.1,e)*(1+.5*lum1(o,.7,19)).clip(.3,1.5); fe=np.where(a<46,fe,1); un=lambda q: np.clip(1+.22*lum1(q,1.7,13)+.12*lum1(q,.7,14),.65,1.35); bl=lambda q: .42+1.35*full(q)
    grow_locks(out,'layer 1',S,w*top*np.where(a<46,ss(.9,2.4,e),1),900,comb1,lambda q:bl(q),lambda q:wid(q)*1.9,lambda q:.10+.24*hi(q),[0,1,2,3,6],31,jit=.12,tilt=.06,seg=2,sink=.05,both=True,inside=ins)
    grow_locks(out,'layer 2',S,w*ss(.05,.80,f)*fe,1880,comb_,lambda q:bl(q)*1.08*np.clip(1+.35*lum1(q,.6,20),.6,1.4),wid,lambda q:.10+.35*hi(q)*un(q),[1,2,3,4,6,7],32,jit=.12,tilt=.08,seg=2,sink=.05,both=True,inside=ins)
    grow_locks(out,'layer 3',S,w*ss(.22,.92,f)*fe,1780,comb_,lambda q:bl(q)*1.08*np.clip(1+.35*lum1(q,.6,21),.6,1.4),lambda q:wid(q)*.9,lambda q:.12+.41*hi(q)*un(q),[2,3,4,5,7,8,9],33,jit=.13,tilt=.14,seg=2,sink=.05,both=True,inside=ins)
    # short fine hairs over the painted part: sparser and flatter downwards, then only stubble
    grow_locks(out,'sides',S,ss(.5,1.3,e)*~ear(o)*ss(.45,1.,g)*ss(.85,.35,f)*(.35+.65*ss(.0,.25,f)),3600,lflow,lambda q:.34+.95*full(q)+.10*grow(q),lambda q:.15+.10*full(q),lambda q:.06+.20*full(q),[8,9,8,9,10,11],34,jit=.14,tilt=.08,seg=1,sink=.025,inside=ins)
    # hairline: single fine hairs and thin strands of different length
    ln=np.clip(1+.9*lum1(o,.9,15),.15,2)*ss(54,42,a)
    grow_locks(out,'hairline',S,ss(.12,.6,e)*ss(2.2,.8,e)*ln,1000,comb_,lambda q:(.32+.62*full(q))*np.clip(1+.8*lum1(q,.35,16),.35,1.9),lambda q:np.full(len(q),.11),lambda q:.11+.12*full(q)*un(q),[10,11,12,12,13],36,jit=.26,tilt=.05,seg=2,sink=.02,inside=ins)
    # a few loose hairs so the outline is not drawn
    grow_locks(out,'loose',S,w*ss(.3,.8,f),260,comb_,lambda q:bl(q)*.9,lambda q:np.full(len(q),.13),lambda q:.08+.56*hi(q)*un(q),[10,11,12],37,jit=.32,tilt=.7,seg=2,sink=.0,rise=1.7,both=True,inside=ins)
    # the bought head has a pea-sized opening at the back of the skull: a small dark cover under the hair
    g=H.F[H.skin[H.F[:,0]]]; hl=fill(H.weld[g],H.Q[np.unique(H.weld,return_index=True)[1]]); fp=H.Q[np.unique(H.weld,return_index=True)[1]]
    for tr in hl:
        m=fp[tr].mean(0)
        if m[1]>0 and m[2]<-6: x,nn=S.near(m); s1=unit(np.cross(nn,[0,1.,0])); s2=np.cross(nn,s1); an=np.arange(12)*np.pi/6; q=np.r_[[x+nn*.03],[x+nn*.012+.42*(np.cos(b)*s1+np.sin(b)*s2) for b in an]]; q=np.array([S.near(v)[0]+nn*(.03 if i==0 else .015) for i,v in enumerate(q)]); out.add('cover',q,np.repeat(nn[None],13,0),np.array([1640,1760])/TX+np.r_[[[0,0]],np.c_[np.cos(an),np.sin(an)]*30/TX],np.array([(0,1+i,1+(i+1)%12) for i in range(12)])); break
    lashes(out,O,LASHU,LASHL,.52,.25); corners(out,H,O); K={}
    def locks(I,h):
        for i,(b,k) in enumerate(zip(BOX,KIND)): lock(I,h,b,k,BASE,70+i,i>=8)
        I[1680:1840,1560:1720]=(.205,.150,.105,1); h[:1024]*=.5; K['h']=h
    P=hairpics(HC,SHL,(.115,.08,.06),(.72,.53,.455),11,extra=locks); sheen(P['orm'],K['h']); return out,P
def corners(out,H,O):
    for s,a in O.items():
        ok=np.isfinite(a[1]); X=a[0][ok]; y=(a[1][ok][:4].mean()+a[2][ok][:4].mean())/2; x=X[0]; z=6.85+np.sqrt(max(1.32**2-x*x-y*y,.05)); ball(out,(s*(3.2+x-.02),y-.02,z-.09),(.22,.27,.15),CAR)
def leadskin(H,O):
    X=H.posmap(); c,n,k=maps('lead'); ok,old=mask_skin(X,c,k,None); Y=np.nan_to_num(X); jj,ii=np.mgrid[0:T,0:T]; ears=(ii>1225)&(jj>1290); isl=(jj>445)&(ii<1600)|(jj>870)
    hr=ok&(old>.02); hr=blur(hr.astype('f')[...,None],5)[...,0]>.05; e=edge(Y,True); f=full(Y); L=lum(c)
    k[...,2]=0; base=(.780,.588,.492); T0=tone(Y,base,[((.02,-.03,-.05),(4.6,-2.6,8),(2.4,1.8,3)),((.0,-.055,-.06),(0,-3.4,11),(1.7,1.6,2)),((.02,.035,.02),(0,5.5,8),(6,2.6,4)),((-.05,-.055,-.03),(3.2,-1.2,8),(1.5,.6,1.5))])
    jaw=ss(-3.4,-6.0,Y[...,1])*ss(-13.6,-11.4,Y[...,1])*ss(-1.5,3,Y[...,2]); side=ss(-2.4,-5.6,Y[...,1])*ss(1.0,3.0,Y[...,2])*ss(5.2,6.6,np.abs(Y[...,0])); be=np.clip(np.maximum(jaw,side*ss(-13.6,-11.4,Y[...,1])),0,1); T0=T0*(1-be[...,None]*np.array([.115,.085,.055])); neck=ss(-11.8,-14.5,Y[...,1]); T0=T0*(1-neck[...,None]*np.array([.085,.115,.13]))
    m0=ok&~ears&~hr; med=blur(c[...,:3]*m0[...,None],24)/np.maximum(blur(m0[...,None].astype('f'),24),.02); m=m0&(L>.80*lum(med)); lipz=(np.abs(Y[...,0])<3.1)&(np.abs(Y[...,1]+6.7)<1.35)&(Y[...,2]>6); m&=~lipz
    # skin under the old painted hair
    plain=ok&~ears&(hr|((Y[...,2]<-1)&(Y[...,1]>-7.5))|((e>-2.4)&(az(Y)>42)&(Y[...,1]>-3.6))|((az(Y)>47)&(np.abs(Y[...,1]+1.2)<2.4)&(Y[...,2]>-1))); plain|=ok&~ears&(Y[...,2]<-1); pw=np.maximum(blur((hr&~ears)[...,None].astype('f'),3),np.clip(2*blur(plain[...,None].astype('f'),14)-.35,0,1))*ok[...,None]*~ears[...,None]; pw=pw*np.where(Y[...,2]<1,ss(-16,-12,Y[...,1]),1)[...,None]; plain=pw[...,0]>.5; c[...,:3]=c[...,:3]*(1-pw)+T0*pw; bw=blur(((be>.05)&~lipz)[...,None].astype('f'),4)*blur((be*ok)[...,None],2); c[...,:3]=c[...,:3]*(1-bw)+bw*blur(c[...,:3],4); even(c,m|plain,T0,np.where(plain|(Y[...,2]<1),1.,.85)*np.ones((T,T),'f')); M=(ok&~ears)[...,None].astype('f'); M=blur(M,2)*M
    n[...,:3]=n[...,:3]*(1-pw)+pw*np.array([.5,.5,1.],'f'); k[...,:1]=k[...,:1]*(1-pw)+pw; despeck(n,M); ue=np.clip(1.3*g2(Y,(3.2,-1.75,8),(1.9,.75,1.8)),0,1); relax(n,.85*ue,3); c[...,:3]=c[...,:3]*(1-ue*.8)+ue*.8*blur(c[...,:3],4)
    rim=ears&ok&(np.abs(Y[...,0])>6.5)&((np.abs(Y[...,0])<8.05)&((Y[...,2]<-2.6)|(Y[...,1]<-2.1)&(Y[...,2]>-.4)&(np.abs(Y[...,0])<7.9))|(Y[...,1]>1.45)|((blur(ok.astype('f')[...,None],14)[...,0]<.93)&(Y[...,1]>.1))); er=(ears&(old>.03)|rim)[...,None]; er=np.clip(1.6*blur(er.astype('f'),5),0,1)*ears[...,None]*ok[...,None]; n[...,:3]=n[...,:3]*(1-er)+er*np.array([.5,.5,1.],'f'); c[...,:3]=c[...,:3]*(1-er)+er*(T0*.95)
    skintone(X,c,k,10,.56,1.1); lips(X,c,n,k,1.06,.32,.70,1.12,up=1.3,col=(.665,.430,.378),line=.40,amt=.70)
    brows(X,c,k,.80,lambda x,y: ss(.75,1.5,y+.10*(x-2)),tint=(.30,.22,.155)); eyelids(X,c,n,H.over)
    c[...,:3]*=1-.07*g2(Y,(3.2,-1.35,8),(1.5,.55,1.5))*np.array([.8,1,.9]); relax(n,.6*g2(Y,(3.0,-5.0,8.6),(1.3,2.0,2.2))+.55*g2(Y,(3.2,1.0,8.),(1.9,.6,1.4)))
    aa=az(Y); relax(n,(.75*ss(24,38,aa)*ss(98,84,aa)*ss(-1.2,-2.4,Y[...,1])*ss(-10.5,-8.5,Y[...,1])*ok*~ears)[...,None]); relax(n,(.7*ss(46,54,aa)*ss(90,78,aa)*ss(2.4,1.,Y[...,1])*ss(-4.,-2.,Y[...,1])*ok*~ears)[...,None])      # no carved hollow round the cheekbone
    nl=(1-np.exp(-(((np.abs(Y[...,0]))/2.6)**4+((Y[...,1]+6.75)/1.0)**4)))[...,None]; pores(c,n,k,M*nl,31,.8,5.5); shine(k,Y,M*nl*.85,.60,SPOTS)
    # hair painted on the skin: a shaved shadow in the fade, darker upwards, then hairs
    e=edge(Y); onsk=(ok&(~ears|((np.abs(Y[...,0])<8.85)&((Y[...,1]>1.1)|(Y[...,2]<-2.7))))).astype('f')*np.where(ears,np.maximum(ss(1.1,2.3,Y[...,1]),ss(-2.7,-3.5,Y[...,2])*(np.abs(Y[...,0])<8.6)),1); d=ss(-.3,1.3,e)*onsk; G_=grow(Y); G_=np.where(az(Y)<36,1,G_); D=d*G_**1.15; hb=np.array([.272,.217,.170],'f')*(1-f[...,None]*.22); c[...,:3]=c[...,:3]*(1-.86*D[...,None])+.86*D[...,None]*hb*(1+.12*noise(5,40)); k[...,1:2]=k[...,1:2]*(1-D[...,None])+.93*D[...,None]
    dens=(ss(-.45,.8,e)*onsk).astype('f'); am=.22+.78*G_; W=[tuple(1.02*v for v in q) for q in SHL]; WS=[(v[0]*.97,v[1]*1.08,v[2]*1.20) for v in W]
    hairs(c,n,k,X,lflow,dens*(1.25-f)*(.15+G_),46000,lambda q:.07+.10*grow(q)+.6*full(q),WS,41,.55,1,.25,amap=am,rough=.93,seam=H.own); hairs(c,n,k,X,lflow,dens*G_**2*ss(.6,.2,f)*(az(Y)>38),24000,.22,WS,43,.50,1,.22,amap=am,rough=.93,seam=H.own); hairs(c,n,k,X,lflow,dens*f*ss(.35,.65,f)*ss(.5,1.6,e),16000,.8,[(.195,.151,.115),(.215,.167,.127),(.180,.139,.106)],42,.9,2,.25,rough=.93,seam=H.own)
    hairs(c,n,k,X,lflow,ss(-.75,-.1,e)*ss(.9,.2,e)*onsk*ss(20,30,az(Y))*ss(70,58,az(Y))*ss(1.8,4.6,Y[...,1])*(.12+G_),1700,.28,W,44,.70,1,.34,amap=.25+.75*G_,rough=.93,seam=H.own)      # fine short hairs running out into the skin at the temple
    hairs(c,n,k,X,comb_,ss(-.55,.15,e)*ss(1.5,.5,e)*onsk*ss(44,34,az(Y))*np.clip(1+.8*lum1(Y,.8,17),.2,2),1500,lambda q:.30+.25*np.clip(lum1(q,.5,18),-.8,1.2),WS,45,.55,1,.35,amap=.30+.70*ss(-.4,.7,e),rough=.93,seam=H.own)      # the same at the forehead
    # light stubble: short, thin, uneven, lips and cheeks free
    sm=be*ss(3.2,1.2,((np.abs(Y[...,0])/6.8)**2+((Y[...,1]+3.2)/2.2)**2))*0+be; lipfree=1-np.exp(-((np.abs(Y[...,0])/2.7)**6+((Y[...,1]+6.75)/.95)**6)); mou=ss(-4.6,-5.1,Y[...,1])+ss(2.6,4.,np.abs(Y[...,0])); st=sm*lipfree*np.clip(mou,0,1)*ok*~ears*(.45+.55*g2(Y,(0,-9.6,9),(3.4,2.2,3.5))[...,0]+.35*g2(Y,(0,-5.4,10),(2.4,.7,2))[...,0]+.08*side); st=st*(1-ss(58,70,az(Y))*ss(-9.0,-10.2,Y[...,1])); st=st*ss(-12.6,-10.8,Y[...,1])*(1-.85*ss(-9.8,-11.,Y[...,1])*ss(8.,6.,Y[...,2]))*ss(-2.,2.5,Y[...,2])*(.7+.5*np.clip(noise(26,55)[...,0],-1,1)); down=lambda q: np.array([0,-1.,.15])*np.ones_like(q)
    hairs(c,n,k,X,down,np.clip(st,0,None),15000,.075,[(.34,.255,.195),(.40,.31,.24),(.29,.215,.165)],51,.46,1,.55,nb=.15)
    # ears: thin dark strokes of the old picture out; grey picture ground at the rims of the ear pieces replaced by their own skin
    eo=(ears&((np.abs(Y[...,0])>6.5)|~ok))[...,None]; it=(blur(ok[...,None].astype('f'),2)>.985)&eo
    for _ in range(2): b=blur(c[...,:3]*it,6)/np.maximum(blur(it.astype('f'),6),1e-3); z=(it&(Y[...,1:2]<1.9))*ss(.0,.5,Y[...,1:2]); c[...,:3]=c[...,:3]*(1-z)+z*np.maximum(c[...,:3],b*.97)
    wi=blur(it.astype('f'),4); b=blur(c[...,:3]*it,4)/np.maximum(wi,1e-3); z=((~it)&eo&(wi>.01)); c[...,:3]=np.where(z,b,c[...,:3])
    # carry the hair a few pixels past the edges of the picture's pieces, so no pale line shows at the seams
    o1=ok[...,None].astype('f'); wd=blur(o1,3); pd=(~ok&(wd[...,0]>.01)&(blur((D*ok)[...,None].astype('f'),3)[...,0]/np.maximum(wd[...,0],1e-3)>.04))
    for q in (c,n,k): v=blur(q[...,:3]*o1,3)/np.maximum(wd,1e-3); q[...,:3][pd]=v[pd]
    eyetile(c,k,O,(.375,.385,.365),(.14,.15,.15),(.83,.775,.70),.72,seed=3,depth=.30); clearlash(c); return dict(color=c,normal=n,orm=k)
def clearlash(c): b=np.s_[int(.21*T):int(.42*T),1608:T]; c[b][...,3]=0; c[int(.21*T)-0:int(.212*T),1608:T,3]=1
# ================================================================ driver
def lipd(o,p=1.): return ((np.abs(o[...,0])/3.05)**2.6+(np.abs(o[...,1]+7.0)/np.where(o[...,1]>-7,.68,1.12))**2.6)
def bwob(o): s=o[...,0]*1.1+o[...,2]*.7; return (.30*np.sin(s*1.9+.4)+.22*np.sin(s*4.3+1.1)+.14*np.sin(s*8.9+o[...,1]*2))*(.3+.7*ss(1.2,3.,np.abs(o[...,0])))
def bedge(o):
    """>0 inside the beard, about cm from its edge: cheeks, jaw, chin, moustache, not the lips"""
    x,y,z=np.moveaxis(o,-1,0); a=az(o); top=np.interp(a,[0,18,24,30,38,46,54,62,68,76,82],[-5.05,-5.0,-5.0,-5.6,-5.9,-5.3,-4.3,-2.0,.6,1.8,2.0]); u=top-y+bwob(o); lo=y+np.interp(a,[0,25,45,80],[12.9,12.6,11.9,11.2])+.5*bwob(o); bk=(82-a)*.14
    return np.minimum(np.minimum(u,lo),np.minimum(bk,np.where(z>5,(lipd(o)-1)*1.1,9)))
def dflow(o):
    x,y,z=np.moveaxis(o,-1,0); m=ss(-6.9,-6.3,y)*(z>7)*ss(4.2,3.0,np.abs(x)); s=np.tanh(x/.35); f=np.stack([.10*np.sin(y*1.3+x)-.12*s*ss(4,7,np.abs(x)),-np.ones_like(x),.25*ss(8,4,np.abs(x))],-1); g=np.stack([s*(.45+.35*np.clip(np.abs(x)/2.5,0,1)),-.8*np.ones_like(x),.1*np.ones_like(x)],-1); return f*(1-m[...,None])+g*m[...,None]
DC=[((.44,.414,.39),(.60,.574,.548)),((.38,.354,.33),(.52,.494,.468)),((.50,.474,.45),(.68,.654,.628)),((.33,.304,.28),(.46,.434,.41))]
def chin(o): return ss(-7.9,-9.6,o[...,1])*ss(5.6,2.6,np.abs(o[...,0]))*ss(3,7,o[...,2])
def driverhair(H,O):
    out=Out(); mst=lambda o: ss(-7.0,-6.2,o[...,1])*ss(3.8,2.6,np.abs(o[...,0]))*(o[...,2]>6)
    def thick(o): e=bedge(o); return -.09+ss(.2,1.4,e)*.36*chin(o)+mst(o)*ss(.05,.7,e)*.19
    def uvf(o): return np.stack([np.degrees(np.arctan2(o[...,0],o[...,2]+1))/360+.5,np.clip((2-o[...,1])/17,.004,.99)*.498],-1)
    b,o,t=shell(out,H,lambda o:bedge(o)>-.3,thick,uvf); p2,o2,n2,t2=patch(H,lambda o:bedge(o)>-.2,1)
    e=bedge(o2); ln=lambda q:.40+.16*ss(.2,1.6,bedge(q))+.42*chin(q)+.14*mst(q); wd=lambda q:.17+.07*ss(.2,1.5,bedge(q))+.06*chin(q); lf=lambda q:.07+.03*ss(.2,1.5,bedge(q))+.10*chin(q)+.06*mst(q); B=p2+n2*np.maximum(thick(o2),0)[:,None]; w=ss(-.15,.7,e)
    cards(out,'locks',B,o2,t2,w*(.42+1.1*chin(o2)+.12*ss(-7,-9.5,o2[:,1])),2700,dflow,ln,wd,lf,[1,2,3,3,4,5],uvbox,23,jit=.26,tilt=.14,sink=.14); cards(out,'locks',B,o2,t2,ss(-.25,.05,e)*ss(1.3,.5,e)+1e-9,800,dflow,lambda q:np.full(len(q),.40),lambda q:np.full(len(q),.20),lambda q:np.full(len(q),.07),[4,5,5],uvbox,24,jit=.42,sink=.04)
    cards(out,'locks',B,o2,t2,mst(o2)*ss(0,.4,e)+1e-9,230,dflow,lambda q:np.full(len(q),.72),lambda q:np.full(len(q),.28),lambda q:np.full(len(q),.17),[1,2,3,4],uvbox,25,jit=.22,sink=.05)
    lashes(out,O,LASHU,LASHL,.42,.2); corners(out,H,O); return out,hairpics(DC,[(.35,.325,.305),(.50,.475,.45),(.43,.405,.38),(.60,.575,.545),(.32,.295,.27)],(.19,.155,.13),(.63,.43,.36),21,n=(28,26,24,20,16,12),lashn=(34,15),wid=2.9)
def driverskin(H,O):
    X=H.posmap(); c,n,k=maps('driver'); Y=np.nan_to_num(X); ok=np.isfinite(X[...,0]); k[...,2]=0; L=lum(c); jj,ii=np.mgrid[0:T,0:T]; e=bedge(Y); face=ok&((jj>1020)&(ii<930)|(ii>930)&(ii<1330)&(jj>700)&(jj<1620)&(Y[...,2]>0)&(Y[...,1]<-.6))
    med=blur(c[...,:3]*ok[...,None],24)/np.maximum(blur(ok[...,None].astype('f'),24),.02); lipz=lipd(Y)<1.25; T0=tone(Y,(.740,.553,.458),[((.025,-.06,-.055),(4.5,-2.7,8.2),(2.3,1.5,3)),((.02,-.065,-.06),(0,-3.2,11),(1.9,1.7,2.2)),((-.05,-.06,-.03),(3.2,-1.3,8),(1.5,.6,1.5)),((-.05,-.05,-.05),(0,5,8.5),(8,1.6,4))])
    m=face&(L>.82*lum(med))&(e<-.2)&~lipz; even(c,m,T0,ss(-15,-12,Y[...,1])*.9); M=blur((ok&(ii<1330)&(e<.1)&~lipz)[...,None].astype('f'),2); despeck(n,M*.8)
    skintone(X,c,k,20,.58,.95); eyelids(X,c,n,H.over); lips(X,c,n,k,lipf=.86,dy=-.36,line=.40,col=(.62,.39,.335),amt=.55); relax(n,.5*g2(Y,(3.2,1.0,8.),(1.9,.6,1.4)))
    brows(X,c,k,.95,lambda x,y:1.+0*x,tint=(.36,.33,.295)); bb=((np.abs(Y[...,0])<6.4)&(Y[...,1]>.8)&(Y[...,1]<3.6)&(Y[...,2]>3)&(lum(c)<.42)&ok)[...,None].astype('f'); bb=blur(bb,.7); c[...,:3]=c[...,:3]*(1-bb)+bb*np.array([1.,.90,.80])*lum(c)[...,None]*1.32; sb=np.clip(1.5*g2(Y,(6.6,-1.5,2.2),(1.5,2.2,1.6)),0,1); c[...,:3]*=1-.17*sb; k[...,1:2]=np.maximum(k[...,1:2],.72*sb); c[...,:3]*=1-.06*g2(Y,(3.2,-1.35,8),(1.5,.6,1.5)); pores(c,n,k,M*(.10+.90*ss(-10,-8,Y[...,1]))[...,None],61,1.1,6.5); shine(k,Y,M*.85,.62,SPOTS)
    be=ss(.0,1.0,e)*ok; dk=(be*ss(.50,.34,L))[...,None]; c[...,:3]+=dk*.45*(np.array([.46,.43,.39],'f')-c[...,:3]); bq=(be*(.34+.56*ss(.0,.35,chin(Y))))[...,None]; c[...,:3]=c[...,:3]*(1-bq)+bq*np.array([.42,.392,.362]); G=[(.50,.475,.435),(.62,.595,.55),(.38,.355,.32),(.44,.415,.375)]
    hairs(c,n,k,X,dflow,ss(-.45,.35,e)*ok,9000,.42,G,62,.85,2,.40); eyetile(c,k,O,(.335,.415,.48),(.12,.145,.165),(.79,.73,.655),.62,brim=.04,pup=.20,seed=9,depth=.32); clearlash(c); return dict(color=c,normal=n,orm=k)
MAN=dict(lead=(leadskin,leadhair,(-6.6,.4)),driver=(driverskin,driverhair,(-6.96,.3)))
