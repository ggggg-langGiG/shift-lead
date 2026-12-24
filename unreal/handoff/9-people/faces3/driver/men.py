"""The two men: skin, eyes, mouth, hair, beard. All numbers that belong to one man stand here."""
from paint3 import *; from hair import *; import hair as hr
TX=2048
def uvbox(i): i=min(i,5); return (i*256+4)/TX,1026/TX,(i*256+252)/TX,2040/TX
LASHU=(1542/TX,1030/TX,2042/TX,1290/TX); LASHL=(1542/TX,1300/TX,2042/TX,1420/TX); CAR=(2025/TX,1700/TX)
def hairpics(cols,shell,lash,car,seed,n=(20,20,18,16,13,11,9),lashn=(46,20),wid=5.,extra=None,tip=1.4):
    """2048 picture of the extra piece: upper half = lying hair for the under-layer (repeats sideways), lower half = 7 locks, lashes, eye corner"""
    I=np.zeros((TX,TX,4),'f'); h=np.zeros((TX,TX),'f'); r=np.random.default_rng(seed); I[...,:3]=np.mean([c[0] for c in cols],0)
    N=42000; x,y=r.uniform(0,TX,N),r.uniform(-60,1024,N); a=r.normal(size=N)*.16; W=np.zeros((1024,TX+160,4),'f'); base=np.array(shell[0],'f')*1.05*(1+.07*noise(26,seed)[:1024,:]+.10*noise(8,seed+1)[:1024]); o,g=comb((1024,TX+160),x+80,y,lambda px,py:(np.sin(a+.35*np.sin(py/70+a*9)),np.ones(N)),r.uniform(60,150,N),shell[1:],seed,1); 
    o[:,80:160]=np.where(o[:,TX+80:TX+160,3:]>0,o[:,TX+80:TX+160],o[:,80:160]); o[:,TX:TX+80]=np.where(o[:,:80,3:]>0,o[:,:80],o[:,TX:TX+80]); o,g=o[:,80:TX+80],g[:,80:TX+80]; A=blur(o[...,3:],.6); I[:1024,:,:3]=base*(1-A)+blur(o[...,:3]*o[...,3:],.6)/np.maximum(A,1e-3)*A; I[:1024,:,3]=1
    h[:1024]=blur(g[...,None],.8)[...,0]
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
LA=[0,14,22,30,36,40,43,46,50,55,60,66,72,79,85,95,105,115,130,150,180]; LY=[8.35,8.5,8.9,9.3,9.2,8.2,6.8,5.1,3.5,2.1,.7,-.7,-1.6,-1.4,1.2,2.0,1.2,-.4,-2.9,-4.3,-4.8]
AA=np.arange(181.); LL=np.convolve(np.r_[np.full(3,LY[0]),np.interp(AA,LA,LY),np.full(3,LY[-1])],np.array([1,2,3,4,3,2,1])/16,'valid'); SL=np.sqrt(1+(np.gradient(LL)*6.7)**2)
def wob(o):  s=o[...,0]*1.0; return .20*np.sin(s*2.3+.6)+.14*np.sin(s*5.1+1.9)+.10*np.sin(s*9.7+o[...,1]*3)
def edge(o):
    """distance inside the hairline, cm along the skin"""
    G,lo,st=GRID; q=np.clip((np.stack([np.abs(o[...,0]),o[...,1],o[...,2]],-1)-lo)/st,0,np.array(G.shape)-1.001); i=q.astype(int); w=q-i; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+G[i[...,0]+a,i[...,1]+b,i[...,2]+c]*(w[...,0] if a else 1-w[...,0])*(w[...,1] if b else 1-w[...,1])*(w[...,2] if c else 1-w[...,2])
    return r-.75*wob(o)-.10*np.sin(o[...,1]*3.1+o[...,2])
GRID=None
def measure(H):
    """signed distance to the hairline, laid out once in a box round the head"""
    global GRID
    F=H.F[H.skin[H.F[:,0]]]; B=BVHTree.FromPolygons([Vector(x) for x in H.P],[tuple(map(int,x)) for x in F]); C=[]
    for a in np.arange(0,180.1,.75):
        y=np.interp(a,AA,LL); d=np.array([np.sin(np.radians(a)),0,np.cos(np.radians(a))]); h=B.ray_cast(Vector(np.array([0,y,-1])+d*25),Vector(-d))
        if h[0]: C.append(h[0])
    C=np.array(C); C=np.concatenate([C[:-1]+(C[1:]-C[:-1])*t for t in (0,.25,.5,.75)]); lo=np.array([0,-9.,-14]); st=.4; g=np.stack(np.meshgrid(*[np.arange(l,u,st) for l,u in ((0,11.5),(-9,15),(-14,12.5))],indexing='ij'),-1); q=g.reshape(-1,3); D=np.concatenate([np.sqrt(((q[i:i+4000,None]-C[None])**2).sum(-1).min(1)) for i in range(0,len(q),4000)]); s=q[:,1]-np.interp(az(q),AA,LL); GRID=((D*np.sign(s)).reshape(g.shape[:3]),lo,st)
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
WHO_=(1560,1500,440)      # the whorl in the hair picture: x, y, size
def whorl(I,h):
    """a soft spiral for the under-layer round the crown, so that no lines run into one point"""
    x0,y0,S=WHO_; r=np.random.default_rng(5); c=S/2; N=15000; a=r.uniform(0,2*np.pi,N); d=c*1.35*np.sqrt(r.uniform(0,1,N)); x,y=c+d*np.cos(a),c+d*np.sin(a); j=r.normal(size=N)*.30+r.normal(size=N)*1.0*np.exp(-(d/60)**2)
    def fld(px,py):
        u,v=px-c-6*np.sin(py/40),py-c+5*np.cos(px/33); m=np.hypot(u,v)+1e-6; b=.95*np.exp(-(m/150)**2)*ss(0,45,m)+j; return (u*np.cos(b)-v*np.sin(b))/m,(u*np.sin(b)+v*np.cos(b))/m
    o,g=comb((S,S),x,y,fld,r.uniform(34,80,N),SHL,6,1); A=blur(o[...,3:],.7); base=np.array(SHL[0],'f')*(1+.10*noise(12,8)[:S,:S]); I[y0:y0+S,x0:x0+S,:3]=base*(1-A)+blur(o[...,:3]*o[...,3:],.7)/np.maximum(A,1e-3)*A; I[y0:y0+S,x0:x0+S,:3]*=I[200:700,:,:3].mean((0,1))/I[y0:y0+S,x0:x0+S,:3].mean((0,1)); I[y0:y0+S,x0:x0+S,3]=1; h[y0:y0+S,x0:x0+S]=blur(g[...,None],.9)[...,0]*.6
def leadhair(H,O):
    out=Out()
    def thick(o): e=edge(o); f=full(o); s=ss(.10,.38,f)*ss(.15,1.0,e); return -.09+.12*s+(.66+.07*np.sin(o[...,0]*2.1+o[...,2]*1.3)+.05*np.sin(o[...,0]*3.7-o[...,2]*2.9+1))*f**1.45*ss(.3,3.0,e)*s
    def uvf(o): d=unit(o-CEN); return np.stack([(np.arctan2(d@E1,d@E2)/2/np.pi+.5)*2,np.clip(crn(o)/125,0.004,.99)*.498],-1)
    def cap(o): d=unit(o-CEN); u,v=d@E1,d@E2; m=np.hypot(u,v)+1e-9; r=crn(o)/26*.5; return np.stack([(WHO_[0]+WHO_[2]*(.5+r*u/m))/TX,(WHO_[1]+WHO_[2]*(.5+r*v/m))/TX],-1)
    ear=lambda o: (np.abs(o[...,0])>8.3)&(o[...,1]<3.4)&(o[...,2]<1.5)&(o[...,2]>-4)
    b,o,t=shell(out,H,lambda o:(edge(o)>-.2)&(full(o)>.05)&~ear(o),thick,uvf,fix=True,per=2.,cap=(lambda o:crn(o)<23,cap))
    f=full(o); e=edge(o); a=az(o); fr=ss(46,34,a)*ss(2.6,.2,e); top=ss(.45,.9,f)
    ln=lambda q: .22+1.9*full(q)**1.3; wd=lambda q: .20+.30*full(q); lf=lambda q: .02+.05*full(q)+.12*ss(44,30,az(q))*ss(2.6,.3,edge(q))
    w=np.clip(ss(-.1,.5,e),0,1)
    cards(out,'locks',b,o,t,w*top,1850,lflow,ln,wd,lf,[1,1,2,2,3],uvbox,3,tilt=.07,jit=.30,seg=2)
    cards(out,'locks',b,o,t,ss(.0,.30,f)*w*ss(.75,.5,f),2100,lflow,ln,wd,lambda q:np.full(len(q),.03),[2,3,3,4,4],uvbox,4,jit=.26,tilt=.08,seg=1,sink=.08)
    cards(out,'locks',b,o,t,w*fr,330,lflow,lambda q:np.full(len(q),1.5),lambda q:np.full(len(q),.40),lambda q:np.full(len(q),.17),[2,3,4,5],uvbox,5,jit=.42,tilt=.06,seg=2)
    cards(out,'locks',b,o,t,ss(33,24,crn(o))*(crn(o)<33)+1e-9,400,lflow,lambda q:np.full(len(q),1.3),lambda q:np.full(len(q),.42),lambda q:np.full(len(q),.05),[1,2,2,3],uvbox,7,jit=.45,tilt=.06,seg=2,sink=.05)
    lashes(out,O,LASHU,LASHL,.52,.25); corners(out,H,O); P=hairpics(HC,SHL,(.115,.08,.06),(.72,.53,.455),11,n=(30,29,27,24,20,16),wid=3.0,extra=whorl); return out,P
def corners(out,H,O):
    for s,a in O.items():
        ok=np.isfinite(a[1]); X=a[0][ok]; y=(a[1][ok][:4].mean()+a[2][ok][:4].mean())/2; x=X[0]; z=6.85+np.sqrt(max(1.32**2-x*x-y*y,.05)); ball(out,(s*(3.2+x-.02),y-.02,z-.09),(.22,.27,.15),CAR)
def leadskin(H,O):
    X=H.posmap(); c,n,k=maps('lead'); ok,old=mask_skin(X,c,k,None); Y=np.nan_to_num(X); jj,ii=np.mgrid[0:T,0:T]; ears=(ii>1225)&(jj>1290); isl=(jj>445)&(ii<1600)|(jj>870)
    hr=ok&(old>.02); hr=blur(hr.astype('f')[...,None],5)[...,0]>.05; e=edge(Y); f=full(Y); L=lum(c)
    k[...,2]=0; base=(.780,.588,.492); T0=tone(Y,base,[((.02,-.03,-.05),(4.6,-2.6,8),(2.4,1.8,3)),((.0,-.055,-.06),(0,-3.4,11),(1.7,1.6,2)),((.02,.035,.02),(0,5.5,8),(6,2.6,4)),((-.05,-.055,-.03),(3.2,-1.2,8),(1.5,.6,1.5))])
    jaw=ss(-3.4,-6.0,Y[...,1])*ss(-13.6,-11.4,Y[...,1])*ss(-1.5,3,Y[...,2]); side=ss(-2.4,-5.6,Y[...,1])*ss(1.0,3.0,Y[...,2])*ss(5.2,6.6,np.abs(Y[...,0])); be=np.clip(np.maximum(jaw,side*ss(-13.6,-11.4,Y[...,1])),0,1); T0=T0*(1-be[...,None]*np.array([.115,.085,.055])); neck=ss(-11.8,-14.5,Y[...,1]); T0=T0*(1-neck[...,None]*np.array([.085,.115,.13]))
    m0=ok&~ears&~hr; med=blur(c[...,:3]*m0[...,None],24)/np.maximum(blur(m0[...,None].astype('f'),24),.02); m=m0&(L>.80*lum(med)); lipz=(np.abs(Y[...,0])<3.1)&(np.abs(Y[...,1]+6.7)<1.35)&(Y[...,2]>6); m&=~lipz
    # skin under the old painted hair
    plain=ok&~ears&(hr|((Y[...,2]<-1)&(Y[...,1]>-7.5))|((e>-2.4)&(az(Y)>42)&(Y[...,1]>-3.6))|((az(Y)>47)&(np.abs(Y[...,1]+1.2)<2.4)&(Y[...,2]>-1))); plain|=ok&~ears&(Y[...,2]<-1); pw=np.maximum(blur((hr&~ears)[...,None].astype('f'),3),np.clip(2*blur(plain[...,None].astype('f'),14)-.35,0,1))*ok[...,None]*~ears[...,None]; pw=pw*np.where(Y[...,2]<1,ss(-16,-12,Y[...,1]),1)[...,None]; plain=pw[...,0]>.5; c[...,:3]=c[...,:3]*(1-pw)+T0*pw; bw=blur(((be>.05)&~lipz)[...,None].astype('f'),4)*blur((be*ok)[...,None],2); c[...,:3]=c[...,:3]*(1-bw)+bw*blur(c[...,:3],4); even(c,m|plain,T0,np.where(plain|(Y[...,2]<1),1.,.85)*np.ones((T,T),'f')); M=(ok&~ears)[...,None].astype('f'); M=blur(M,2)*M
    n[...,:3]=n[...,:3]*(1-pw)+pw*np.array([.5,.5,1.],'f'); k[...,:1]=k[...,:1]*(1-pw)+pw; despeck(n,M); ue=np.clip(1.3*g2(Y,(3.2,-1.75,8),(1.9,.75,1.8)),0,1); relax(n,.85*ue,3); c[...,:3]=c[...,:3]*(1-ue*.8)+ue*.8*blur(c[...,:3],4)
    er=(ears&(old>.03))[...,None]; er=np.clip(5*blur(er.astype('f'),7),0,1)*ears[...,None]*ok[...,None]; n[...,:3]=n[...,:3]*(1-er)+er*np.array([.5,.5,1.],'f'); c[...,:3]=c[...,:3]*(1-er)+er*(T0*.95)
    skintone(X,c,k,10,.56,1.1); lips(X,c,n,k,1.06,.32,.70,1.12,up=1.3,col=(.665,.430,.378),line=.40,amt=.70)
    brows(X,c,k,.80,lambda x,y: ss(.75,1.5,y+.10*(x-2)),tint=(.30,.22,.155)); eyelids(X,c,n,H.over)
    c[...,:3]*=1-.07*g2(Y,(3.2,-1.35,8),(1.5,.55,1.5))*np.array([.8,1,.9]); relax(n,.6*g2(Y,(3.0,-5.0,8.6),(1.3,2.0,2.2))+.55*g2(Y,(3.2,1.0,8.),(1.9,.6,1.4)))
    nl=(1-np.exp(-(((np.abs(Y[...,0]))/2.6)**4+((Y[...,1]+6.75)/1.0)**4)))[...,None]; pores(c,n,k,M*nl,31,.8,5.5); shine(k,Y,M*nl*.85,.60,SPOTS)
    # hair painted on the skin: a shaved shadow in the fade, darker upwards, then hairs
    onsk=(ok&(~ears|((np.abs(Y[...,0])<8.75)&(Y[...,1]>1.4)))).astype('f'); d=ss(-.3,1.3,e)*onsk; G_=grow(Y); G_=np.where(az(Y)<36,1,G_); D=d*G_**1.15; hb=np.array([.255,.190,.133],'f'); c[...,:3]=c[...,:3]*(1-.86*D[...,None])+.86*D[...,None]*hb*(1+.12*noise(5,40)); k[...,1:2]=k[...,1:2]*(1-D[...,None])+.93*D[...,None]
    dens=(ss(-.45,.8,e)*onsk).astype('f'); am=.22+.78*G_; W=[tuple(1.02*v for v in q) for q in SHL]
    hairs(c,n,k,X,lflow,dens*(1.25-f)*(.15+G_),46000,lambda q:.07+.10*grow(q)+.6*full(q),W,41,.55,1,.25,amap=am,rough=.93); hairs(c,n,k,X,lflow,dens*G_**2*ss(.6,.2,f)*(az(Y)>38),24000,.22,W,43,.50,1,.22,amap=am,rough=.93); hairs(c,n,k,X,lflow,dens*f,16000,.8,W,42,.9,2,.25,rough=.93)
    # light stubble: short, thin, uneven, lips and cheeks free
    sm=be*ss(3.2,1.2,((np.abs(Y[...,0])/6.8)**2+((Y[...,1]+3.2)/2.2)**2))*0+be; lipfree=1-np.exp(-((np.abs(Y[...,0])/2.7)**6+((Y[...,1]+6.75)/.95)**6)); mou=ss(-4.6,-5.1,Y[...,1])+ss(2.6,4.,np.abs(Y[...,0])); st=sm*lipfree*np.clip(mou,0,1)*ok*~ears*(.45+.55*g2(Y,(0,-9.6,9),(3.4,2.2,3.5))[...,0]+.35*g2(Y,(0,-5.4,10),(2.4,.7,2))[...,0]+.08*side); st=st*ss(-12.6,-10.8,Y[...,1])*(1-.85*ss(-9.8,-11.,Y[...,1])*ss(8.,6.,Y[...,2]))*ss(-2.,2.5,Y[...,2])*(.7+.5*np.clip(noise(26,55)[...,0],-1,1)); down=lambda q: np.array([0,-1.,.15])*np.ones_like(q)
    hairs(c,n,k,X,down,np.clip(st,0,None),15000,.075,[(.34,.255,.195),(.40,.31,.24),(.29,.215,.165)],51,.46,1,.55,nb=.15)
    # carry the hair a few pixels past the edges of the picture's pieces, so no pale line shows at the seams
    o1=ok[...,None].astype('f'); wd=blur(o1,3); pd=(~ok&(wd[...,0]>.01)&(blur((D*ok)[...,None].astype('f'),3)[...,0]/np.maximum(wd[...,0],1e-3)>.04))
    for q in (c,n,k): v=blur(q[...,:3]*o1,3)/np.maximum(wd,1e-3); q[...,:3][pd]=v[pd]
    eyetile(c,k,O,(.375,.385,.365),(.14,.15,.15),(.83,.775,.70),.72,seed=3,depth=.30); clearlash(c); return dict(color=c,normal=n,orm=k)
def clearlash(c): b=np.s_[int(.21*T):int(.42*T),1608:T]; c[b][...,3]=0; c[int(.21*T)-0:int(.212*T),1608:T,3]=1
# ================================================================ driver
def lipd(o,p=1.): return ((np.abs(o[...,0])/3.05)**2.6+(np.abs(o[...,1]+7.0)/np.where(o[...,1]>-7,.68,1.12))**2.6)
def bwob(o): s=o[...,0]*1.1+o[...,2]*.7; return (.30*np.sin(s*1.9+.4)+.22*np.sin(s*4.3+1.1)+.14*np.sin(s*8.9+o[...,1]*2))*(.3+.7*ss(1.2,3.,np.abs(o[...,0])))
def bedge(o,skin=False):
    """>0 inside the beard, about cm from its edge: cheeks, jaw, chin, moustache, not the lips"""
    x,y,z=np.moveaxis(o,-1,0); a=az(o); top=np.interp(a,[0,18,24,30,38,46,54,62,68,76,82],[-5.05,-5.0,-5.0,-5.6,-5.9,-5.3,-4.3,-2.0,1.6,2.6,2.6]); top=np.interp(a,[0,18,24,30,38,46,54,62,68,76,82],[-5.05,-5.0,-5.0,-5.6,-5.9,-5.3,-4.3,-2.0,.6,1.8,2.0]) if skin else top; u=top-y+bwob(o); lo=y+np.interp(a,[0,25,45,80],[12.9,12.6,11.9,11.2])+.5*bwob(o); bk=(82-a)*.14 if skin else (78.5-a)*.16+.35*lump(o,.9,12)+.2*lump(o,.45,13); bk=bk if skin else np.where(y>-4.2,np.minimum(bk,(75.8-a)*.2),bk)
    return np.minimum(np.minimum(u,lo),np.minimum(bk,np.where(z>5,(lipd(o)-1)*1.1,9)))
def lump(o,size,seed):
    """uneven smooth noise in space, about -1..1, lumps of 'size' cm"""
    G=np.random.default_rng(seed).uniform(-1,1,(24,24,24)); q=np.asarray(o,float)/size+100; i=np.floor(q).astype(int); w=q-i; w=w*w*(3-2*w); r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+G[(i[...,0]+a)%24,(i[...,1]+b)%24,(i[...,2]+c)%24]*(w[...,0] if a else 1-w[...,0])*(w[...,1] if b else 1-w[...,1])*(w[...,2] if c else 1-w[...,2])
    return r*1.5
def nosez(o): return ss(-6.7,-6.1,o[...,1])*ss(4.2,3.4,np.abs(o[...,0]))*(o[...,2]>5)
def rough(o):
    """bedge with an untrimmed border: bays 0.5-1 cm deep, tongues and small nicks. Under the nose and at the lips it only recedes"""
    r=np.clip(1.75*lump(o,1.35,1)+.75*lump(o,.7,2)+.30*lump(o,.38,3)-.42,-1.5,.75); q=np.maximum(nosez(o),np.where(o[...,2]>5,ss(2.6,1.3,lipd(o)),0)); r=r*(1-q)+q*.75*np.clip(1.1*lump(o,.55,9)+.5*lump(o,.3,10)-.1,-.8,.12); b=bedge(o); sb=ss(60,66,az(o))*ss(-2.6,-1.4,o[...,1]); return np.minimum(b+r*(1-.75*sb),b+.42)
def gaps(o):
    """thin spots: many near the border, a few faint ones further in"""
    g=.7*lump(o,.8,4)+.5*lump(o,.42,5); q=np.where(o[...,2]>5,ss(1.3,2.2,lipd(o)),1); return np.clip(1-q*ss(-.05,.4,g)*(.95*ss(2.4,.8,rough(o))+.40*(1-chin(o))),.04,1)
def tuft(o): return np.clip(.95+1.15*lump(o,.8,6)+.55*lump(o,.42,7),.3,2.4)
def dflow(o):
    x,y,z=np.moveaxis(o,-1,0); m=ss(-6.9,-6.3,y)*(z>7)*ss(4.2,3.0,np.abs(x)); s=np.tanh(x/.35); f=np.stack([.10*np.sin(y*1.3+x)-.12*s*ss(4,7,np.abs(x)),-np.ones_like(x),.25*ss(8,4,np.abs(x))],-1); g=np.stack([s*(.45+.35*np.clip(np.abs(x)/2.5,0,1)),-.8*np.ones_like(x),.1*np.ones_like(x)],-1); return f*(1-m[...,None])+g*m[...,None]
DC=[((.44,.414,.39),(.60,.574,.548)),((.38,.354,.33),(.52,.494,.468)),((.50,.474,.45),(.68,.654,.628)),((.33,.304,.28),(.46,.434,.41))]
def chin(o): return ss(-7.9,-9.6,o[...,1])*ss(5.6,2.6,np.abs(o[...,0]))*ss(3,7,o[...,2])
def driverhair(H,O):
    out=Out(); mst=lambda o: ss(-7.0,-6.2,o[...,1])*ss(3.8,2.6,np.abs(o[...,0]))*(o[...,2]>6)
    def thick(o): e=bedge(o); return -.09+ss(.2,1.4,e)*.36*chin(o)+mst(o)*ss(.05,.7,e)*.19
    def uvf(o): return np.stack([np.degrees(np.arctan2(o[...,0],o[...,2]+1))/360+.5,np.clip((2-o[...,1])/17,.004,.99)*.498],-1)
    # no closed under-layer here: its fine picture turned into one flat grey patch at talking distance (small copies of the picture). The locks stand on the painted skin, as on the cheeks
    p2,o2,n2,t2=patch(H,lambda o:bedge(o)>-1.2,1)
    e=rough(o2); ln=lambda q:(.36+.16*ss(.2,1.6,bedge(q))+.42*chin(q)+.14*mst(q))*(.72+.28*tuft(q)); wd=lambda q:.17+.07*ss(.2,1.5,bedge(q))+.06*chin(q); lf=lambda q:(.07+.03*ss(.2,1.5,bedge(q))+.10*chin(q)+.06*mst(q))*tuft(q); B=p2+n2*np.maximum(thick(o2),0)[:,None]; w=ss(-.15,1.3,e)*gaps(o2); lip=lambda q:np.where(q[...,2]>5,ss(1.25,1.6,lipd(q)),1.)*np.where((np.abs(q[...,0])<4.2)&(q[...,2]>5),ss(-5.6,-6.2,q[...,1]),1.)      # none on the lips or at the nostrils
    cards(out,'locks',B,o2,t2,w*(.42+.45*ss(50,60,az(o2))+1.1*chin(o2)+.12*ss(-7,-9.5,o2[:,1])),3900,dflow,ln,wd,lf,[1,2,3,3,4,5],uvbox,23,jit=.26,tilt=.14,sink=.22); cards(out,'locks',B,o2,t2,ss(-.15,.35,e)*ss(1.5,.5,e)*gaps(o2),620,dflow,lambda q:np.full(len(q),.40),lambda q:np.full(len(q),.20),lambda q:np.full(len(q),.07),[4,5,5],uvbox,24,jit=.42,sink=.04)
    cards(out,'locks',B,o2,t2,mst(o2)*ss(0,.4,e)+1e-9,230,dflow,lambda q:np.full(len(q),.72),lambda q:np.full(len(q),.28),lambda q:np.full(len(q),.17),[1,2,3,4],uvbox,25,jit=.22,sink=.05)
    # stray hairs past the border and off the outline of jaw and neck
    cards(out,'stray',B,o2,t2,(ss(-.38,.05,e)**1.3*ss(.9,.1,e)*lip(o2))*(az(o2)<77)*(o2[:,1]<1.6),480,dflow,lambda q:(.30+.20*tuft(q))*(.45+.55*ss(-.35,.3,rough(q))),lambda q:.075+.055*ss(-.35,.3,rough(q)),lambda q:.05+.07*tuft(q),[4,5,5],uvbox,26,jit=.62,sink=.03,seg=1,both=True)
    cards(out,'stray',B,o2,t2,ss(.1,.8,e)*ss(-6.5,-9.5,o2[:,1])*tuft(o2)**2+1e-9,700,dflow,lambda q:(.34+.30*chin(q))*(.6+.45*tuft(q)),lambda q:.13+.05*tuft(q),lambda q:(.12+.10*chin(q))*tuft(q),[3,4,5],uvbox,27,jit=.45,tilt=.8,sink=.05,seg=1,both=True)
    lashes(out,O,LASHU,LASHL,.42,.2); corners(out,H,O); return out,hairpics(DC,[(.35,.325,.305),(.50,.475,.45),(.43,.405,.38),(.60,.575,.545),(.32,.295,.27)],(.19,.155,.13),(.63,.43,.36),21,n=(28,26,24,20,16,12),lashn=(34,15),wid=4.0,tip=2.0)
def driverskin(H,O):
    X=H.posmap(); c,n,k=maps('driver'); Y=np.nan_to_num(X); ok=np.isfinite(X[...,0]); k[...,2]=0; L=lum(c); jj,ii=np.mgrid[0:T,0:T]; e=bedge(Y,True); face=ok&((jj>1020)&(ii<930)|(ii>930)&(ii<1330)&(jj>700)&(jj<1620)&(Y[...,2]>0)&(Y[...,1]<-.6))
    med=blur(c[...,:3]*ok[...,None],24)/np.maximum(blur(ok[...,None].astype('f'),24),.02); lipz=lipd(Y)<1.25; T0=tone(Y,(.740,.553,.458),[((.025,-.06,-.055),(4.5,-2.7,8.2),(2.3,1.5,3)),((.02,-.065,-.06),(0,-3.2,11),(1.9,1.7,2.2)),((-.05,-.06,-.03),(3.2,-1.3,8),(1.5,.6,1.5)),((-.05,-.05,-.05),(0,5,8.5),(8,1.6,4))])
    m=face&(L>.82*lum(med))&(e<-.2)&~lipz; even(c,m,T0,ss(-15,-12,Y[...,1])*.9); M=blur((ok&(ii<1330)&(e<.1)&~lipz)[...,None].astype('f'),2); despeck(n,M*.8)
    skintone(X,c,k,20,.58,.95); eyelids(X,c,n,H.over); lips(X,c,n,k,lipf=.86,dy=-.36,line=.40,col=(.62,.39,.335),amt=.55); relax(n,.5*g2(Y,(3.2,1.0,8.),(1.9,.6,1.4)))
    brows(X,c,k,.95,lambda x,y:1.+0*x,tint=(.36,.33,.295)); bb=((np.abs(Y[...,0])<6.4)&(Y[...,1]>.8)&(Y[...,1]<3.6)&(Y[...,2]>3)&(lum(c)<.42)&ok)[...,None].astype('f'); bb=blur(bb,.7); c[...,:3]=c[...,:3]*(1-bb)+bb*np.array([1.,.90,.80])*lum(c)[...,None]*1.32; sb=np.clip(1.5*g2(Y,(6.6,-1.5,2.2),(1.5,2.2,1.6)),0,1); c[...,:3]*=1-.17*sb; k[...,1:2]=np.maximum(k[...,1:2],.72*sb); c[...,:3]*=1-.06*g2(Y,(3.2,-1.35,8),(1.5,.6,1.5)); pores(c,n,k,M*(.10+.90*ss(-10,-8,Y[...,1]))[...,None],61,1.1,6.5); shine(k,Y,M*.85,.62,SPOTS)
    e=rough(Y); be=ss(-.1,1.5,e)*ok*(.12+.88*gaps(Y))*(1-.45*ss(52,60,az(Y))); dk=(be*ss(.50,.34,L))[...,None]; c[...,:3]+=dk*.45*(np.array([.46,.43,.39],'f')-c[...,:3]); bq=(be*(.34+.56*ss(.0,.35,chin(Y))))[...,None]; c[...,:3]=c[...,:3]*(1-bq)+bq*np.array([.42,.392,.362]); G=[(.50,.475,.435),(.62,.595,.55),(.38,.355,.32),(.44,.415,.375)]
    pc=slope(X,dflow(Y))[2]; lo=(pc>8)&(pc<36); wh=((ss(-.30,.55,e)*gaps(Y)+.05*ss(-.40,-.1,e)*np.where(Y[...,2]>5,ss(1.25,1.6,lipd(Y)),1.)*(az(Y)<90)*(Y[...,1]<1.)*np.where((np.abs(Y[...,0])<4.2)&(Y[...,2]>5),ss(-5.6,-6.2,Y[...,1]),1.))*ok)
    # one pixel is twice as wide on the picture pieces of the rear jaw and sideburn (24 instead of 49 per cm): there half the stroke width, or the hairs become pale flakes
    fr=(wh*lo)[pc>8]/pc[pc>8]**2; al=wh[pc>8]/pc[pc>8]**2; fr=float(fr.sum()/al.sum()); print('low part of the painted beard',round(fr,2)); near=.35+.65*ss(-.35,.5,e); Gs=[tuple(.78*np.array(q)+.22*np.array([.44,.415,.38])) for q in G]
    hairs(c,n,k,X,dflow,wh*~lo,int(9300*(1-fr)),.42,G,62,.85,2,.40,amap=near); hairs(c,n,k,X,dflow,wh*lo*ss(-.3,1.0,e),int(9300*fr*1.12),.58,Gs,63,.80,1,.24,nb=.3,amap=near); eyetile(c,k,O,(.335,.415,.48),(.12,.145,.165),(.79,.73,.655),.62,brim=.04,pup=.20,seed=9,depth=.32); clearlash(c); return dict(color=c,normal=n,orm=k)
MAN=dict(lead=(leadskin,leadhair,(-6.6,.4)),driver=(driverskin,driverhair,(-6.96,.3)))
