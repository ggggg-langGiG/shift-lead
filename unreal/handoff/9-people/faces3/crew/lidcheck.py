"""blender -b -P lidcheck.py    looks at each eye from the front half of a globe: does the eyeball ever show through a lid (above the upper or below the lower edge)?"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from hair import *
E0=Man(); 
for who,p in (('faces2',F2+'/crew-hi.glb'),('crew',HERE+'/crew-hi.glb'),('helper',HERE+'/../helper/helper-hi.glb')):
    g=Glb(p); q=[v for k,v in g.prims.items() if k.endswith('Head')]; q=g.j['meshes'][0]['primitives'][0]; Q=(g.acc(q['attributes']['POSITION'])*100/1.02-[0,167,1.3]).astype(float); F=E0.F; tr=lambda m: BVHTree.FromPolygons([Vector(x) for x in Q],[tuple(map(int,f)) for f in F[m[F[:,0]]]]); s,e=tr(E0.skin),tr(E0.eye); bad=n=op=0
    for sg in (1,-1):
        for yaw in np.arange(-60,61,4):
            seq=[]
            for a in np.arange(-60,61,1.):
                y,r=np.radians(yaw),np.radians(a); d=Vector((np.sin(y)*np.cos(r),np.sin(r),np.cos(y)*np.cos(r))); o=Vector((sg*3.2,0,6.85))+d*3.2; hs,he=s.ray_cast(o,-d,3.0)[3],e.ray_cast(o,-d,3.0)[3]; seq.append(he is not None and (hs is None or he<hs))
            v=np.array(seq); n+=len(v); op+=v.sum(); i=np.where(v)[0]
            if len(i): c=60; runs=np.split(i,np.where(np.diff(i)>1)[0]+1); bad+=len(i)-max(map(len,runs))
    print('LIDS',who,'looks',n,'eyeball seen',int(op),'seen through a lid',int(bad))
