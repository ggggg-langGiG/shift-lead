"""blender -b -P helper.py    the helper with the blue vest: a different man on the crew's points -> helper-hi.glb, helper-head-*.png, helper-body-color.png, helper-hair-*.png"""
import sys, os; OUT=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(OUT,'..','crew'))
from skin import *; from hair import *; from cheeks import *
H=Man(); P=H.P; s1=H.skin[:,None]; sl=(H.skin|H.lash)[:,None]
UPL,LOL=5.5,4.
MO=Mouth(w=2.55,c=-6.42,hu=.44,hl=.62,pu=.34,pl=.40,corner=.0,cupid=.05,B=((-4.8,9.72),(-5.3,9.72),(-6.36,9.74),(-7.3,9.66),(-8.1,9.55),(-8.9,9.66)))
def tilt(P,deg):
    """the eye opening turned round the middle of the eyeball: outer corners lower"""
    X=np.abs(P[:,0])-3.2; y=P[:,1]; z=P[:,2]-6.85; R=np.sqrt(X*X+y*y+z*z); t=np.radians(-deg)*ss(3.1,2.0,R)*(z>-1.); c,s=np.cos(t),np.sin(t); return np.stack([(X*c-y*s+3.2)*np.sign(P[:,0]),X*s+y*c,P[:,2]],1)
def big(P):
    """the head itself. Everything fades out at the eyes, which stay on their eyeballs, and above the collar"""
    x,y,z=P.T; X=np.abs(x); R=np.sqrt((X-3.2)**2+y*y+(z-6.85)**2); e=ss(1.9,3.3,R)+(z<5.); e=np.clip(e,0,1); nk=ss(-14.5,-11.,y)
    Q=P.copy(); fr=ss(-5,2,z); lowf=ss(1.,-7.,y)*nk*fr; Q[:,0]=x*(1+.085*lowf+.025*ss(-2,4,y)*nk); Q[:,1]=y+.62*ss(-6.8,-10.5,y)*nk*ss(-1,4,z)-.30*ss(4.5,11,y)
    Q=push(Q,(5.3,-4.6,6.2),(2.2,2.6,3.0),(.34,-.10,.34)); Q=push(Q,(5.0,-9.0,4.0),(2.2,1.8,3.2),(.50,-.12,.16)); Q=push(Q,(1.4,-11.6,4.5),(2.6,1.3,3.0),(.12,-.34,.10))    # cheeks, jowls, under the chin
    Q=push(Q,(0,-9.4,9.6),(1.9,1.2,2.4),(0,0,.22),False)                                                             # chin forward
    Q=push(Q,(2.6,1.75,8.9),(1.9,.75,1.8),(0,-.16,.34)); Q=push(Q,(0,5.6,8.6),(5.0,2.2,2.5),(0,0,-.42),False)                                 # brow ridge, forehead sloping back
    Q=push(Q,(0,-.4,9.4),(.62,1.5,1.6),(0,0,.52),False); Q=push(Q,(0,-1.9,10.4),(.60,.8,1.2),(0,0,.24),False)               # high bridge with a slight bend
    a,b,c=Q.T; w=ss(3.,1.9,np.abs(a))*ss(-5.3,-4.4,b)*ss(-1.2,-2.8,b)*ss(7.8,8.8,c); Q[:,0]=a*(1-.10*w); Q=push(Q,(0,-3.55,10.8),(.95,.85,1.2),(0,-.30,.26),False); Q=push(Q,(1.75,-3.4,9.5),(.55,.6,1.0),(0,.14,.0))   # wings narrower, tip longer and lower
    Q=push(Q,(2.9,-1.75,8.2),(1.3,.45,1.3),(0,-.05,.16)); Q=push(Q,(2.75,-5.3,8.8),(.55,1.5,1.2),(.02,0,-.07))                # bags under the eyes, fold beside the mouth
    Q=push(Q,(4.75,1.05,7.7),(1.0,.55,1.3),(.02,-.20,.10)); ear=ss(7.7,8.9,np.abs(P[:,0]))*ss(-6.5,-5.4,P[:,1])*ss(4.,3.,P[:,1])*ss(5,3.8,P[:,2]); cE=np.stack([np.sign(x)*8.2,np.full(len(x),-1.2),np.full(len(x),-1.)],1); Q=Q+(Q-cE)*np.array([.02,.13,.12])*ear[:,None]
    return P+(Q-P)*e[:,None]
Q0=np.where(sl,thick(corner(tilt(lower(P,UPL,LOL),3.6),.13),.085,.07,H.lash),P); Q1=np.where(s1,MO.shape(Q0),Q0); Q=np.where(s1,big(Q1),Q1); Q,even=cheeks(H,Q,((5.2,-1.8,6.2),(1.9,1.2,2.8),(-.05,-.07,-.08)),((5.2,-5.2,5.8),(1.8,1.9,2.8),(.05,-.02,.05)),7,.55)      # a very light touch: only the hardness off
Q=np.where((P[:,1]<-14.5)[:,None],P,Q); H.Q=Q; H.turn(); m1=even(H.M); H.M=np.where(s1,MO.normals(Q1,m1),m1); lashnormals(H); softlids(H)
for v_i,nn_ in ((1071,(-.35,-.05,.93)),(1102,(-.35,.0,.93)),(1086,(-.30,-.20,.93)),(1116,(-.1,-.1,.98))): H.M[H.weld==H.weld[v_i]]=norm(np.array(nn_))      # a kink in the shading at the rim of his right nostril
print('neck rim moved',np.abs(Q-P)[P[:,1]<-14.5].max())
X0=H.pmap(P); X1=H.pmap(Q1); X=H.pmap(Q); F=Front(H,Q); c0,n0,k0=f2maps(); c,n,k=c0.copy(),n0.copy(),k0.copy(); base,ok,_=under(X0,c0); Y=np.nan_to_num(X,nan=-99); sk=ok[...,None]
TONE=np.array([.575,.422,.332])
HAIR=Scalp([(0,7.35),(14,7.45),(26,7.75),(36,7.45),(44,6.7),(52,5.7),(60,5.0),(67,3.6),(72,1.0),(77,-1.6),(82,-1.4),(87,1.4),(92,2.6),(100,2.4),(106,1.6),(111,0.),(118,-2.8),(130,-5.0),(150,-6.0),(180,-6.4)],[(0,1.25),(50,1.3),(64,1.3),(70,2.0),(77,2.8),(86,1.3),(92,.9),(105,1.4),(120,2.8),(180,3.4)])
D=np.nan_to_num(HAIR.dens(X,.045*noise3(Y,.6,141)+.03*noise3(Y,.2,144)))*ok; ear=np.zeros((T,T),bool); ear[int(.225*T):int(.376*T),int(.08*T):int(.378*T)]=1; D=D*np.where(ear,ss(8.5,7.9,np.abs(Y[...,0])),1)
# ---- skin: warm tan, a man near fifty
b=blur(base,6); L=lum(b); L=L/np.median(L[ok&(Y[...,2]>4)]); hue=b/np.maximum(L[...,None],1e-3); hue=hue/np.median(hue[ok&(Y[...,2]>4)],axis=0); col=TONE*np.clip(L,.25,1.4)[...,None]**.55*hue**.35*(1+1.15*tones(111))
red=.7*g3(Y,(4.7,-3.0,7.4),(1.9,1.4,2.4))+.75*g3(Y,(0,-3.4,10.8),(1.5,1.2,1.4))+.5*ear*ss(8.,9.5,np.abs(Y[...,0])); col*=1+red[...,None]*np.array([.05,-.055,-.075]); col*=1-(.17*g3(Y,(3.1,-1.15,8),(1.5,.45,1.5))+.10*g3(Y,(1.9,.5,8.),(.5,.6,1.4)))[...,None]*np.array([.8,1,.9])
beard=ss(-3.7,-7.0,Y[...,1]-.45*np.clip(np.abs(Y[...,0])-2.5,0,4)+.25*noise3(Y,1.2,142))*ss(-13.2,-11,Y[...,1])*ss(-1.2,2.5,Y[...,2]); stub=np.clip(noise3(Y,.030,143)-.3,0,1.2); col*=1-(beard*(.135+.11*stub))[...,None]*np.array([1.05,.95,.80])
no=np.clip(1.6*g3(np.nan_to_num(X0),(.95,-4.12,9.6),(.85,.62,1.2)),0,1); no=ss(.2,.6,no); ho=(no>.5)&(lum(c0)<.15); q=X0[ho]; q[:,0]=np.abs(q[:,0]); q0=q.mean(0)+np.array([0,.10,0]); Ci=np.linalg.inv(np.cov(q.T)+np.eye(3)*.004); v_=np.nan_to_num(X0,nan=99); v_=np.stack([np.abs(v_[...,0]),v_[...,1],v_[...,2]],2)-q0; hole=ss(3.3,2.3,np.sqrt(np.einsum('...i,ij,...j',v_,Ci,v_))); col=mix(col,(.10,.045,.035),blur(hole[...,None],1.2)[...,0]); c[...,:3]=mix(c[...,:3],col,sk); o_=ok[...,None].astype('f'); w_=blur(o_,4); fl_=(~ok)&face_uv()&(w_[...,0]>.002); c[...,:3]=np.where(fl_[...,None],blur(col*o_,4)/np.maximum(w_,1e-4),c[...,:3])      # pixels just outside the charts: no old colour left there
kk=np.stack([k0[...,0],.68-.15*shine(Y)+.03*noise(9,121)+.04*noise(1.6,122)+.2*ss(-7.5,-10.5,Y[...,1])*ss(9.,6.5,Y[...,2])+.12*ss(6.5,4.,Y[...,2])*ss(2,-3,Y[...,1])+.3*hole,np.zeros((T,T))],2); k[...,:3]=mix(k[...,:3],kk,sk); n[...,:3]=mix(n[...,:3],calmrelief(relaxn(n0,4),Y,.6),sk); nz=ss(6.,4.,np.sqrt(np.einsum('...i,ij,...j',v_,Ci,v_))); n[...,:3]=mix(n[...,:3],(.5,.5,1.),nz)
keep=edges(ok); h=pores(Y,131,1.1)*(1-D); m,hm=MO.paint(X1,c,n,k,(.47,.265,.22),(.565,.335,.285),amt=.72,line=(.20,.09,.075),seed=103,rough=.56,soft=1.3); keep*=1-m; h=h*(1-.7*m)+hm
# lines of age: forehead, corners of the eyes, beside the mouth
x,y,z=Y[...,0],Y[...,1],Y[...,2]; ax=np.abs(x); w1=noise3(Y,2.2,145)
for y0,a in ((3.75,.8),(4.65,1.),(5.6,.75)): g=np.exp(-((y-y0-.14*np.cos(ax*.9)-.10*w1)/.075)**2)*ss(4.6,2.4,ax+.6*w1)*(z>5); h-=.012*a*g; c[...,:3]*=1-.05*a*g[...,None]
for a in (-24,2,26): u=ax-4.95; v=y+.15; q=np.radians(a); t=u*np.cos(q)+v*np.sin(q); s_=-u*np.sin(q)+v*np.cos(q); g=np.exp(-((s_-.05*t*t)/.055)**2)*ss(.15,.45,t)*ss(1.5,.9,t)*(z>3); h-=.006*g; c[...,:3]*=1-.025*g[...,None]
t=np.clip((-3.6-y)/3.2,0,1); g=np.exp(-((ax-(2.05+1.15*t**.8))/.16)**2)*ss(-3.4,-4.1,y)*ss(-7.2,-6.0,y)*(z>7); h-=.03*g; c[...,:3]*=1-.06*g[...,None]*np.array([.8,1,1])
xl,al,Rl=polar(X1); xl=np.nan_to_num(xl,nan=-99); Rl=np.nan_to_num(Rl,nan=99); keep*=1-.6*(ss(2.4,2.0,Rl)); c1=c.copy(); h+=lidlines(X1,c,k,16-UPL,22-LOL,(.13,.075,.06),w=.75,fold=12.5,deep=.85)
h+=brows(F,X,c,n,k,[(1.25,1.50),(2.4,1.66),(3.8,1.76),(4.9,1.62),(5.9,1.30)],[(1.1,.30),(1.8,.40),(3.4,.40),(4.8,.36),(6.0,.22)],560,(.205,.180,.160),109,.74,.62,.80,under=.26)
# ---- hair: thick, dark, going grey at the temples, parted on his left and combed over and back
fl=Flow(H); PART=2.9; r=np.random.default_rng(200); dn=lambda p: HAIR.dens(p)
def flow(p):
    x,y,z=p.T; az=np.degrees(np.arctan2(np.abs(x),z)); top=np.maximum(ss(5.8,8.6,y),ss(52,38,az)*ss(5.4,6.6,y)); sd=np.tanh((x-PART)/.5); d=HAIR.f(p)[0]; e=ss(2.4,.0,d)*ss(3,6,z)*ss(60,40,az)
    T_=np.stack([.95*sd,.12+0*x,-.55-.55*ss(2,7,z)],1); T_=mix(T_,np.stack([.50*sd,.75+0*x,-.55+0*x],1),e); S_=np.stack([0*x,-np.ones_like(x),-.62*ss(150,80,az)],1); bk=ss(-3,-7,z)*top; T_=mix(T_,np.stack([-.2+0*x,-.3+0*x,-1.+0*x],1),bk); return norm(mix(S_,T_,top))
def thick_(p):
    x,y,z=p.T; t=.10+.26*ss(-2,5,y)+.42*ss(5.5,9.,y)+.30*ss(3,6.5,z)*ss(7.0,8.6,y)*ss(.2,2.5,np.abs(x-PART)); return t*(1-.35*np.exp(-((x-PART)/.45)**2)*ss(7,8.5,y)*ss(-2,2,z))
COLS=[(.100,.078,.063),(.062,.049,.042),(.150,.115,.090),(.045,.037,.033)]; GREY=[(.27,.255,.235),(.20,.185,.17),(.34,.325,.305)]
def salt(p):
    """how grey: most at the temples, sideburns and nape, some everywhere"""
    x,y,z=p[...,0],p[...,1],p[...,2]; az=np.degrees(np.arctan2(np.abs(x),z)); return np.clip(.26+.44*ss(7.5,1.,y)+.22*ss(42,58,az)*ss(112,92,az)*ss(7.,4.5,y)+.20*ss(.5,-3.5,y)*ss(95,115,az),0,.92)
def greys(q,rr,f=1.):
    n_=len(q); o=np.array([.43,.418,.395])*rr.uniform(.62,1.35,(n_,1)); o[rr.uniform(size=n_)>f*salt(q)]=np.nan; return o
part=np.exp(-((Y[...,0]-PART)/.055)**2)*ss(7,7.8,Y[...,1])*ss(-1.,1.5,Y[...,2]); dots=.55*noise3(Y,.05,151)+.3*noise3(Y,.12,152)
a=np.clip(D+.45*D*(1-D)*dots,0,1); a=ss(.18,.85,a)*.96; c[...,:3]=mix(c[...,:3],mix(np.ones(Y.shape)*np.array(COLS[0])*.70,np.array([.205,.197,.185]),.85*salt(Y))*(1+.15*noise3(Y,.2,153))[...,None],a); k[...,1]=k[...,1]*(1-a)+.95*a; keep*=1-a
def seeds(n,lo,hi): q=fl.seeds(n,lambda C: ss(.0,.3,dn(C)),r); return q[r.uniform(size=len(q))<ss(lo,hi,dn(q))]     # judged at the root itself
def ln(q): e=dn(q); return (.22+.40*ss(-3,4,q[:,1])+.75*ss(5.5,9,q[:,1]))*(.25+.75*ss(.4,1.,e))
sd=seeds(60000,.35,.98); al=.35+.5*ss(.4,.9,dn(sd)); paintflow(fl,X,c,k,h,sd,flow,ln(sd),COLS,161,w=.62,al=al,grey=greys(sd,np.random.default_rng(171)))
az=np.degrees(np.arctan2(np.abs(sd[:,0]),sd[:,2])); gr=ss(44,60,az)*ss(135,105,az)*ss(7.,3.5,sd[:,1])*.62+.03; q=sd[r.uniform(size=len(sd))<gr]; paintflow(fl,X,c,k,h,q,flow,ln(q)*.9,[tuple(1.15*np.array(q_)) for q_ in COLS],162,w=.45,al=.7)      # their relief stays, their colour goes back into the hair
h_,k_c=h.copy(),k.copy(); q=seeds(52000,.45,.98); rq=np.random.default_rng(172); gq=greys(q,rq,.95); dk=~np.isfinite(gq[:,0]); gq[dk]=np.array([.060,.050,.044])*rq.uniform(.6,1.5,(dk.sum(),1)); paintflow(fl,X,c,k_c,h_,q,flow,ln(q)*.55,COLS,173,w=.36,al=.72*ss(.4,.95,dn(q)),grey=gq)      # colour only: fine short hairs, light and dark
c[...,:3]=mix(c[...,:3],TONE*.62,blur(part[...,None],2.)[...,0]*.38*a)
bump(n,h*ok,X,1.,keep); eyeball(c,k,n,(.115,.085,.050),.30,r=.51,white=(.60,.545,.475),pink=(.56,.40,.335),seed=171,shade=.62,side=.22); LA=lashstrips(H,c,n,k,.55,.20,84,0,1.9,(.040,.030,.026),102,.3,48,out=.55,fan=.12)
S=shellhair(H,HAIR,lambda P,d: -.05+(thick_(P)+.05)*ss(.30,1.,d),3)
def body():
    """the blue vest at 2048 and his own hands"""
    G=load(os.path.join(TEX,'crew-body-color-green.png')); q=os.path.join(bpy.app.tempdir,'blue.jpg'); open(q,'wb').write(Glb(os.path.join(SRC,'crew-hi.glb')).img('crew-body-color')); B=load(q); g=half(G); o=G.copy(); det=np.clip((lum(G)+.03)/(lum(up(g,2))+.03),.6,1.6)[...,None]; o[...,:3]=np.clip(up(B,2)[...,:3]*det,0,1)
    y,x=np.mgrid[0:2048,0:2048]/2; box=((x>700)&(y<395))|((x>775)&(y>745)); m=ss(1.12,1.28,o[...,0]/np.maximum(o[...,2],.01))*ss(.10,.17,o[...,0])*box; m=blur(m[...,None],1.); l=lum(o); t=TONE*(np.clip(l/.315,.2,2.2)**.42)[...,None]; t=t*np.where((l>.36)[...,None],np.array([1.0,.97,.95]),1); o[...,:3]=mix(o[...,:3],np.clip(t*(.985+.02*noise(6,181))[...,None],0,1),m); png(OUT+'/helper-body-color.png',o[...,:3]); return o
O=body()
def extra(g): return [([S]+LA,0)]
write(H,OUT,'helper',c,n,k,extra,lambda g: g.setimg('crew-body-color',jpg(half(O)),'image/jpeg'))
