"""quick look at the formula without Cycles: ray march + mirror-like shading"""
import sys; sys.path.insert(0,'.'); import numpy as np, importlib
from surf import *
def look(f,frm,at,lens,w=560,h=350,lines=None,col=(.62,.17,.03),rho=None,RA=0):
    frm,at=np.array(frm,float),np.array(at,float); d=at-frm; d/=np.linalg.norm(d); r=np.cross(d,[0,1,0]); r/=np.linalg.norm(r); u=np.cross(r,d); k=18./lens
    X,Yy=np.meshgrid((np.arange(w)+.5-w/2)/(w/2),-(np.arange(h)+.5-h/2)/(w/2)); D=(d+k*X[...,None]*r+k*Yy[...,None]*u).reshape(-1,3); D/=np.linalg.norm(D,axis=1)[:,None]
    n=len(D); t0=np.linalg.norm(frm-at)-2.9; t=np.full(n,t0); on=np.arange(n); hit=np.zeros(n,bool)
    for i in range(90):
        p=frm+t[on,None]*D[on]; v=f(p); hh=v<.0006; hit[on[hh]]=True; t[on]+=np.clip(v*.75,.0005,.11); k2=~hh&(t[on]<t0+6)&(p[:,1]>-.05); on=on[k2]
        if not len(on): break
    img=np.zeros((n,3)); g=D[:,1]<0; img[:]=.62; img[g]=.20; P=frm+t[:,None]*D; q=np.flatnonzero(hit); N=normals(f,P[q]); V=D[q]; R=V-2*(V*N).sum(1)[:,None]*N; c=np.clip(-(V*N).sum(1),0,1)
    y=R[:,1]; sk=np.where(y<-.0,.10,np.where(y<.05,.05,.95-.25*np.clip(y,0,1))); F=.05+.95*(1-c)**5; L=.25+.6*np.clip(N@unit([.5,.8,.4]),0,1)
    C=np.array(col)*L[:,None]+(F*1.5*sk)[:,None]
    if lines is not None: C=np.where((lines(P[q]))[:,None],C*.12,C)
    if rho is not None: z=P[q][:,2];yy=P[q][:,1];a=rho(z,yy)<RA;C=np.where((a&(np.abs(P[q][:,0])>.5))[:,None],.02,C)
    img[q]=C; return np.clip(img,0,1).reshape(h,w,3)**(1/2.2)
def unit(a): a=np.array(a,float); return a/np.linalg.norm(a)
A=dict(front=((4.4,1.35,6.2),(.05,.60,.25),66),side=((11.5,1.0,.1),(0,.62,0),86),rear=((4.5,1.5,-6.1),(.05,.62,-.25),66),nose=((0,.9,9),(0,.6,0),100),tail=((0,1.,-9),(0,.6,0),100),top=((3.5,6,5),(0,.6,0),66))
def save(name,rows):
    import bpy; a=np.concatenate([np.concatenate(r,1) for r in rows],0)[::-1]; a=np.dstack([a,np.ones(a.shape[:2])]).astype('f'); i=bpy.data.images.new('o',a.shape[1],a.shape[0]); i.pixels.foreach_set(a.ravel()); i.file_format='JPEG'; i.filepath_raw=name; i.save(quality=88)
if __name__=='__main__':
    import coupe_shape as S,os; ln=None
    if 'lines' in sys.argv: import lines; ln=lines.draw
    v=[a for a in sys.argv[1:] if a in A] or list(A); im=[look(S.body,*A[k],lines=ln,rho=S.rho,RA=S.RA) for k in v]
    save(os.path.abspath('q.jpg'),[im[i:i+2] for i in range(0,len(im),2)])
