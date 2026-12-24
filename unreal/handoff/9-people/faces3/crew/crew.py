"""blender -b -P crew.py    the coworker: faces2 crew face refined, green vest -> crew-hi.glb and crew-head-*.png"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from skin import *; from hair import *; from hands import hands; from cheeks import *; from tufts import *; import subprocess
OUT=HERE; H=Man(); P=H.P
MO=Mouth(w=2.42,hu=.68,hl=.86,pu=.47,pl=.44,cupid=.07,under=.05,B=((-4.8,9.75),(-5.3,9.80),(-6.36,9.93),(-7.3,9.88),(-8.1,9.74),(-8.9,9.68)))
# ---- shape
UPL,LOL=5.,1.5
W=lambda P: corner(lower(P,UPL,LOL),.13)
Q=np.where((H.skin|H.lash)[:,None],W(P),P); Q=np.where((H.skin|H.lash)[:,None],thick(Q,.075,.05,H.lash),Q)
Q=np.where(H.skin[:,None],MO.shape(Q),Q); nose=H.skin&(np.abs(P[:,0])<2.75)&(P[:,1]>-4.75)&(P[:,1]<-.9)&(P[:,2]>7.6); print('nose points',nose.sum(),'moved',np.abs(Q-P)[nose].max())
Q,even=cheeks(H,Q,((5.1,-1.7,6.2),(1.9,1.25,2.8),(-.15,-.16,-.20)),((5.1,-5.5,5.6),(1.9,2.3,3.0),(.31,-.05,.24)),13,.65)      # medium: lean but soft
Q[nose]=P[nose]; Q=np.where((P[:,1]<-14)[:,None],P,Q); H.Q=Q; H.turn(); H.M=even(H.M); H.M=np.where(H.skin[:,None],MO.normals(H.Q,H.M),H.M); H.M=np.where(nose[:,None],H.N,H.M); lashnormals(H); softlids(H)
# ---- pictures
X0=H.pmap(P); X=H.pmap(H.Q); F=Front(H,H.Q); c0,n0,k0=f2maps(); c,n,k=c0.copy(),n0.copy(),k0.copy(); base,ok,_=under(X0,c0); Y=np.nan_to_num(X,nan=-99); sk=ok[...,None]
HAIR=Scalp([(0,7.35),(20,7.35),(36,7.1),(46,6.5),(53,5.6),(60,4.7),(66,3.2),(72,1.2),(77,.1),(82,.2),(87,1.6),(92,2.4),(100,2.1),(106,1.3),(111,-.4),(118,-2.6),(130,-4.0),(150,-4.7),(180,-4.8)],[(0,.75),(36,.8),(50,1.0),(62,1.4),(68,2.6),(77,3.4),(86,1.6),(92,1.0),(105,1.7),(120,4.2),(180,5.0)])
wob=.05*noise3(Y,1.6,41)+.05*noise3(Y,.5,42); D=HAIR.dens(X,np.nan_to_num(wob)); D=np.nan_to_num(D)*ok; ear=np.zeros((T,T),bool); ear[int(.225*T):int(.376*T),int(.08*T):int(.378*T)]=1; D=D*np.where(ear,ss(8.5,7.9,np.abs(Y[...,0])),1)
shine=lambda Y: np.clip(g3(Y,(0,-2.4,10.6),(1.2,2.0,2.4))+.85*g3(Y,(0,4.7,8.5),(3.8,1.9,3.2))+.40*g3(Y,(4.5,-2.5,7.4),(2.0,1.7,2.2))+.35*g3(Y,(0,-9.4,9.4),(1.3,.9,1.6)),0,1)      # the shine on the cheek lower, wider and weaker
col=base*.97*(1+tones(11)); col=col*(1+.05*shine(Y)[...,None]*np.array([1,.9,.8])); red=.5*g3(Y,(4.2,-2.6,7.2),(1.9,1.5,2.4))+.4*g3(Y,(0,-3.3,10.4),(1.6,1.0,1.4)); col*=1+red[...,None]*np.array([.05,-.02,-.03]); beard=ss(-3.6,-8.,Y[...,1])*ss(-13,-10.5,Y[...,1])*ss(1,4,Y[...,2]); col*=1-.055*beard[...,None]*np.array([.9,1,1]); col*=1-.10*np.clip(g3(Y,(3.2,-1.35,8),(1.4,.5,1.4)),0,1)[...,None]
no=np.clip(1.6*g3(np.nan_to_num(X0),(.95,-4.12,9.6),(.85,.62,1.2)),0,1); no=ss(.2,.6,no); col=mix(col,c0[...,:3],no); c[...,:3]=mix(c[...,:3],col,sk)
kk=np.stack([k0[...,0],.70-.16*shine(Y)+.03*noise(9,21)+.04*noise(1.6,22)+.22*ss(-7.5,-10.5,Y[...,1])*ss(9.,6.5,Y[...,2])+.12*ss(6.5,4.,Y[...,2])*ss(2,-3,Y[...,1]),np.zeros((T,T))],2); k[...,:3]=mix(k[...,:3],kk,sk*(1-no[...,None]))
n[...,:3]=mix(n[...,:3],calmrelief(relaxn(n0,4),Y,.75),sk*(1-no[...,None])); keep=mix(edges(ok),1.,no); h=pores(Y,31,.9)*(1-D)*(1-no)
m,hm=MO.paint(X,c,n,k,(.305,.170,.142),(.385,.222,.185)); keep*=1-m; h=h*(1-.7*m)+hm
xl,al,Rl=polar(Y); keep*=1-.6*(ss(2.4,2.0,Rl)*(Y[...,2]>6)); h+=lidlines(X,c,k,16-UPL,22-LOL,(.055,.035,.03)); 
h+=brows(F,X,c,n,k,[(.95,1.78),(2.2,2.10),(3.6,2.34),(4.5,2.24),(5.5,1.86)],[(.9,.34),(1.6,.44),(3.2,.40),(4.5,.28),(5.6,.14)],760,(.060,.047,.040),7,.50,.62,.8,under=.28)
# hair: tight short curls, dense away from the edge, thinning evenly into the skin
g1,g2n=1-2.2*np.abs(noise3(Y,.10,51))+.6*noise3(Y,.05,55),noise3(Y,.22,52); a=np.clip(D+.7*D*(1-D)*(.5*noise3(Y,.05,53)+.35*g1),0,1); a=ss(.03,.92,a)*.97; cl=noise3(Y,.62,65); cu=ss(.0,1.25,1-2.1*np.minimum(np.abs(noise3(Y,.24,61)),np.abs(noise3(Y,.20,64))+.12)+.25*noise3(Y,.09,62)); hc=mix(np.ones(Y.shape)*np.array([.012,.010,.0095]),np.array([.200,.168,.146]),cu*ss(.25,.85,D)*(1-.6*ss(.8,2.2,np.nan_to_num(HAIR.f(Y)[0]))))*(1+.07*cl)[...,None]; c[...,:3]=mix(c[...,:3],np.clip(hc,.02,1),a); k[...,1]=k[...,1]*(1-a)+.97*a; keep*=1-a; h+=a*(.010*g1+.030*cu)
bump(n,h*ok,X,1.,keep); eyeball(c,k,n,(.165,.095,.055),1.37*np.sin(np.radians(16-UPL)),white=(.62,.565,.495),pink=(.44,.30,.25)); LA=lashstrips(H,c,n,k,up=.60,seed=1,numlo=40,out=.55,fan=.12)
# ---- a thin shell of hair, so it stands off the skin and the round of the head is smooth
th=lambda P,d: -.05+(.10+.24*ss(3,9,P[:,1]))*ss(.35,1.,d)
S=shellhair(H,HAIR,th,2)
CC,CN,CR=clumps(); print('alpha kept at smaller sizes',coverage(CC[...,3])); FZ=[cards_(H,HAIR,th,7500)]
for nm_,a_ in (('color',CC),('normal',CN),('orm',CR)): png(f'{OUT}/crew-hair-{nm_}.png',a_)
# ---- write
G_=load(os.path.join(TEX,'crew-body-color-green.png')); B_=load(os.path.join(SRC,'crew-body-color-green-1024.jpg')); BODY=G_.copy(); BODY[...,:3]=np.clip(up(B_,2)[...,:3]*np.clip((lum(G_)+.03)/(lum(up(half(G_),2))+.03),.6,1.6)[...,None],0,1)      # the colours of the src picture, the detail of the 2048 one
BODY=hands(BODY,(.340,.234,.175),(.43,.31,.245)); png(OUT+'/crew-body-color.png',BODY[...,:3])
def oneside(g,i): g.j['materials'][i]['doubleSided']=False; return i      # the backs of the cards would shade black along the outline
def green(g): g.setimg('crew-body-color',jpg(half(BODY)),'image/jpeg')
write(H,OUT,'crew',c,n,k,lambda g:[([S]+LA,0),(FZ,oneside(g,hairmat(g,OUT,'crew',dict(color=CC,normal=CN,orm=CR))))],green)
