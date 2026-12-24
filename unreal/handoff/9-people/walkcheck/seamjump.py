from game import *
# seam, and the real update code at 60 fps: stand, walk off at 650, jump, land, stop
who=sys.argv[1]; m=Man(who,*PACES[who]); 
for c in('Walk','Run'):
    a,b=m.sample(c,0),m.sample(c,m.len[c]); print(who,c,'seam cm %.4f deg %.4f'%(max(np.linalg.norm(m.at(a,x)[0]-m.at(b,x)[0])*100 for x in m.B),max(np.degrees(2*np.arccos(min(1,abs(m.at(a,x)[1]@m.at(b,x)[1])))) for x in m.B)))
def interp(a,b,dt,s): return a+(b-a)*min(1,dt*s)
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def run(script,T,dt=1/60,top=650):
    F=dict(move=0,run=0,stride=1,ph=0,air=0,jt=0,idle=0); spd=0;v=0;z=0;vz=0;air=False;landing=False;lt=0;out=[]
    for k in range(int(T/dt)):
        t=k*dt; want,jump=script(t); v=min(want,v+6000*dt) if want>v else max(want,v-6000*dt)
        if jump and not air: air=True;vz=700
        if air:
            z+=vz*dt;vz-=2000*dt
            if z<=0: z=0;air=False
        spd=interp(spd,v,dt,14);bef=F['move'];F['move']=interp(bef,ss(10,90,v),dt,12);F['move']=0 if F['move']<.002 else 1 if F['move']>.998 else F['move']
        w,st,cy=m.pace_at(max(spd,1e-3)); F['run'],F['stride']=w,st
        if bef<=0 and F['move']>0:F['ph']=0
        F['ph']=(F['ph']+cy*dt)%1
        if air: F['air']=min(1,F['air']+dt/.08);F['jt']=min(1,max(0,.5-vz/1400))*.7;landing=True;lt=0
        elif landing:
            lt+=dt;F['jt']=.7+min(lt,.3)
            if F['move']>.3:F['air']-=dt/.15
            elif lt>=.3:F['air']-=dt/.1
            if F['air']>=1:F['idle']=0
            if F['air']<=0:F['air']=0;landing=False
        F['idle']=(F['idle']+dt)%6
        P=m.evaluate(dict(F)); out.append((t,v,z,F['air'],F['move'],P))
    return out
J=['Hips','Head','LeftFoot','RightFoot','LeftHand','RightHand','LeftLeg','RightLeg']; sh=np.concatenate([m.shoe['Left'],m.shoe['Right']])
def judge(name,o):
    pos=np.array([[m.at(P,j)[0]*S*100 for j in J] for *_,P in o]); vel=np.linalg.norm(np.diff(pos,axis=0),axis=2)*60; acc=np.linalg.norm(np.diff(pos,n=2,axis=0),axis=2); low=[(m.skin(P,sh)[:,1].min()-m.floor)*S*100+z for t,v,z,a,mv,P in o]; i=int(np.argmin(low)); k=np.unravel_index(acc.argmax(),acc.shape)
    print(f'{who} {name}: lowest sole {low[i]:.1f} cm at {o[i][0]:.2f}s (air {o[i][3]:.2f} move {o[i][4]:.2f}) | below 3 cm in {sum(x<-3 for x in low)} of {len(low)} frames | biggest jerk between frames {acc.max():.1f} cm ({J[k[1]]}, {o[k[0]+1][0]:.2f}s, air {o[k[0]+1][3]:.2f})'); return low
base=judge('steady jog',run(lambda t:(650,0),2)[60:])
for off in(1.0,1.15,1.3,1.45): judge(f'jog and jump at {off}',run(lambda t:(650,off<=t<off+.02),off+1.3)[int((off-.1)*60):])
judge('sprint and jump',run(lambda t:(1040,1<=t<1.02),2.3)[54:]); judge('standing jump',run(lambda t:(0,.3<=t<.32),2)); judge('start and stop',run(lambda t:(650 if .2<t<1.2 else 0,0),2))
judge('stop as the feet land',run(lambda t:(650 if t<1.6 else 0,1<=t<1.02),2.6)[54:])
