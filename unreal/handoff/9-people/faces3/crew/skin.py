"""Skin, eyes, brows, lashes and painted hair for the head picture (2048). X = place on the NEW head of every pixel, X0 = the same on the faces2 head."""
from kit import *
ORMB=0.
def f2maps(): return [load(os.path.join(F2,f'crew-head-{k}.png')) for k in ('color','normal','orm')]
def g3(Y,c,r,mir=True):
    x=np.abs(Y[...,0]) if mir else Y[...,0]; return np.exp(-(((x-c[0])/r[0])**2+((Y[...,1]-c[1])/r[1])**2+((Y[...,2]-c[2])/r[2])**2))
def face_uv(T=T): # the skin charts; the rest is lashes, eye, free space
    y,x=np.mgrid[0:T,0:T]; return (y>.216*T)&~((x>.78*T)&(y<.42*T))
def under(X0,c):
    """clean skin colour with the old hair, brows, lips, stubble and lash lines taken out"""
    ok=np.isfinite(X0[...,0])&face_uv(); Y=np.nan_to_num(X0,nan=-99); x,y,z=np.abs(Y[...,0]),Y[...,1],Y[...,2]; l=lum(c); bad=(l<.21)
    bad|=(x>.4)&(x<6.2)&(y>.9)&(y<3.0)&(z>3)&(l<.27); bad|=(x<3.3)&(y>-7.9)&(y<-5.1)&(z>6.5); X_,a,R=polar(Y); bad|=(np.abs(X_)<2.2)&(R<1.75)&(z>5.5)&(np.abs(a)<34); bad|=(x<3.4)&(np.abs(y)<2)&(R<2.1)&(z>6)&(x>1)&(np.abs(a)<20); bad&=ok
    q=heal(c,bad,14,ok); e=ss(2.9,2.2,R)*(z>5)*ok; e=blur(e[...,None].astype('f'),6); q=q*(1-e)+blur(q,12)*e; return q,ok,Y
def nostrils(X0,c,dark=(.075,.045,.035)):
    """the holes stay where they were, both evenly dark"""
    Y=np.nan_to_num(X0); r=((np.abs(np.abs(Y[...,0])-.95)<.85)&(np.abs(Y[...,1]+4.1)<.75)&(Y[...,2]>8.7)&(lum(c)<.135)).astype('f')[...,None]; return ss(.25,.7,blur(r,3))[...,0]
def pores(X,seed,amt=1.):
    p=noise3(X,.062,seed); q=noise3(X,.15,seed+1); return amt*(-.0030*np.clip(p-.3,0,2.)+.0016*q)
def shine(Y): return np.clip(g3(Y,(0,-2.4,10.6),(1.2,2.0,2.4))+.85*g3(Y,(0,4.7,8.5),(3.8,1.9,3.2))+.8*g3(Y,(4.7,-1.7,7.4),(1.6,1.0,2.0))+.35*g3(Y,(0,-9.4,9.4),(1.3,.9,1.6)),0,1)
def tones(seed): return .5*noise(75,seed)[...,None]*np.array([.010,.022,.020])+(.6*noise(24,seed+1)+.5*noise(8,seed+2)+.45*noise(2.4,seed+3))[...,None]*np.array([.013,.019,.021])
def eyeball(c,k,n,iris,lidy,r=.52,white=(.66,.605,.535),pink=(.60,.42,.36),seed=1,rim=.55,pupil=.17,shade=.62,side=.35):
    """the eye picture is a front view by angle: 132 px a radian, middle at .8915,.110"""
    x0,x1,y0,y1=int(.786*T),T,0,int(.212*T); yy,xx=np.mgrid[y0:y1,x0:x1]; X=xx+.5-.8915*T; Y=-(yy+.5-.1100*T); A=np.arctan2(Y,X); th=np.hypot(X,Y)/(.0645*T); R=np.where(th<1.57,1.36*np.sin(np.minimum(th,1.57)),1.36+(th-1.57)); X=R*np.cos(A); Y=R*np.sin(A); b=np.s_[y0:y1,x0:x1]
    w=np.ones(X.shape+(3,))*np.array(white); w=mix(w,np.array(pink),ss(.80,1.22,np.abs(X))); w=mix(w,np.array(pink),.35*ss(-.35,-.75,Y)); v=noise(5,seed)[b]; v2=noise(16,seed+1)[b]; w=mix(w,np.array(pink)*1.0,.22*np.exp(-(v+.6*v2)**2/.012)*ss(.62,1.1,R)); w*=(1+.02*v2)[...,None]
    fib=np.sin(A*31+2.5*noise(18,seed+2)[b])+.6*np.sin(A*67+3*v2); t=np.clip(R/r,0,1); I=np.array(iris)*(1+.22*fib*ss(.25,.6,t)*ss(1,.85,t))[...,None]*(.80+.55*np.exp(-((t-.55)/.22)**2))[...,None]; I=mix(I,np.array(iris)*rim*.45,ss(.80,1.0,t)); I=mix(I,(.012,.011,.011),ss(pupil+.018,pupil-.018,R)); w=mix(w,I,ss(r+.035,r-.025,R))
    lid=lidy-.16*(X/1.25)**2; s=1-shade*ss(-.36,.10,Y-lid); s*=1-.18*ss(-.38,-.62,Y); s*=1-side*ss(.85,1.32,np.abs(X)); c[b][...,:3]=w*s[...,None]; k[b][...,1]=.20+.22*ss(r,r+.25,R); n[b][...,:3]=(.5,.5,1.)
def lidlines(X,c,k,up,lo,line=(.10,.06,.05),wet=(.52,.33,.28),seed=5,w=.9,fold=16.,deep=1.):
    """a soft dark lash line along the front edge of the upper lid, a thinner one below, the wet inner edge a little lighter, soft shade in the fold above"""
    Y=np.nan_to_num(X,nan=-99); x,a,R=polar(Y); f=(Y[...,2]>6.6)*ss(2.0,1.55,np.abs(x))*(R<2.4); pu=up*1.0; e=np.clip(1-(x/1.75)**2,0,1); U=ss(1.62,1.25,np.abs(x))*ss(pu*e-6,pu*e-1,a)*ss(pu*e+9,pu*e+3,a)*ss(1.70,1.55,R)*f; L=ss(-lo*e+4,-lo*e,a)*ss(-lo*e-9,-lo*e-3,a)*ss(1.66,1.5,R)*f
    c[...,:3]=mix(c[...,:3],np.array(line),np.clip(U*w,0,1)); c[...,:3]=mix(c[...,:3],np.array(line),L*.38*w)
    q=a-(pu*e+fold*(.35+.65*e)); g=np.exp(-(q/2.3)**2)*ss(1.75,1.35,np.abs(x))*f*(R>1.38)*(R<2.1); roll=np.exp(-((q-5.5)/4.)**2)*ss(1.75,1.35,np.abs(x))*f*(R<2.2); c[...,:3]*=1-(.30*deep*g)[...,None]*np.array([.85,1,1]); return deep*(-.045*g+.022*roll)
def hairs(F,xy,ang,ln,k=6,bend=0.):
    """polylines on the face from roots (cm), directions (degrees, 0 = to their left, 90 = up) and lengths"""
    t=np.linspace(0,1,k); a=np.radians(ang[:,None]+bend*t[None,:]); d=np.stack([np.cos(a),np.sin(a)],2)*(ln/(k-1))[:,None,None]; p=np.concatenate([xy[:,None],xy[:,None]+np.cumsum(d[:,:-1],1)],1); return F(p)*T
def brows(F,X,c,n,k,path,h,num,col,seed,ln=.62,w=1.1,dens=1.,h2=None,under=.35,rough=.7):
    """single hairs over a soft shadow. path: x -> y of the middle of the brow; h: x -> half height"""
    r=np.random.default_rng(seed); xs=np.linspace(path[0][0],path[-1][0],80); P=np.array(path); hh=np.array(h); H_=np.zeros((T,T)); Y=np.nan_to_num(X,nan=-99)
    ax=np.abs(Y[...,0]); m=np.interp(ax,P[:,0],P[:,1]); hf=np.interp(ax,hh[:,0],hh[:,1]); q=np.abs(Y[...,1]-m)/np.maximum(hf,.02); S=ss(1.25,.35,q)*ss(P[0,0]-.25,P[0,0]+.55,ax)*ss(P[-1,0]+.1,P[-1,0]-.8,ax)*(Y[...,2]>3)*(np.abs(Y[...,1]-m)<1.2); c[...,:3]=mix(c[...,:3],np.array(col)*1.25,S*under)
    for sg in (1,-1):
        u=r.uniform(0,1,num)**.9; x=P[0,0]+u*(P[-1,0]-P[0,0]); v=np.clip(r.normal(size=num)*.55,-1.,1.)*(.5+.5*ss(0,.16,u)); y=np.interp(x,P[:,0],P[:,1])+v*np.interp(x,hh[:,0],hh[:,1]); sl=np.degrees(np.arctan(np.interp(x+.1,P[:,0],P[:,1])*10-np.interp(x,P[:,0],P[:,1])*10)); up=ss(.42,0,u); a=sl+up*52-22*v*(1-up)+r.normal(size=num)*11; L=ln*r.uniform(.6,1.1,num)*(1-.35*u); xy=np.stack([sg*x,y],1); aa=a if sg>0 else 180-a
        A,I=strokes(hairs(F,xy,aa,L,bend=-10*sg),np.full(num,w),np.full(num,.4),r.uniform(.65,1,num)*dens); cc=np.array(col)*r.uniform(.7,1.35,(num,1)); c[...,:3]=mix(c[...,:3],cc[I],np.clip(A,0,1)); H_=np.maximum(H_,A*.008); k[...,1]=k[...,1]*(1-A)+rough*A
    return H_
# ---- where the hair is
class Scalp:
    def __init__(s,line,width,wob=.12,seed=9,earx=8.0): s.l=np.array(line,float); s.w=np.array(width,float); a=np.arange(-20,201,.5); q=np.exp(-.5*(np.arange(-24,25)*.5/3.)**2); sm=lambda t: np.stack([a,np.convolve(np.pad(np.interp(np.abs(np.where(a>180,360-a,a)),t[:,0],t[:,1]),24,mode='edge'),q/q.sum(),'valid')],1); s.l,s.w=sm(s.l),sm(s.w); s.wob=wob; s.seed=seed; s.earx=earx
    def f(s,P):                      # signed cm above the hairline
        az=np.degrees(np.arctan2(np.abs(P[...,0]),P[...,2])); return P[...,1]-np.interp(az,s.l[:,0],s.l[:,1]),np.interp(az,s.w[:,0],s.w[:,1])
    def dens(s,P,wob=0.):
        d,w=s.f(P); d=d+wob; return ss(-.5,.5,d/w)
