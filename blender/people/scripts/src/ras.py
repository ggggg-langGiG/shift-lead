"""Tiny software picture of posed meshes: no Blender. For checking deformation and clothes poking through."""
import sys; sys.path.insert(0,'../pylib')
from rigdef import *
from PIL import Image
@njit(fastmath=True)
def raster(S, N, C, F, H, W, img, zb):
    for t in range(len(F)):
        a, b, c = F[t]; x0,y0,z0 = S[a]; x1,y1,z1 = S[b]; x2,y2,z2 = S[c]
        ar = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(ar) < 1e-9: continue
        i0 = max(0, int(min(x0,x1,x2))); i1 = min(W-1, int(max(x0,x1,x2))+1); j0 = max(0, int(min(y0,y1,y2))); j1 = min(H-1, int(max(y0,y1,y2))+1)
        for j in range(j0, j1+1):
            for i in range(i0, i1+1):
                u = ((x1-i)*(y2-j)-(x2-i)*(y1-j))/ar; v = ((x2-i)*(y0-j)-(x0-i)*(y2-j))/ar; w = 1-u-v
                if u < 0 or v < 0 or w < 0: continue
                z = u*z0+v*z1+w*z2
                if z > zb[j,i]:
                    zb[j,i] = z; n0 = u*N[a,0]+v*N[b,0]+w*N[c,0]; n1 = u*N[a,1]+v*N[b,1]+w*N[c,1]; n2 = u*N[a,2]+v*N[b,2]+w*N[c,2]; l = math.sqrt(n0*n0+n1*n1+n2*n2)+1e-9
                    k = .30+.75*max(0., (-.5*n0+.6*n1+.62*n2)/l)+.12*max(0., n0/l)
                    for q in range(3): img[j,i,q] = (u*C[a,q]+v*C[b,q]+w*C[c,q])*k
def vn(v, f):
    n = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]]); o = np.zeros_like(v)
    for i in range(3): np.add.at(o, f[:,i], n)
    return o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-12)
def shot(parts, pose, az, H=520, W=300, cy=88, hgt=196, el=5, cz=0., cx=0.):
    img = np.full((H,W,3), .20); zb = np.full((H,W), -1e9); a, e = math.radians(az), math.radians(el); R = rx(e)@ry(-az)
    for v, f, c, w in parts:
        p = skin(v, w, pose) if pose else v; n = vn(p, f)@R.T; q = (p-np.array([cx,cy,cz]))@R.T; s = H/hgt; S = np.c_[W/2+q[:,0]*s, H/2-q[:,1]*s, q[:,2]]; raster(S, n, np.broadcast_to(np.asarray(c, float), v.shape).copy(), f.astype(np.int64), H, W, img, zb)
    return (np.clip(img,0,1)**(1/2.2)*255).astype(np.uint8)
def sheet(rows, out): Image.fromarray(np.vstack([np.hstack(r) for r in rows])).save(out)
def raw():
    o = []; W_ = '../work/'
    def add(v, f, c, part): o.append((v, f, c, weights(v, part)))
    D = np.load(SHAPE+'head.npz'); f = D['f'][::1]; k = D['v'][:,1] > -19; add(D['v']+HO, f[k[f].all(1)], (.5,.31,.22), 'head')
    D = np.load(SHAPE+'arm.npz')
    for s in (1,-1): add(D['v']*[s,1,1], D['f'] if s > 0 else D['f'][:,::-1], (.5,.31,.22), 'arm')
    for n, c, p in (('shirt',(.13,.15,.18),'tee'),('vest',(.8,.15,.02),'vest'),('jeans',(.06,.09,.16),'jeans')): D = np.load(SHAPE+n+'.npz'); add(D['v'], D['f'], c, p)
    D = np.load(SHAPE+'boot.npz')
    for s in (1,-1):
        for v, f, c in ((D['uv'],D['uf'],(.18,.09,.04)),(D['sv'],D['sf'],(.03,.03,.03))):
            q = v.copy(); q[:,0] *= s; q = q@ry(math.degrees(.10*s)).T+np.array([AN[0]*s,0,AN[2]]); add(q, f if s > 0 else f[:,::-1], c, 'boot')
    return o
if __name__ == '__main__':
    P = raw(); rows = []
    for n, ts in (('Idle',(0,)),('Walk',(0,.15,.3,.5,.7)),('Run',(0,.2,.45,.7)),('Drive',(0,)),('Push',(.48,)),('Carry',(0,)),('Reach',(0,))):
        for t in ts: p = (CLIPS[n][0] if n in CLIPS else reach)(t); rows.append(np.vstack([shot(P, p, az, 460, 250) for az in (30, 90, 200)]))
    Image.fromarray(np.hstack(rows)).save('../work/poses.png')
