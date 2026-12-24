from game import *
for who in('lead',):
    m=Man(who,*PACES[who])
    for v in(175,300,650,1040):
        f=m.pace_at(v)[2];N=48;dt=1/(f*N);X=np.array([m.skin(m.steady(v,i/N),m.shoe['Left']) for i in range(N+1)]);X[...,1]-=m.floor;X*=S;o=[]
        for i in range(N):
            j=np.argsort(X[i][:,1])[:12]; o.append((round(i/N,2),round(X[i][:,1].min()*100,1),round(float(((X[i+1]-X[i])[j][:,2].mean())/dt*100+v))))
        print(v,'phase, lowest cm, speed of that part over the floor cm/s\n ',o)
