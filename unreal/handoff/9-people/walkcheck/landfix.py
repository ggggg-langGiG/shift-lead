# how deep the shoes go when he lands running, over 12 moments of the step; now, with other values, and with the old clips and old code
import re,math; src=open('seamjump.py').read().split("J=['Hips'")[0].replace("who=sys.argv[1]","who='lead'").replace("F['jt']=.7+min(lt,.3)","F['jt']=.7+(0 if HOLD and F['move']>.3 else min(lt,.3))").replace("dt/.15","dt/FADE")
HOLD,FADE=False,.15
exec(src)
sh=np.concatenate([m.shoe['Left'],m.shoe['Right']])
def go(name,top=650):
    r=[]
    for k in range(12):
        off=1+k*.05; o=run(lambda t:(top,off<=t<off+.02),off+1.05)[int((off+.55)*60):]; low=[(m.skin(P,sh)[:,1].min()-m.floor)*S*100+z for t,v,z,a,mv,P in o]; hz=np.array([m.at(P,'Hips')[0][1]*S*100+z for t,v,z,a,mv,P in o]); r.append((min(low),sum(x<-3 for x in low),np.abs(np.diff(hz,n=2)).max()))
    r=np.array(r); print(f'{name:42} {top}: deepest {r[:,0].min():.1f} cm, typical {np.median(r[:,0]):.1f}, frames deeper than 3 cm up to {r[:,1].max():.0f}, jumps worse than 3 cm {sum(r[:,0]<-3)}/12, hip jerk {r[:,2].max():.1f}',flush=True)
go('now'); go('now',1040)
HOLD=True; go('JumpT stays at .70 on the move'); go('JumpT stays at .70 on the move',1040)
HOLD=False;FADE=.08; go('fade .08'); HOLD=True; go('hold and fade .1' if not (globals().update(FADE=.1)) else ''); go('hold and fade .1',1040)
HOLD=False;FADE=.15
g=G(R+'src/lead-hi.glb'); m.cl.update({c:g.clip(c) for c in('Walk','Run')}); m.len.update(Walk=32/30,Run=.7)
def old(v): w=ss(160,300,v);cover=(113.4*32/30*(1-w)+285*.7*w)*S;beat=(1-w)*30/32+w/.7;more=v/(cover*beat);st=min(max(more**.5,.5),1.55);return w,st,beat*min(more/st,1.65)
m.pace_at=old; go('OLD clips and code'); go('OLD clips and code',1040)
