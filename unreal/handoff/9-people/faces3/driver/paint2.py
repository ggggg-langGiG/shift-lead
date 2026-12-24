"""Touch-ups of the head pictures (2048). X = the place on the OLD head every pixel shows, so everything is painted by place, not by eye."""
from lib import *
T=2048; UP=np.array([.299,.587,.114],'f')
def noise(s,seed,rng=None):
    f=max(1,int(s/3)); n=np.random.default_rng(seed).normal(size=(T//f+(T%f>0),)*2+(1,)).astype('f'); n=blur(n,max(1.,s/f)); n=(n-n.mean())/n.std(); return sample(n,*np.meshgrid(np.arange(T)/f,np.arange(T)/f)) if f>1 else n
def g2(X,c,r,mir=True):
    x=np.abs(X[...,0]) if mir else X[...,0]; return np.exp(-(((x-c[0])/r[0])**2+((X[...,1]-c[1])/r[1])**2+((X[...,2]-c[2])/r[2])**2))[...,None]
def maps(who): return [load(f'{TEX}/{who}-head-{k}.png') for k in ('color','normal','orm')]
def lum(c): return c[...,:3]@UP
def lashes(c,seed,col=(.10,.08,.07),n=95,reach=.42):
    """short fine lashes growing out of one thin dark line; the lower card stays empty"""
    x0,x1,y0,y1=1618,2028,1236,820; a=np.zeros((T,T),'f'); r=np.random.default_rng(seed); H=2048*(.396-.233); yb=.396*T
    # v in the glb runs downwards: root .396, tip .233
    for i in range(n):
        u=r.uniform(.03,.97); L=H*reach*(.55+.45*np.sin(np.pi*u))*r.uniform(.75,1.05); px=x0+u*(x1-x0)+6; lean=(u-.5)*34+r.normal()*4
        for t in np.linspace(0,1,int(L*1.5)):
            y=yb-t*L; x=px+lean*t*t; w=2.6*(1-t)**.8+.5; i0=int(x-w); 
            for q in range(i0,int(x+w)+1): 
                if x0-8<q<x1+8: a[int(y),q]=max(a[int(y),q],1.)
    a[int(yb-.10*H):int(yb)+8,x0-8:x1+10]=1.
    b=np.s_[int(.21*T):int(.415*T),x0-10:T]; c[b][...,3]=a[b]; c[b][...,:3]=col
def eyelids(X,c,n,over,heal=1.):
    """skin round the eyes: flakes left by the bake smoothed out; the wet rim of the lids: no bright line, a soft dark lash line above"""
    ok=np.isfinite(X[...,:1]).astype('f'); X=np.nan_to_num(X,nan=-99); d=X-np.array([3.2,0,6.85]); d[...,0]=np.abs(X[...,0])-3.2; r=np.sqrt(((d*np.array([.72,1,1]))**2).sum(-1)); w=(ss(2.75,2.2,r)*ss(1.8,1.2,X[...,1])*(X[...,2]>6))[...,None]*heal
    b=np.s_[800:2048,0:1000]; C=c[b][...,:3]; m=ok[b]*(np.abs(d[b][...,1:2])<3); m=np.where((lum(C)<.62*np.median(lum(C)[m[...,0]>0]))[...,None],0,m); f=blur(C*m,13)/np.maximum(blur(m,13),1e-3); C+=(f+(C-blur(C,1.5))*.8-C)*w[b]; N=n[b].copy(); relax(N,.8*w[b],5); n[b]=N
    x=np.abs(X[...,0])-3.2; y=X[...,1]; z=X[...,2]-6.85; R=np.sqrt(x*x+y*y+z*z); rim=ss(1.62,1.42,R)*ss(.1,.5,z)*ss(2.0,1.7,np.abs(x)); solo=blur(over[800:2048,0:1000,None].astype('f'),2); rim[800:2048,0:1000]*=np.clip(1-3*solo[...,0],0,1); a=np.degrees(np.arctan2(y,z)); up=rim*ss(0,6,a)*ss(34,20,a); lo=rim*ss(0,-6,a)*ss(-45,-25,a)
    c[...,:3]*=1-up[...,None]*np.array([.52,.56,.58]); c[...,:3]*=1-lo[...,None]*np.array([.24,.36,.38])
def lips(X,c,n,k,mouw=1.,smile=0.,lipf=1.,lipl=1.,up=1.,dy=0.,col=None,line=.4,amt=.8,flat=.6):
    x=np.abs(X[...,0])/mouw; y=X[...,1]-.28-dy-smile*ss(.9,2.7,x); m=-6.88-.075*np.exp(-(x/.42)**2)+.035*np.exp(-((x-1.05)/.55)**2)-.09*ss(1.5,2.6,x); f=(X[...,2]>6)
    hu=up*(lipf*.70*np.clip(1-(np.clip(x/2.62,0,1))**1.6,0,1)+.10*np.exp(-((x-.48)/.30)**2)-.07*np.exp(-(x/.24)**2))+.02; hl=lipl*(.5+.5*lipf)*.96*np.clip(1-np.clip(x/2.52,0,1)**2.5,0,1)+.02
    q=np.where(y>m,(y-m)/hu,(m-y)/hl); M=np.nan_to_num(ss(1.22,.72,q)*ss(2.66,2.1,x)*f*(np.abs(y+7)<2))[...,None]; b=blur(c[...,:3],9)
    if col is not None:
        t=np.array(col,'f'); t=np.where((y>m)[...,None],t*.90,t); c[...,:3]=c[...,:3]*(1-M*amt)+M*amt*t*np.clip(c[...,:3]/b,.8,1.2)
    L=np.nan_to_num(np.exp(-((y-m)/.085)**2)*ss(2.85,2.4,x)*f+.7*np.exp(-((y-m)/.13)**2-((x-2.6)/.28)**2)*f)[...,None]; c[...,:3]*=1-line*np.clip(L,0,1)*np.array([.9,1,1])
    W=np.nan_to_num(np.exp(-((y-m)/.22)**2)*ss(3.1,2.5,x)*f)[...,None]; relax(n,W*flat); k[...,1:2]=k[...,1:2]*(1-W*.8)+.62*W*.8       # no hard bright edge on the lower lip
    return M
def relax(n,w,s=7):
    """take the broad bumps out of the normal picture where w=1, keep the pores"""
    b=blur(n[...,:3],s); n[...,:3]+=w*(np.array([.5,.5,1.],'f')-b)*np.array([1,1,.9])
def skintone(X,c,k,seed,rough,amt=1.):
    ok=np.isfinite(X[...,0]); hair=np.clip(blur((k[...,2:3]>.3).astype('f'),3)*1.5,0,1); s=(1-hair)*ok[...,None]; Y=np.nan_to_num(X)
    mot=.6*noise(22,seed)+.5*noise(7,seed+1)+.35*noise(2.2,seed+2); c[...,:3]*=1+s*amt*(mot*np.array([.012,.020,.022])+noise(60,seed+5)*np.array([.004,.014,.012]))
    oil=g2(Y,(0,-2.8,11),(1.6,2.6,2.6))+.7*g2(Y,(0,4.8,8.5),(3.4,2.2,3))+.5*g2(Y,(0,-9.6,9),(1.6,1.2,2)); r=rough-.055*oil+.035*noise(9,seed+3)+.045*noise(1.4,seed+4); k[...,1:2]=k[...,1:2]*(1-s)+s*np.clip(r,.3,.85)
def brows(X,c,k,keep,thin,box=(.3,6.3,.5,3.2),tint=None):
    Y=np.nan_to_num(X,nan=-99); x,y=np.abs(Y[...,0]),Y[...,1]; B=((x>box[0])&(x<box[1])&(y>box[2])&(y<box[3])&(Y[...,2]>3)).astype('f'); l=lum(c); w=(l>.88*np.median(l[(B>0)&(l>np.percentile(l[B>0],55))])).astype('f')*(np.isfinite(X[...,0])); w=(blur(1-w[...,None],2.)<.06).astype('f')*np.isfinite(X[...,:1])
    sk=blur(c[...,:3]*w,26)/np.maximum(blur(w,26),1e-3); d=c[...,:3]-sk; dark=ss(-.03,-.12,(d@UP))[...,None]; K=keep*thin(x,y)[...,None]; t=sk+d*K
    if tint is not None: t=t*(1-dark*.75)+dark*.75*(sk+(np.array(tint,'f')-sk)*K)
    M=blur(B[...,None],4); c[...,:3]=c[...,:3]*(1-M)+t*M; k[...,2:3]*=1-M*(1-np.clip(K,0,1)*.4)
def fringe(X,c,n,k,shifts):
    """fuller hair edge over the forehead: the hair behind it is laid forward over the gaps"""
    Y=np.nan_to_num(X); isl=ss(840,860,np.arange(T))[None,:]*ss(1390,1370,np.arange(T))[:,None]; M=isl*ss(-1,2.,Y[...,2])*ss(6.4,3.4,np.abs(Y[...,0]))*np.isfinite(X[...,0])*ss(5.2,6.4,Y[...,1])
    src=[a.copy() for a in (c,n,k)]; best=lum(c); 
    for dx,dy in shifts:
        s=[np.roll(a,(dy,dx),(0,1)) for a in src]; l=lum(s[0]); t=(l<best-.02)&(l<.52); best=np.where(t,l,best); w=(blur(t.astype('f')[...,None],.7)*M[...,None]);
        for a,b in zip((c,n,k),s): a[...,:3]=a[...,:3]*(1-w)+b[...,:3]*w
    l=lum(c); D=blur((l<.5).astype('f')[...,None],9)*M[...,None]; g=ss(.45,.8,D)*ss(.42,.6,l)[...,None]; c[...,:3]=c[...,:3]*(1-g*np.array([.34,.38,.40])); k[...,1:2]=k[...,1:2]*(1-g)+.8*g
def strands(X,c,k,where,n,cm,cols,seed,width=1.3,down=1.,spread=.35,alpha=.85):
    """single short hairs, growing down the face; where: chance per pixel"""
    r=np.random.default_rng(seed); Y=X[...,1]; gy,gx=np.gradient(Y); g2_=gx*gx+gy*gy+1e-9; P=np.nan_to_num(where)*np.isfinite(gx)*(np.abs(gx)+np.abs(gy)<.12); P=P.ravel().astype('f8'); i=r.choice(P.size,n,p=P/P.sum()); y,x=(i//T).astype(float),(i%T).astype(float); a=r.normal(size=n)*spread; L=cm*r.uniform(.6,1.25,n); col=np.array(cols)[r.integers(len(cols),size=n)]*r.uniform(.85,1.12,(n,1)); st=int(cm*60)
    out=np.zeros((T,T,4),'f'); ca,sa=np.cos(a),np.sin(a)
    for t in range(st):
        j,q=np.clip(y.astype(int),0,T-1),np.clip(x.astype(int),0,T-1); dx,dy=-gx[j,q],-gy[j,q]; m=np.hypot(dx,dy)+1e-9; dx,dy=dx/m*down,dy/m*down; dx,dy=np.nan_to_num(dx*ca-dy*sa),np.nan_to_num(dx*sa+dy*ca); f=np.clip(1.2-t/st,.25,1)*(t/st<L/cm/1.25)
        for ox in (0,1):
            w=f*(1 if ox==0 else width-1); jj,qq=np.clip((y+ox*dx).astype(int),0,T-1),np.clip((x-ox*dy).astype(int),0,T-1); out[jj,qq,:3]=col; out[jj,qq,3]=np.maximum(out[jj,qq,3],w)
        x+=dx; y+=dy
    a_=blur(out[...,3:],.6); cc=blur(out[...,:3]*out[...,3:],.6)/np.maximum(a_,1e-3); a_=np.clip(a_*1.35,0,1)*alpha; c[...,:3]=c[...,:3]*(1-a_)+cc*a_; k[...,1:2]=k[...,1:2]*(1-a_)+.7*a_
def crew(H):
    X=H.posmap(); c,n,k=maps('crew'); lashes(c,1,(.03,.025,.02)); eyelids(X,c,n,H.over); lips(X,c,n,k,lipf=1.62,dy=.24,line=.50,flat=.25)
    Y=np.nan_to_num(X); r=(np.abs(np.abs(Y[...,0])-.95)<.75)*(np.abs(Y[...,1]+4.1)<.7)*(Y[...,2]>9)*(lum(c)<.17); c[...,:3]*=1-.75*ss(.2,.5,blur(r.astype('f')[...,None],5))      # clean dark nostrils
    return dict(color=c,normal=n,orm=k)
def lead(H):
    X=H.posmap(); c,n,k=maps('lead'); Y=np.nan_to_num(X); lashes(c,2,(.13,.09,.07)); 
    skintone(X,c,k,10,.56); lips(X,c,n,k,1.09,.32,.64,1.18,up=1.35,col=(.70,.43,.385),line=.38,amt=.75)
    brows(X,c,k,.74,lambda x,y: ss(.75,1.55,y+.10*(x-2)),tint=(.36,.27,.20)); fringe(X,c,n,k,[(9,9),(-11,14),(16,20),(-6,27)])
    sh=ss(-3.6,-5.6,Y[...,1])*ss(-12.8,-11.2,Y[...,1])*ss(-1,3,Y[...,2]); c[...,:3]*=1-sh[...,None]*np.array([.075,.060,.045])                       # the shadow of a shaved beard, soft edge
    c[...,:3]*=1-.10*g2(Y,(3.2,-1.35,8),(1.5,.55,1.5))*np.array([.8,1,.9]); eyelids(X,c,n,H.over)
    relax(n,.55*g2(Y,(3.0,-5.0,8.6),(1.2,2.0,2.2))+.55*g2(Y,(3.2,1.0,8.),(1.9,.6,1.4)))                 # softer smile folds and lid creases
    return dict(color=c,normal=n,orm=k)
def driver(H):
    X=H.posmap(); c,n,k=maps('driver'); Y=np.nan_to_num(X); lashes(c,3,(.20,.17,.15),n=70,reach=.32); skintone(X,c,k,20,.58,.8); eyelids(X,c,n,H.over); lips(X,c,n,k,lipf=.86,dy=-.36,line=.35)
    l=lum(c); be=ss(-2.0,-3.4,Y[...,1])*(Y[...,2]>-1)*np.isfinite(X[...,0]); dk=(be*ss(.46,.34,l))[...,None]; dk=blur(dk,.6); c[...,:3]+=dk*.30*(np.array([.60,.565,.52],'f')-c[...,:3])      # beard: fewer black strokes, more grey
    b=g2(Y,(6.6,-1.7,2.0),(1.2,1.5,.9))[...,0]*ss(.5,-.6,Y[...,1]); G=[(.44,.41,.37),(.58,.55,.51),(.70,.67,.63),(.36,.33,.30)]
    strands(X,c,k,np.where(b>.12,b,0),380,.38,[(.40,.37,.33),(.50,.47,.43),(.33,.30,.27)],5,alpha=.7); c[...,:3]*=1-.16*b[...,None]                                           # sideburn runs into the beard, no bald bright patch
    ch=ss(2.6,4.2,np.abs(Y[...,0]))*ss(-4.4,-5.6,Y[...,1])*ss(-11.5,-10,Y[...,1])*(Y[...,2]>1.5); strands(X,c,k,ch,2600,.42,G,6)      # cheeks a little fuller
    return dict(color=c,normal=n,orm=k)
PAINT=dict(crew=crew,lead=lead,driver=driver)
