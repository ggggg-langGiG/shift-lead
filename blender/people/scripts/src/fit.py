"""clearance and girth check of the clothes before draping (no Blender)"""
from garments import *
from head import head_sdf

@njit(fastmath=True)
def full(x, y, z):
    d = body_sdf(x, y, z)
    return min(d, max(head_sdf(x-HO[0], y-HO[1], z-HO[2]), 144-y)) if y > 144 else d
if __name__ == '__main__':
    GB, PB = make_eval(full)
    for n, fn, b in (('shirt', shirt_sdf, 86), ('vest', vest_sdf, 87.5), ('jeans', jeans_sdf, 8)):
        G_, P_ = make_eval(fn); v, f = mesh(G_, P_, (-46, 2 if n == 'jeans' else 74, -20), (46, 97 if n == 'jeans' else 158, 20), 1.25)
        m = (v[:,1] > b)&(v[:,1] < (150 if n != 'jeans' else 96)); X = np.c_[np.abs(v[:,0]), v[:,1:]]; m &= (X[:,0] < 20)|((X-SH)@AX < (24 if n == 'shirt' else 3)); m &= (n == 'jeans')|((v[:,0]/8.3)**2+((v[:,2]+1.6)/8.2)**2+((v[:,1]-153.6)/(5.6+.28*np.clip(v[:,2]+1.6,-4,8)))**2 > 1); d = PB(v[m]); w = v[m]
        bad = w[d < .55]; print('  too close:', len(bad), bad[::max(1,len(bad)//12)].round(0).tolist()) if len(bad) else 0; print(n, 'clearance min %.2f 1%% %.2f median %.2f'%(d.min(), np.percentile(d,1), np.median(d)), 'worst at', w[d.argmin()].round(1))
        if n == 'vest':
            _, PS = make_eval(shirt_sdf); e = PS(w); print('  over shirt min %.2f'%e.min())
        for y in (90,100,108,118,130) if n != 'jeans' else (75,65,50,35,20):
            from skimage.measure import find_contours
            xs, zs = np.arange(-30 if n != 'jeans' else .3, 30, .25), np.arange(-22, 22, .25); g = np.array(np.meshgrid(xs, [y], zs, indexing='ij')).reshape(3,-1).T.astype(float)
            r = []
            for P in (P_, PB):
                q = g.copy(); F = P(q).reshape(len(xs), len(zs)); F = F if n == 'jeans' else np.where(np.abs(xs)[:,None] > 21, 9, F); c = max(find_contours(F, 0), key=len); r.append(np.linalg.norm(np.diff(c, axis=0), axis=1).sum()*.25)
            print('  y', y, 'garment %.0f body %.0f ease %.1f'%(r[0], r[1], r[0]-r[1]))
