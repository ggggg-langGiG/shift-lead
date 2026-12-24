"""python check.py    what stayed the same, measured: crew-hi.glb and ../helper/helper-hi.glb against src, faces2 and walk2"""
import sys, os, json, numpy as np; D=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,D)
from glb import Glb
R=D+'/../../'; src,f2,wk=Glb(R+'src/crew-hi.glb'),Glb(R+'faces2/crew-hi.glb'),Glb(R+'walk2/crew-hi.glb'); K=1.02; h=lambda X: X.astype(float)*100/K-[0,167,1.3]
def clips(g): return {a['name']:sorted((c['target']['path'],g.j['nodes'][c['target']['node']]['name'],a['samplers'][c['sampler']].get('interpolation','LINEAR'),g.acc(a['samplers'][c['sampler']]['input']).tobytes(),g.acc(a['samplers'][c['sampler']]['output']).tobytes()) for c in a['channels']) for a in g.j['animations']}
def fp(P,F): return np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
for who,p in (('crew',D+'/crew-hi.glb'),('helper',D+'/../helper/helper-hi.glb')):
    g=Glb(p); Hn,Bn=who.capitalize()+'Head',who.capitalize()+'Body'; pr=g.j['meshes'][0]['primitives']; q,b=pr[0],pr[1]; names=[g.j['materials'][x['material']]['name'] for x in pr]; assert names[:2]==[Hn,Bn],names; s,sb=f2.prims['CrewHead'],src.prims['CrewBody']; same=lambda a,i,c,j: a.acc(i).tobytes()==c.acc(j).tobytes()
    print(who,'| head uv, bones, weights, triangles same:',[same(g,q['attributes'][k],f2,s['attributes'][k]) for k in ('TEXCOORD_0','JOINTS_0','WEIGHTS_0')]+[same(g,q['indices'],f2,s['indices'])],'| body everything same:',all([same(g,b['attributes'][k],src,sb['attributes'][k]) for k in sb['attributes']]+[same(g,b['indices'],src,sb['indices'])]))
    sk=lambda x: ([x.j['nodes'][i]['name'] for i in x.j['skins'][0]['joints']],x.acc(x.j['skins'][0]['inverseBindMatrices']).tobytes(),[{k:v for k,v in n.items() if k!='mesh'} for n in x.j['nodes']]); print('  skeleton same:',sk(g)==sk(src)); a,c,w=clips(g),clips(src),clips(wk); print('  clips same as src:',{k:a[k]==c[k] for k in a if k not in('Walk','Run')},'as walk2:',{k:a[k]==w[k] for k in('Walk','Run')},'order',list(a)==list(c))
    P,Q=h(f2.acc(s['attributes']['POSITION'])),h(g.acc(q['attributes']['POSITION'])); N0,N1=f2.acc(s['attributes']['NORMAL']),g.acc(q['attributes']['NORMAL']); F=f2.acc(s['indices']).reshape(-1,3).astype(int); mv=np.abs(Q-P).max(1); nose=(np.abs(P[:,0])<2.7)&(P[:,1]>-4.7)&(P[:,1]<-.9)&(P[:,2]>7.7)
    _,G=np.unique(np.round(P,4),axis=0,return_inverse=True); G=G.ravel(); pp=np.arange(G.max()+1); t=G[F]
    while 1:
        m=pp[t].min(1); o=pp.copy(); np.minimum.at(o,t.ravel(),np.repeat(m,3)); o=o[o]
        if (o==pp).all(): break
        pp=o
    skin=(np.bincount(pp[G])[pp[G]]>1000); e=np.sort(np.concatenate([G[F[:,[0,1]]],G[F[:,[1,2]]],G[F[:,[2,0]]]]),1); ue,ct=np.unique(e,axis=0,return_counts=True); rim=np.isin(G,ue[ct==1].ravel())&(P[:,1]<-12); sp=max(np.ptp(Q[G==i],axis=0).max() for i in np.unique(G[np.bincount(G)[G]>1]))
    print('  points moved',int((mv>1e-4).sum()),'of',len(P),'most cm %.2f'%np.linalg.norm(Q-P,axis=1).max(),'| nose',nose.sum(),'points, moved cm %.5f'%mv[nose].max(),'normals differ %.4f'%np.abs(N1-N0)[nose].max(),'| neck rim',rim.sum(),'moved %.6f'%mv[rim].max(),'| split points apart %.6f'%sp)
    f=F[skin[F[:,0]]]; U=np.r_[np.random.default_rng(0).dirichlet((1,1,1),60),np.eye(3)]
    def lids(X): T=np.einsum('sk,fkc->fsc',U,X[f]); T[...,0]=np.abs(T[...,0])-3.2; T[...,2]-=6.85; r=np.linalg.norm(T,axis=2); return r[(T[...,2]>.35)&(r<1.7)].min()
    a_,b_=fp(P,F)[skin[F[:,0]]],fp(Q,F)[skin[F[:,0]]]; print('  lids nearest the middle of the eye: faces2 %.3f now %.3f cm (eyeball 1.31, 1.39 at the pupil)'%(lids(P),lids(Q)),'| triangles turned over',int((np.einsum('ij,ij->i',a_,b_)<0).sum()),'| normals of length 1',bool(np.allclose(np.linalg.norm(N1,axis=1),1,atol=1e-3)))
    n=0
    for x,nm in zip(pr[2:],names[2:]):
        k=g.acc(x['indices']).size//3; n+=k; J,Wt=g.acc(x['attributes']['JOINTS_0']),g.acc(x['attributes']['WEIGHTS_0']); jn=[g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']]; X=h(g.acc(x['attributes']['POSITION'])); print('  added:',nm,k,'triangles, all on',set(jn[i] for i in J[:,0]),bool((Wt[:,0]==1).all()),'finite',bool(np.isfinite(X).all()),'box',X.min(0).round(1),X.max(0).round(1))
    print('  triangles: head',len(F),'body',g.acc(b['indices']).size//3,'added',n,'| pictures',[i['name'] for i in g.j['images']],'|',round(os.path.getsize(p)/1e6,2),'MB')
