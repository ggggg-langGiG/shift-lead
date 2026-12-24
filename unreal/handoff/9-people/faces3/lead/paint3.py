"""Pictures of the polish round. Reads the first pictures (tex/), paints by place on the old head."""
from paint2 import *
from hair import comb, tile, bump, unit, az, stroke
def slope(X,f):
    """direction field f on the head -> pixel steps"""
    gx=np.stack(np.gradient(X[...,0],axis=(1,0))+np.gradient(X[...,1],axis=(1,0))+np.gradient(X[...,2],axis=(1,0)),-1) if 0 else None
    a=np.stack([np.gradient(X[...,i],axis=1) for i in range(3)],-1); b=np.stack([np.gradient(X[...,i],axis=0) for i in range(3)],-1); bad=~np.isfinite(a).all(-1)|~np.isfinite(b).all(-1)|(np.abs(a).max(-1)>.15)|(np.abs(b).max(-1)>.15); a,b=np.nan_to_num(a),np.nan_to_num(b)
    aa,bb,ab=(a*a).sum(-1),(b*b).sum(-1),(a*b).sum(-1); fa,fb=(a*f).sum(-1),(b*f).sum(-1); D=aa*bb-ab*ab+1e-12; dx,dy=(bb*fa-ab*fb)/D,(aa*fb-ab*fa)/D; m=np.hypot(dx,dy)+1e-9; dx,dy=dx/m,dy/m; dx[bad]=np.nan; dy[bad]=np.nan
    pc=1/np.sqrt(np.sqrt(np.maximum(aa*bb-ab*ab,1e-12))); return dx.astype('f'),dy.astype('f'),np.where(bad,0,pc)
def hairs(c,n,k,X,flow,where,count,cm,cols,seed,alpha=.9,width=2,jit=.35,nb=.5,rough=.62,amap=None,seam=None):
    """painted hairs that follow the same flow as the real ones"""
    dx,dy,pc=slope(X,flow(np.nan_to_num(X)))
    if seam is not None:                                 # the slope of the filled-in border is not a real one
        w=seam.copy(); 
        for d,ax in ((1,0),(-1,0),(1,1),(-1,1)): w&=np.roll(seam,d,ax)
        dx[~w]=np.nan; dy[~w]=np.nan; pc=np.where(w,pc,0)
    for _ in range(12 if seam is not None else 0):                                # carry the direction to the very edge of the picture's pieces, else the hairs stop short of the seam
        g=np.isfinite(dx); s=[np.zeros((T,T),'f') for _ in range(4)]
        for d,ax in ((1,0),(-1,0),(1,1),(-1,1)):
            for q,v in zip(s,(np.nan_to_num(dx),np.nan_to_num(dy),pc*g,g.astype('f'))): q+=np.roll(v,d,ax)
        f_=~g&np.isfinite(X[...,0])&(s[3]>0); m_=np.maximum(np.hypot(s[0],s[1]),1e-6); dx[f_]=(s[0]/m_)[f_]; dy[f_]=(s[1]/m_)[f_]; pc=np.where(f_,s[2]/np.maximum(s[3],1),pc)
    r=np.random.default_rng(seed); P=(np.nan_to_num(where)*np.isfinite(dx)*np.minimum(1/np.maximum(pc,12)**2,1e-3)*2500).ravel().astype('f8'); i=r.choice(P.size,count,p=P/P.sum()); y,x=i//T,i%T; a=r.normal(size=count)*jit; ca,sa=np.cos(a),np.sin(a); L=(cm(np.nan_to_num(X)[y,x]) if callable(cm) else np.full(count,cm))*r.uniform(.6,1.3,count)*pc[y,x]
    def f(px,py): j,q=np.clip(np.round(py).astype(int),0,T-1),np.clip(np.round(px).astype(int),0,T-1); u,v=dx[j,q],dy[j,q]; return u*ca-v*sa,u*sa+v*ca
    o,h=comb((T,T),x,y,f,np.clip(L,2,140),cols,seed,width); A=blur(o[...,3:],.55); C=blur(o[...,:3]*o[...,3:],.55)/np.maximum(A,1e-3); A=np.clip(A*1.3,0,1)*alpha*(1 if amap is None else amap[...,None]); c[...,:3]=c[...,:3]*(1-A)+C*A; k[...,1:2]=k[...,1:2]*(1-A)+rough*A
    if nb: b=bump(blur(h[...,None],.6)[...,0],nb); A2=A; n[...,:3]=n[...,:3]*(1-A2)+b*A2
def despeck(n,w):
    """dark pimples of the bake: sharp single dents cut down, the soft shape stays"""
    b=blur(n[...,:3],2.2); d=n[...,:3]-b; m=np.abs(d).max(-1,keepdims=True); lim=.05; n[...,:3]=n[...,:3]*(1-w)+w*(b+d*np.minimum(1,lim/np.maximum(m,1e-6))*.7)
def pores(c,n,k,w,seed,amt=1.,cell=6.5):
    """fine pores: tiny dents 1 mm apart, uneven in depth, with a whisper of colour"""
    r=np.random.default_rng(seed); m=int(T/cell); g=np.zeros((T,T,1),'f'); jj,ii=np.mgrid[0:m,0:m]; x=((ii+r.uniform(.05,.95,(m,m)))*cell).astype(int).clip(0,T-1); y=((jj+r.uniform(.05,.95,(m,m)))*cell).astype(int).clip(0,T-1); np.maximum.at(g[...,0],(y,x),r.uniform(.25,1.,(m,m)).astype('f')); g=blur(g,1.15); g/=g.max(); fine=noise(1.6,seed+9)*.10
    big=.65+.5*np.clip(noise(40,seed+8),-1,1); h=-(g*big+fine*.5)*w; gy,gx=np.gradient(h[...,0]); a=.55*amt; n[...,0]+=-gx*a; n[...,1]+=gy*a; c[...,:3]*=1-(g*big*w)*.085*amt*np.array([.8,1.,1.]); k[...,1:2]+=g*w*.10*amt
def even(c,mask,target,amt):
    """big blotches of the old picture out, a smooth tone by place in: only the slow part of the colour changes"""
    m=mask[...,None].astype('f'); low=blur(c[...,:3]*m,24)/np.maximum(blur(m,24),2e-2); q=np.clip(target/np.maximum(low,.05),.55,1.8); c[...,:3]*=1+(q-1)*amt[...,None]*m
def shine(k,Y,w,base,spots):
    """a little oil on forehead, nose and cheekbones, the rest dull"""
    o=sum(a*g2(Y,p,r) for a,p,r in spots); r=base-.17*np.clip(o,0,1)+.03*noise(9,77)+.03*noise(1.6,78); k[...,1:2]=k[...,1:2]*(1-w)+np.clip(r,.30,.85)*w
SPOTS=[(1.,(0,-2.6,11),(1.2,2.4,2.4)),(.8,(0,5.0,8.8),(3.6,1.9,3)),(.75,(5.3,-1.9,6.6),(1.5,1.0,2.2)),(.35,(0,-10.2,9),(1.3,1.,2))]
def eyetile(c,k,O,iris,ring,white,shade,brim=0.,iris_r=.58,pup=.21,seed=1,depth=.26):
    """the eyeball: warm off-white, pinker to the corners, iris with a soft edge, and the shadow of the upper lid laid on by its true height"""
    x0,x1,y0,y1=1612,2048,0,436; y,x=np.mgrid[y0:y1,x0:x1].astype('f'); u,v=(x-1822.7)/140,(y-225.3)/140; th=np.hypot(u,v)+1e-6; X=1.32*np.sin(np.minimum(th,1.57))*u/th; Y=-1.32*np.sin(np.minimum(th,1.57))*v/th; r=1.32*np.sin(np.minimum(th,1.57)); ph=np.arctan2(v,u); R=np.random.default_rng(seed)
    a=[O[s] for s in O]; gx=a[0][0]; up=np.nanmean([np.where(np.isfinite(b[1]),b[1],np.nan) for b in a],0); ok=np.isfinite(up); ux=np.interp(X,gx[ok],up[ok]); ux2=np.interp(-X,gx[ok],up[ok]); ym=(ux+ux2)/2
    C=np.array(white,'f')[None,None]*np.ones((*x.shape,1),'f'); corner=ss(.62,1.2,np.abs(X))[...,None]; C=C*(1-corner)+corner*np.array([.78,.63,.555]); C*=1+.02*sample(noise(20,seed)[:436,:436],x-x0,y-y0)
    for i in range(16):                                   # a few faint veins from the corners
        s=(-1)**i; px,py=s*1.2,R.uniform(-.7,.4); q=np.zeros(x.shape,'f'); d=R.normal()*.3
        for j in range(60): px-=s*.0075; py+=.0075*np.sin(j*.35+i)*.8+d*.004; q=np.maximum(q,np.exp(-((X-px)**2+(Y-py)**2)/.0085**2)*(1-j/60))
        C*=1-q[...,None]*np.array([.05,.22,.22])
    fib=np.zeros(x.shape,'f')
    for q,am in ((23,.5),(41,.35),(67,.3)): fib+=am*np.sin(ph*q+R.uniform(0,6)+1.3*np.sin(ph*5+R.uniform(0,6))+r*3)
    e=np.clip((r-pup)/(iris_r-pup),0,1); I=np.array(iris,'f')*(1+.15*fib+.18*np.exp(-((e-.28)/.16)**2)-.10*e)[...,None]; I=I*(1-ss(.70,1.0,e)[...,None])+np.array(ring,'f')*ss(.70,1.0,e)[...,None]; I=I*(1-ss(pup+.025,pup-.015,r)[...,None])+.018*ss(pup+.025,pup-.015,r)[...,None]
    A=ss(iris_r+.035,iris_r-.03,r)[...,None]; C=C*(1-A)+I*A
    sh=np.exp(-np.clip(ym-Y,0,9)/depth); C*=1-shade*sh[...,None]*np.array([.90,.96,1.]); C*=1-brim; c[y0:y1,x0:x1,:3]=np.where((x>1613)[...,None]&(y<432)[...,None],C,c[y0:y1,x0:x1,:3]); c[y0:y1,x0:x1,3]=1; k[y0:y1,x0:x1,1]=np.where(np.abs(X)>1.05,.6,k[y0:y1,x0:x1,1])
def lidrim(X,c,over,O,dark,warm):
    """the edge the lashes grow from: a soft brown line above, a thin pink wet edge below, following this man's own opening"""
    Y=np.nan_to_num(X,nan=-99); return
def mask_skin(X,c,k,Y):
    old=blur((k[...,2:3]>.3).astype('f'),3)[...,0]; ok=np.isfinite(X[...,0]); return ok,old
def tone(Y,base,bits):
    t=np.array(base,'f')*np.ones((*Y.shape[:2],1),'f')
    for a,p,r in bits: t=t*(1+g2(Y,p,r)*np.array(a,'f'))
    return t
