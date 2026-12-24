"""SLPeople.cpp of walk2 written again from the C++ on the final glb files (own maths, not the Blender copy it was made with). y up, +z ahead, +x left, metres."""
import sys,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walkcheck')
from glb import *; from meshsame import prims
R='C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/'; S=1.25; FWD,LEFT,UP=np.eye(3)[[2,0,1]]
def qm(a,b): x,y,z,w=a; X,Y,Z,W=b; return np.array([w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z])
def qi(q): return q*[-1,-1,-1,1]
def qr(q,v): u=q[:3]; return v+2*np.cross(u,np.cross(u,v)+q[3]*v)
def n(v): return v/np.linalg.norm(v)
def yaw(d): r=np.radians(d)/2; return np.array([0,np.sin(r),0,np.cos(r)])       # + = to the LEFT here
def between(a,b): a,b=n(a),n(b); q=np.append(np.cross(a,b),1+a@b); return n(q)
def lerpq(a,b,w): return n(a*(1-w)+(b if a@b>=0 else -b)*w)
class Man:
    def __init__(s,who,walk,run):
        g=s.g=G(R+f'faces3/{who}/{who}-hi.glb'); s.pace=(walk,run); s.B=[g.name[i] for i in g.j]; P=g.parents(); s.par={b:P[b] for b in s.B}; s.order=[]
        def add(b):
            if b in s.order: return
            if s.par[b]: add(s.par[b])
            s.order.append(b)
        [add(b) for b in s.B]; s.rest=g.rest(); s.cl={c:g.clip(c) for c in ('Idle','Walk','Run','Carry')}; j=G(R+'next/A_Lead_Jump.glb'); s.jump=j; s.cl['Jump']=j.clip('Jump'); s.len={c:max(v[0][-1] for v in k.values()) for c,k in s.cl.items()}
        pr=prims(g); s.pr=pr; s.co=np.concatenate([p[1] for p in pr]); s.jt=np.concatenate([p[2] for p in pr]); s.w=np.concatenate([p[3] for p in pr]); ib=g.ibm(); s.ibm=np.array([ib[b].reshape(4,4).T for b in s.B]); s.floor=s.co[:,1].min()
        k=[i for i,b in enumerate(s.B) if 'Foot' in b or 'Toe' in b]; s.shoe={sd:np.where((np.isin(s.jt,[i for i in k if s.B[i].startswith(sd)])*s.w).sum(1)>.9)[0] for sd in('Left','Right')}
        s.arm={}
        for b in s.order: s.arm[b]=1 if any(x in b for x in('Shoulder','Arm','Hand')) else .7 if b in('Spine','Spine1','Spine2') else 0
        s.cache={}
    def sample(s,c,t):
        T=min(max(t,0),s.len[c]); o={}
        for b in s.B:
            p,q=s.rest[b]
            for path in('translation','rotation'):
                k=s.cl[c].get((b,path))
                if k is None: continue
                tt,V,_=k; i=max(0,min(len(tt)-2,np.searchsorted(tt,T,'right')-1)); 
                if len(tt)==1: v=V[0]
                else:
                    u=min(1,max(0,(T-tt[i])/(tt[i+1]-tt[i]))); v=V[i]*(1-u)+V[i+1]*u if path=='translation' else lerpq(V[i],V[i+1],u)
                if path=='translation': p=v
                else: q=n(v)
            o[b]=[np.array(p,float),np.array(q,float)]
        return o
    def at(s,P,b):
        p,q=P[b]; b=s.par[b]
        while b: p=P[b][0]+qr(P[b][1],p); q=qm(P[b][1],q); b=s.par[b]
        return p,q
    def pq(s,P,b): return s.at(P,s.par[b])[1] if s.par[b] else np.array([0,0,0,1.])
    def turn(s,P,b,Q): u=s.pq(P,b); P[b][1]=n(qm(qm(qm(qi(u),Q),u),P[b][1]))
    def face(s,P,b,Q): P[b][1]=n(qm(qi(s.pq(P,b)),Q))
    def reach(s,P,a,b,c,T,E):
        A,B,C=[s.at(P,x)[0] for x in(a,b,c)]; l1,l2=np.linalg.norm(B-A),np.linalg.norm(C-B); D,O=n(T-A),n(C-A); L=np.clip(np.linalg.norm(T-A),abs(l1-l2)+.01,(l1+l2)*.998); K=B-A; K=K-O*(K@O); K=qr(between(O,D),K); K=K-D*(K@D)
        if np.linalg.norm(K)<1e-6: s.face(P,c,E); return
        K=n(K); X=(l1*l1-l2*l2+L*L)/(2*L); J=A+D*X+K*np.sqrt(max(0,l1*l1-X*X)); s.turn(P,a,between(B-A,J-A)); s.turn(P,b,between(s.at(P,c)[0]-s.at(P,b)[0],A+D*L-J)); s.face(P,c,E)
    def mix(s,P,Q,w):
        if w<=0: return P
        w=min(w,1); return {b:[P[b][0]*(1-w)+Q[b][0]*w,lerpq(P[b][1],Q[b][1],w)] for b in P}
    def pace_at(s,v):
        w=np.clip((v-220)/200,0,1); w=w*w*(3-2*w); W,Rn=s.len['Walk'],s.len['Run']; cover=(s.pace[0]*W*(1-w)+s.pace[1]*Rn*w)*S; beat=(1-w)/W+w/Rn; more=v/(cover*beat); st=np.clip(more**.4,.5,1.55); return w,st,beat*min(more/st,1.65)
    def evaluate(s,F):
        A=F.get('air',0); jump=s.sample('Jump',F['jt']) if A>0 else None
        if A>=1: return jump
        if F['move']>.001:
            w=F['run']; P=s.sample('Run' if w>=1 else 'Walk',F['ph']*s.len['Run' if w>=1 else 'Walk']); shoe=[s.at(P,x+'Foot') for x in('Left','Right')]
            if 0<w<1: Q=s.sample('Run',F['ph']*s.len['Run']); sh=[s.at(Q,x+'Foot') for x in('Left','Right')]; shoe=[(a[0]*(1-w)+b[0]*w,lerpq(a[1],b[1],w)) for a,b in zip(shoe,sh)]; P=s.mix(P,Q,w)
            ly=-F.get('legyaw',0); Rq=yaw(ly); H=s.at(P,'Hips')[0]; tg=[]
            for p,q in shoe: d=p-H; z=d[1]; d=d*[1,0,1]; d=d+FWD*((d@FWD)*(F['stride']-1)); tg.append((H+qr(Rq,d)+UP*z,qm(Rq,q)))
            P['Hips'][0]=P['Hips'][0]-UP*.10*max(0,F['stride']-1)
            if abs(ly)>.5:
                s.turn(P,'Hips',yaw(ly*.6)); [s.turn(P,b,yaw(-ly*.45/3)) for b in('Spine','Spine1','Spine2')]; s.turn(P,'Neck',yaw(-ly*.15))
            for x,(p,q) in zip(('Left','Right'),tg): s.reach(P,x+'UpLeg',x+'Leg',x+'Foot',p,q)
            if F['move']<.999: P=s.mix(P,s.sample('Idle',F.get('idle',0)),1-F['move'])
        else: P=s.sample('Idle',F.get('idle',0))
        return s.mix(P,jump,A) if A>0 else P
    def skin(s,P,ix=None):
        W={}
        for b in s.order: p,q=P[b]; u=s.par[b]; W[b]=(p,q) if not u else (W[u][0]+qr(W[u][1],p),qm(W[u][1],q))
        M=[]
        for i,b in enumerate(s.B):
            p,q=W[b]; m=np.eye(4); m[:3,:3]=np.stack([qr(q,e) for e in np.eye(3)],1); m[:3,3]=p; M.append((m@s.ibm[i])[:3])
        M=np.array(M); ix=slice(None) if ix is None else ix; c=np.c_[s.co[ix],np.ones(len(s.co[ix]))]; return np.einsum('vk,vkij,vj->vi',s.w[ix],M[s.jt[ix]],c)
    def steady(s,v,ph,ly=0): w,st,_=s.pace_at(v); return s.evaluate(dict(move=1,run=w,stride=st,ph=ph%1,legyaw=ly))
PACES=dict(lead=(140,520),crew=(142.8,530.4),helper=(142.8,530.4),driver=(110.6,277.9))
