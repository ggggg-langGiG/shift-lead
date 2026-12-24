import json,struct,sys,numpy as np
R='C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/'
class G:
    def __init__(s,f):
        b=open(f,'rb').read();n=struct.unpack_from('<I',b,12)[0];s.g=json.loads(b[20:20+n]);s.b=b[28+n:];s.N=s.g['nodes'];s.par={c:i for i,x in enumerate(s.N) for c in x.get('children',[])};s.j=s.g['skins'][0]['joints'];s.name={i:s.N[i]['name'] for i in s.j}
    def acc(s,i):
        a=s.g['accessors'][i];v=s.g['bufferViews'][a['bufferView']];T={5126:'<f4',5123:'<u2',5121:'u1',5125:'<u4',5122:'<i2',5120:'i1'}[a['componentType']];k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16,'VEC2':2}[a['type']];d=np.dtype(T);st=v.get('byteStride') or d.itemsize*k;o=v.get('byteOffset',0)+a.get('byteOffset',0)
        x=np.stack([np.frombuffer(s.b,d,k,o+q*st) for q in range(a['count'])]).astype(float)
        if a.get('normalized'): x/=np.iinfo(d).max
        return x
    def rest(s): return {s.name[i]:(np.array(s.N[i].get('translation',[0,0,0])),np.array(s.N[i].get('rotation',[0,0,0,1]))) for i in s.j}
    def parents(s): return {s.name[i]:s.name.get(s.par.get(i)) for i in s.j}
    def ibm(s): m=s.acc(s.g['skins'][0]['inverseBindMatrices']);return {s.name[i]:m[k] for k,i in enumerate(s.j)}
    def clip(s,n):
        a=next(a for a in s.g['animations'] if a['name']==n);o={}
        for c in a['channels']:
            q=a['samplers'][c['sampler']];o[(s.name.get(c['target']['node'],s.N[c['target']['node']]['name']),c['target']['path'])]=(s.acc(q['input'])[:,0],s.acc(q['output']),q.get('interpolation','LINEAR'))
        return o
    def world(s,cl,t):
        r=s.rest();W={}
        def loc(b):
            p,q=r[b]
            for path in('translation','rotation'):
                if (b,path) in cl:
                    T,V,I=cl[b,path];i=max(0,min(len(T)-2,np.searchsorted(T,t,'right')-1)) if len(T)>1 else 0
                    if len(T)==1:v=V[0]
                    else:
                        u=min(1,max(0,(t-T[i])/(T[i+1]-T[i])));a,c=V[i],V[i+1]
                        if I=='STEP':v=a
                        else:
                            if path=='rotation' and a@c<0:c=-c
                            v=a*(1-u)+c*u
                    if path=='translation':p=v
                    else:q=v/np.linalg.norm(v)
            x,y,z,w=q;m=np.eye(4);m[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];m[:3,3]=p;return m
        P=s.parents()
        def go(b):
            if b not in W:W[b]=(go(P[b]) if P[b] else np.eye(4))@loc(b)
            return W[b]
        for b in P:go(b)
        return W
_i=G.__init__
def _n(s,f): _i(s,f); s.names=lambda:[a['name'] for a in s.g['animations']]; s.rw=s.world({},0)
G.__init__=_n
