"""Tight curls as small leaning cards: a picture of 16 clumps of curls and the cards that carry them."""
from hair import *
def clumps(W=1024,g=4,seed=8,dark=(.010,.0085,.008),tip=(.250,.204,.172)):
    """colour with alpha, normal, orm. Root at the bottom of a cell; the clump is filled, its outline made of curls"""
    r=np.random.default_rng(seed); c=W//g; C=np.zeros((W,W,4)); N=np.ones((W,W,3)); yy,xx=np.mgrid[0:c,0:c]; hgt=1-yy/c
    for j in range(g):
        for i in range(g):
            m=17; t=np.linspace(0,1,16); u=r.uniform(-1,1,m); v=r.uniform(0,1,m)**.8; half_=.80*np.sqrt(np.clip(1-(v*.95)**2.6,0,1)); px=c*(.5+.40*u*half_); py=c*(.93-.70*v); o=np.argsort(v+r.normal(size=m)*.22); px,py,v=px[o],py[o],v[o]      # the upper ones lie on top
            R=r.uniform(.115,.185,m)*c; a=r.uniform(0,6.28,m)[:,None]+(r.uniform(4.4,7.6,m)*r.choice([-1,1],m))[:,None]*t; q=R[:,None]*(1-.5*t); el=r.uniform(.65,1,m)[:,None]; p=np.stack([px[:,None]+q*np.cos(a),py[:,None]+q*np.sin(a)*el],2); p=np.clip(p,.035*c,.965*c)
            A,I=strokes(p,np.full(m,.040*c),np.full(m,.026*c),shape=(c,c)); A2,_=strokes(p,np.full(m,.019*c),np.full(m,.010*c),shape=(c,c)); A2=blur(A2[...,None],2.2)[...,0]; lv=r.uniform(.35,1.,m)[I]*(.60,1.08,.80,1.18)[(i+2*j+j//2)%4]
            fill=blur((A>.5).astype('f')[...,None],.045*c)[...,0]; al=np.maximum(A,ss(.40,.52,fill)); L=lv*(A*.16+A2*.95)*(.03+1.04*ss(.20,.72,hgt)); L=L-.40*np.clip(L-.50,0,None)      # the light end pressed down: no pale rings
            col=mix(np.ones((c,c,3))*np.array(dark),np.array(tip),np.clip(L,0,1.2)); h=blur((A*(.4+.6*(I/m))+.8*A2)[...,None],2.0)[...,0]; gy,gx=np.gradient(h); b=np.s_[j*c:(j+1)*c,i*c:(i+1)*c]; C[b][...,:3]=col; C[b][...,3]=al; N[b]=norm(np.stack([-gx*10,gy*10,np.ones_like(gx)],2))*.5+.5
    K=np.ones((W,W,3))*np.array([1,.99,0]); return C,N,K
def coverage(a,cut=.42):
    """how much of the picture is there at each smaller size"""
    o=[]
    while a.shape[0]>=16: o.append(round(float((a>cut).mean()),3)); a=(a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4
    return o
def cards_(H,HAIR,th,n,seed=5,size=(.56,.90),g=4,sink=.16):
    """n leaning cards on the hair shell. Small and flat near the edge of the hair, none at the very front line"""
    fl=Flow(H); r=np.random.default_rng(seed); dist=lambda p: HAIR.f(p)[0]; wd=lambda p: HAIR.f(p)[1]; room=lambda p: ss(.30,1.0,(dist(p)-.05)/np.maximum(wd(p),.42)); P=fl.seeds(n*3,lambda C: ss(-.2,.5,dist(C))+1e-9,r); k=r.uniform(size=len(P))<room(P); P=P[k]
    # spread evenly: drop the closest ones
    from mathutils.kdtree import KDTree
    kd=KDTree(len(P)); [kd.insert(p,i) for i,p in enumerate(P)]; kd.balance(); d=np.array([kd.find_n(p,2)[1][2] for p in P]); o=np.argsort(-d+r.normal(size=len(P))*.02)[:n]; P=P[o]; P,N,_=fl.near(P); f=dist(P); dn=HAIR.dens(P); sc=ss(-.2,2.4,f/np.maximum(wd(P),.8)); s=r.uniform(*size,len(P))*(.52+.48*sc)
    a=r.normal(size=(len(P),3)); a=norm(a-(a*N).sum(1,keepdims=True)*N); lean=np.radians(r.uniform(38,70,len(P))+12*(1-sc))[:,None]; up=N*np.cos(lean)+a*np.sin(lean); w=norm(np.cross(up,N)); face=np.cross(w,up); face*=np.sign((face*N).sum(1,keepdims=True)); base=P+N*(th(P,dn)-sink*(.25+.75*sc))[:,None]-up*(.10*s)[:,None]
    hh,ww=(s*.86)[:,None],(s*.5)[:,None]; V=np.stack([base-w*ww,base+w*ww,base-w*ww+up*hh,base+w*ww+up*hh],1).reshape(-1,3); M=norm(np.repeat(N*.80+up*.30+face*.30,4,0)+.22*np.stack([-w,w,-w,w],1).reshape(-1,3)); v=r.integers(g*g,size=len(P)); cx,cy=(v%g)/g,(v//g)/g; e=.02/g; fx=r.uniform(size=len(P))<.5; x0,x1=np.where(fx,cx+1/g-e,cx+e),np.where(fx,cx+e,cx+1/g-e); y0,y1=cy+1/g-e,cy+e; uv=np.stack([np.stack([x0,y0],1),np.stack([x1,y0],1),np.stack([x0,y1],1),np.stack([x1,y1],1)],1).reshape(-1,2)
    b=np.arange(len(P))[:,None]*4; F=np.stack([b+[0,1,2],b+[1,3,2]],1).reshape(-1,3); q=V[F]; bad=(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])*np.repeat(face,2,0)).sum(1)<0; F[bad]=F[bad][:,::-1]; return V,M,uv,F
