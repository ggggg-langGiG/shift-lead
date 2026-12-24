"""Shared by make_faces.py: pictures as arrays (row 0 = top), which place on the head every pixel shows, smooth local warps with their normals."""
import bpy, os, sys, zlib, struct, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from glb import Glb
SRC=os.path.join(HERE,'..','..','src'); TEX=os.path.join(HERE,'..','..','tex'); SCALE=dict(lead=1.,crew=1.02,driver=.975)
def load(p):
    i=bpy.data.images.load(p,check_existing=False); i.colorspace_settings.name='Non-Color'; i.alpha_mode='CHANNEL_PACKED'; w,h=i.size; a=np.empty(w*h*4,'f'); i.pixels.foreach_get(a); bpy.data.images.remove(i); return a.reshape(h,w,4)[::-1].copy()
def png(p,a):
    b=(np.clip(a,0,1)*255+.5).astype(np.uint8); h,w,c=b.shape; raw=np.empty((h,1+w*c),np.uint8); f=b.astype(np.int16).reshape(h,w*c); up=f.copy(); up[1:]-=f[:-1]; raw[:,0]=2; raw[:,1:]=(up&255).astype(np.uint8)
    k=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)); d=b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,{3:2,4:6}[c],0,0,0))+k(b'IDAT',zlib.compress(raw.tobytes(),6))+k(b'IEND',b'')
    if p: open(p,'wb').write(d)
    return d
def jpg(a,q=93):
    h,w=a.shape[:2]; i=bpy.data.images.new('j',w,h); i.colorspace_settings.name='Non-Color'; x=np.ones((h,w,4),'f'); x[...,:3]=a[...,:3]; i.pixels.foreach_set(x[::-1].ravel()); p=os.path.join(bpy.app.tempdir,'j.jpg'); i.filepath_raw=p; i.file_format='JPEG'; i.save(quality=q); bpy.data.images.remove(i); return open(p,'rb').read()
def half(a): return (a[::2,::2]+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])/4
def blur(a,s):
    r=int(3*s+1); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); 
    if s>10:                                             # big blurs on a smaller copy
        f=4; h,w=a.shape[:2]; b=a.reshape(h//f,f,w//f,f,-1).mean((1,3)); b=blur(b,s/f); return up(b,f).reshape(a.shape)
    out=a
    for ax in (0,1):
        p=np.pad(out,[(r,r) if i==ax else (0,0) for i in range(out.ndim)],mode='edge'); o=np.zeros_like(a)
        for i,x in enumerate(k): o+=x*np.take(p,np.arange(i,i+a.shape[ax]),axis=ax)
        out=o
    return out
def sample(a,x,y):                                     # bilinear, pixel centres
    h,w=a.shape[:2]; x=np.clip(x,0,w-1.001); y=np.clip(y,0,h-1.001); i=x.astype(int); j=y.astype(int); u=(x-i)[...,None]; v=(y-j)[...,None]
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def up(b,f): h,w=b.shape[:2]; y,x=np.mgrid[0:h*f,0:w*f]; return sample(b,(x+.5)/f-.5,(y+.5)/f-.5)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
class Head:
    def __init__(s,who):
        s.who=who; s.k=SCALE[who]; s.g=Glb(os.path.join(SRC,who+'-hi.glb')); s.q=s.g.prims[who.capitalize()+'Head']; A=s.q['attributes']
        s.P=(s.g.acc(A['POSITION'])*100/s.k-[0,167,1.3]).astype(float); s.N=s.g.acc(A['NORMAL']).astype(float); s.uv=s.g.acc(A['TEXCOORD_0']).astype(float); s.F=s.g.acc(s.q['indices']).reshape(-1,3).astype(int); s.isl()
    def isl(s):
        k,inv=np.unique(np.round(s.P,3),axis=0,return_inverse=True); inv=inv.ravel(); s.weld=inv; p=np.arange(len(k)); t=inv[s.F]
        while 1:
            m=p[t].min(1); q=p.copy(); np.minimum.at(q,t.ravel(),np.repeat(m,3)); q=q[q]
            if (q==p).all(): break
            p=q
        n=np.bincount(p[inv]); r=n[p[inv]]; s.skin=r>1000; s.eye=(r>70)&(r<200); s.lash=r<40; s.eye|=False
    def posmap(s,T=2048):
        X=np.full((T,T,3),np.nan,'f'); U=s.uv*[T,T]-.5; s.over=np.zeros((T,T),bool); C=s.P[s.F].mean(1); R=np.sqrt((np.abs(C[:,0])-3.2)**2+C[:,1]**2+(C[:,2]-6.85)**2)
        for f in s.F[np.argsort(np.where(R<2.2,R,9),kind='stable')]:        # round the eyes the folded lids share picture space: the outer skin is written last and wins
            if not s.skin[f[0]]: continue
            a,b,c=U[f]; lo=np.floor(np.minimum(np.minimum(a,b),c)).astype(int)-1; hi=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int)+2; lo=np.maximum(lo,0); hi=np.minimum(hi,T); d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
            if abs(d)<1e-9 or (hi<=lo).any(): continue
            y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]; u=((x-a[0])*(c[1]-a[1])-(c[0]-a[0])*(y-a[1]))/d; v=((b[0]-a[0])*(y-a[1])-(x-a[0])*(b[1]-a[1]))/d; e=.02; m=(u>=-e)&(v>=-e)&(u+v<=1+e)
            V=(s.P[f[0]]+u[m][:,None]*(s.P[f[1]]-s.P[f[0]])+v[m][:,None]*(s.P[f[2]]-s.P[f[0]])); s.over[y[m],x[m]]|=np.abs(X[y[m],x[m]]-V).max(1)>.12; X[y[m],x[m]]=V
        s.own=np.isfinite(X[...,0])
        for _ in range(8):                               # a few pixels over the edges, so nothing painted stops at a seam
            ok=np.isfinite(X[...,0]); Z=np.where(ok[...,None],X,0); a=np.zeros_like(Z); n=np.zeros((T,T,1),'f')
            for d,ax in ((1,0),(-1,0),(1,1),(-1,1)): a+=np.roll(Z,d,ax); n+=np.roll(ok,d,ax)[...,None]
            f=~ok&(n[...,0]>0); X[f]=a[f]/n[f]
        return X
    def warp(s,W,sel=None):                            # W: points -> points; normals follow through its slope (inverse transpose)
        P,h=s.P,1e-3; Q=W(P); J=np.stack([(W(P+h*e)-W(P-h*e))/(2*h) for e in np.eye(3)],2); s.det=np.linalg.det(J); N=np.einsum('nji,nj->ni',np.linalg.inv(J),s.N); N/=np.linalg.norm(N,axis=1,keepdims=True)
        m=np.abs(Q-P).max(1)>1e-5; 
        if sel is not None: m&=sel
        s.Q=np.where(m[:,None],Q,P); s.M=np.where(m[:,None],N,s.N); s.moved=m; return s.Q
    def calm(s,lipy,lip):
        """the wet edge of the lower lid and the top of the lower lip face straight up and flare white under roof lamps: lean their normals forward and down"""
        P=s.P; x=np.abs(P[:,0])-3.2; y,z=P[:,1],P[:,2]-6.85; R=np.sqrt(x*x+y*y+z*z); a=np.degrees(np.arctan2(y,z)); N=s.M; up=ss(-.1,.5,N[:,1])
        w=1.5*ss(1.68,1.5,R)*ss(2,-6,a)*ss(-60,-40,a)*ss(.1,.5,z)*up+lip*np.exp(-((y-lipy+.22)/.30)**2)*ss(2.9,2.4,np.abs(P[:,0]))*(P[:,2]>8)*up; w=w*s.skin
        N=N+w[:,None]*np.array([0,-.62,.78]); s.M=N/np.linalg.norm(N,axis=1,keepdims=True); s.moved=s.moved|(w>1e-3)
    def save(s,p,img={}):
        A=s.q['attributes']; o=s.g.acc(A['POSITION']); n=s.g.acc(A['NORMAL']); v=np.where(s.moved[:,None],(s.Q+[0,167,1.3])*s.k/100,o); s.g.setacc(A['POSITION'],v); s.g.setacc(A['NORMAL'],np.where(s.moved[:,None],s.M,n))
        for k,(d,m) in img.items(): s.g.setimg(k,d,m)
        s.g.save(p)
# ---- warp pieces: every one is points -> move, mirrored left and right through |x|
def push(P,c,r,d,mirror=True):
    x=np.abs(P[:,0]) if mirror else P[:,0]; g=np.exp(-(((x-c[0])/r[0])**2+((P[:,1]-c[1])/r[1])**2+((P[:,2]-c[2])/r[2])**2)); sx=np.tanh(P[:,0]/.25) if mirror else 1.; 
    return P+np.stack([g*d[0]*sx,g*d[1],g*d[2]],1)
def lid(P,up,lo,y0=.13,ylo=-.30,cx=3.2,cz=6.85,w=1.75,fade=(1.9,3.0),top=1.35):
    """turn the lids round the eyeball's own middle, so they stay the same distance from it. up, lo in degrees at the middle of the eye."""
    X=np.abs(P[:,0])-cx; y,z=P[:,1],P[:,2]-cz; R=np.sqrt(X*X+y*y+z*z); a=np.degrees(np.arctan2(y,z)); prof=np.clip(1-(X/w)**2,0,1)**1.0*ss(fade[1],fade[0],R)*ss(-.2,.6,z)
    U=ss(-3,8,a)*ss(62,20,a); L=ss(-4,-14,a)*ss(-60,-20,a); t=np.radians(prof*(up*U-lo*L)); c,s_=np.cos(t),np.sin(t)
    return np.stack([P[:,0],y*c+z*s_,z*c-y*s_+cz],1)
