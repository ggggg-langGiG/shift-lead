"""blender -b -P make_faces.py -- lead driver     writes ../<who>/<who>-hi.glb and the 2048 pictures. The lead still needs his new clips: go.sh"""
import sys, os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from shapes3 import *; from men import *; import time
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['lead','driver']; fast=os.environ.get('GEO')
for who in a:
    t0=time.time(); D=os.path.join(HERE,'..',who); H=Head(who); H.warp(SHAPE[who],H.skin|H.lash); skin,hair_,cal=MAN[who]; unturn(H) if who=='lead' else 0; H.calm(*cal); cheekskin(H) if who=='lead' else 0; d=H.Q-H.P; print('FACE',who,'moved',H.moved.sum(),'most cm',np.linalg.norm(d,axis=1).max().round(2),'det',H.det[H.skin].min().round(2),H.det[H.skin].max().round(2))
    O=opening(H); import men; men.measure(H) if who=='lead' else 0; print({s:np.c_[v[0],v[1],v[2]][::6].round(2).tolist() for s,v in O.items() if s>0}); out,hp=hair_(H,O); p,n,u,t=out.all(); print('PIECE',who,'triangles',len(t),out.part,'points',len(p),'most',np.abs(p).max(0)); assert len(p)<65535 and np.isfinite(p).all() and np.isfinite(n).all()
    imgs={}
    for k,v in skin(H,O).items(): png(f'{D}/{who}-head-{k}.png',v if k=='color' else v[...,:3]); s=half(v); imgs[f'{who}-head-{k}']=(png(None,s),'image/png') if k=='color' else (jpg(s),'image/jpeg')
    hi={}
    for k,v in hp.items(): png(f'{D}/{who}-hair-{k}.png',v if k=='color' else v[...,:3]); s=half(v); hi[k]=(f'{who}-hair-{k}',png(None,s) if k=='color' else jpg(s),'image/png' if k=='color' else 'image/jpeg')
    j=[i for i,b in enumerate(H.g.j['skins'][0]['joints']) if H.g.j['nodes'][b]['name']=='Head'][0]; H.g.addprim(who.capitalize()+'Hair',(p+[0,167,1.3])*H.k/100,unit(n),u,t,j,hi); H.save(f'{D}/{who}-hi.glb',imgs); print('DONE',who,round(time.time()-t0),'s')
