import sys,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/walkcheck')
from glb import *
R='C:/Users/justi/Desktop/Shift Lead Unreal/handoff/9-people/'
def prims(g):
    o=[]
    for n in g.N:
        if 'mesh' in n:
            for p in g.g['meshes'][n['mesh']]['primitives']:
                a=p['attributes']; o.append((g.g['materials'][p['material']]['name'],g.acc(a['POSITION']),g.acc(a['JOINTS_0']).astype(int),g.acc(a['WEIGHTS_0']),g.acc(p['indices'])[:,0].astype(int).reshape(-1,3)))
    return o
if __name__=='__main__':
    for m,s in(('lead','lead'),('crew','crew'),('helper','crew'),('driver','driver')):
        a,b=G(R+f'faces3/{m}/{m}-hi.glb'),G(R+f'src/{s}-hi.glb'); A,B=prims(a),prims(b); print(m,'skin order same',[a.name[i] for i in a.j]==[b.name[i] for i in b.j],[(p[0],len(p[1]),len(p[4]),'miny %.4f'%p[1][:,1].min()) for p in A],'was',[(p[0],len(p[1]),len(p[4]),'miny %.4f'%p[1][:,1].min()) for p in B])
        for p in A:
            for q in B:
                if p[0].replace('Helper','Crew')==q[0] and len(p[1])==len(q[1]): print('   ',p[0],'pos diff cm',np.abs(p[1]-q[1]).max()*100,'joints same',(p[2]==q[2]).all(),'weights',np.abs(p[3]-q[3]).max(),'tris same',p[4].shape==q[4].shape and (p[4]==q[4]).all(),'moved below 1.40 m',(np.abs(p[1]-q[1]).max(1)>1e-5)[p[1][:,1]<1.4].sum())
