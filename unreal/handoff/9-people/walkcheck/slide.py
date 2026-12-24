from game import *
def slip(m,v,dirdeg=0,N=96):
    """dirdeg: way of travel, 0 ahead, 90 right, 180 back; same choice as the code"""
    back=abs(dirdeg)>95; ly=dirdeg-180 if back else dirdeg
    if ly<-180: ly+=360
    f=m.pace_at(v)[2]; go=np.array([-np.sin(np.radians(dirdeg)),0,np.cos(np.radians(dirdeg))])*v/100; dt=1/(f*N); P=[m.steady(v,(-i if back else i)/N,ly) for i in range(N)]; out={}; lo=9; mean=[];net=[];st=[]
    for sd in('Left','Right'):
        X=np.array([m.skin(p,m.shoe[sd]) for p in P]); X[...,1]-=m.floor; X*=S; lo=min(lo,X[...,1].min()); path=0; tot=np.zeros(3); k=0
        for i in range(N):
            a,b=X[i],X[(i+1)%N]; on=(a[:,1]<.006)&(b[:,1]<.006)
            if on.sum()<3: continue
            d=((b-a)+go*dt)[on]; d[:,1]=0; d=np.median(d,0); path+=np.linalg.norm(d); tot+=d; k+=1
        mean.append(path*100);net.append(np.linalg.norm(tot)*100);st.append(k/N)
    return max(mean),max(net),np.mean(st),lo*100,v/(2*f),f*2
if __name__=='__main__':
    print('cm per step (scale 1.25): rubbed path / net drift | share of the cycle on the floor | lowest sole cm | step length | steps a second')
    for who,pc in (('lead',PACES['lead']),('crew',PACES['crew']),('helper',PACES['helper']),('helper',PACES['lead'])):
        m=Man(who,*pc); print(who,pc,'floor of the model cm %.2f'%(m.floor*100))
        for v,d in ((175,0),(175,180),(175,90),(300,0),(650,0),(650,180),(650,90),(650,-90),(650,45),(650,135),(1040,0),(1040,180),(1040,90),(1040,45)):
            if pc is PACES['lead'] and who=='helper' and (d or v==300): continue
            r=slip(m,v,d); print(f'  {v:5} {["ahead","back","right","left","diag","diag back"][[0,180,90,-90,45,135].index(d)]:10} {r[0]:5.1f} /{r[1]:5.1f} | {r[2]:.2f} | {r[3]:5.1f} | {r[4]:4.0f} | {r[5]:.1f}   run {m.pace_at(v)[0]:.2f} stride {m.pace_at(v)[1]:.2f}')
