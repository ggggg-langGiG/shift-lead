"""Fast look at the head's distance function (no Blender) + facial measurements. quick.py out.png views px"""
import sys; sys.path.insert(0,'../pylib')
from head import *
from PIL import Image
@njit(parallel=True, fastmath=True)
def shoot(px, az, el, cy, wid, key):
    W = int(px*.85); im = np.zeros((px, W, 3)); D = 60.; ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    fx, fy, fz = -sa*ce, -se, -ca*ce; rx, rz = ca, -sa; ux, uy, uz = -sa*se, ce, -ca*se
    lx, ly, lz = key
    for j in prange(px):
        for i in range(W):
            u = (i-W/2)/px*wid; v = -(j-px/2)/px*wid
            zc = 1. if wid > 20 else 6.
            if wid < 8.5: zc = 0.
            xc = 6.9 if wid == 8. else 0.
            ox = xc-fx*D+rx*u+ux*v; oy = cy-fy*D+uy*v; oz = zc-fz*D+rz*u+uz*v
            t = 35.; hit = False; d = 1.; e = 1.; x = 0.; y = 0.; z = 0.
            for k in range(160):
                x, y, z = ox+fx*t, oy+fy*t, oz+fz*t; d = head_sdf(x, y, z)
                e = math.sqrt((abs(x)-EX)**2+y*y+(z-EZ)**2)-ER+.01; dd = min(d, e)
                if dd < .004:
                    hit = True; break
                t += dd*.7
                if t > 85: break
            if not hit:
                im[j,i,0] = im[j,i,1] = im[j,i,2] = .32; continue
            if e < d:
                nx, ny, nz = (abs(x)-EX)/ER*(1 if x > 0 else -1), y/ER, (z-EZ)/ER; r = math.sqrt((abs(x)-EX)**2+y*y); c0 = c1 = c2 = .62
                if r < .62 and z > EZ: c0, c1, c2 = .13, .08, .04
                if r < .24 and z > EZ: c0 = c1 = c2 = .01
            else:
                h = .015; nx = head_sdf(x+h,y,z)-head_sdf(x-h,y,z); ny = head_sdf(x,y+h,z)-head_sdf(x,y-h,z); nz = head_sdf(x,y,z+h)-head_sdf(x,y,z-h); l = math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9; nx/=l; ny/=l; nz/=l
                c0, c1, c2 = .50, .31, .225
                if z > 5 and abs(y+7) < 2:
                    m = lipmask(abs(x), y-LIPY)*.7; c0 += m*(.42-.50); c1 += m*(.20-.31); c2 += m*(.15-.225)
            sh = 1.; s = .25
            for k in range(40):
                q = head_sdf(x+nx*.08+lx*s, y+ny*.08+ly*s, z+nz*.08+lz*s); sh = min(sh, 7*q/s); s += min(max(q, .08), 1.)
                if sh < 0 or s > 16: break
            sh = max(0., min(1., sh)); ao = 0.
            for k in range(1, 5): ao += (k*.35-head_sdf(x+nx*k*.35, y+ny*k*.35, z+nz*k*.35))/2**k
            ao = max(.15, 1-.9*ao)
            dif = max(0., nx*lx+ny*ly+nz*lz)*sh*2.1+(.50+.22*ny+.25*max(0.,nx*-lx+nz*.6))*ao
            im[j,i,0], im[j,i,1], im[j,i,2] = c0*dif, c1*dif, c2*dif
    return im
VW = {'q':(24,2,-3,30),'f':(0,1,-3,30),'s':(90,0,-3,30),'m':(5,0,-6.5,10),'ms':(75,0,-6.5,10),'mq':(38,3,-6.5,10),'e':(80,0,-1,9),'e2':(24,2,-1.5,8),'e1':(80,0,-1.2,7),'b':(170,0,-3,30)}
def surfz(x, y):
    z = 14.
    while head_sdf(x, y, z) > .002 and z > -12: z -= max(.002, head_sdf(x,y,z)*.6)
    return z
def width(y, zs): 
    return 2*max(next((x for x in np.arange(10,0,-.03) if head_sdf(x,y,z) < 0), 0) for z in zs)
if __name__ == '__main__':
    k = np.array([-.55,.6,.62])/np.linalg.norm([-.55,.6,.62]); px = int(sys.argv[3]); ims = []
    for v in sys.argv[2].split(','):
        a, e, cy, w = VW[v]; aa = math.radians(a); g = aa*.8; kk = (k[0]*math.cos(g)+k[2]*math.sin(g), k[1], -k[0]*math.sin(g)+k[2]*math.cos(g))
        im = shoot(px, aa, math.radians(e), float(cy), float(w), kk); ims.append((np.clip(im,0,1)**(1/2.2)*255).astype(np.uint8))
    Image.fromarray(np.hstack(ims)).save(sys.argv[1])
    ys = (3.5,1.8,.9,.6,.2,-1,-2.5,-3.2,-4.0,-4.5,-5.0,-5.5,-6.0,-6.3,-6.6,-6.9,-7.2,-7.6,-8.2,-9,-10,-10.8); P = {y: surfz(0.,float(y)) for y in ys}
    print('profile', {y: round(float(z),2) for y, z in P.items()})
    yy = np.arange(-.6,1.6,.05); zz = [surfz(0.,float(y)) for y in yy]; i = int(np.argmin(zz)); nas = (yy[i], zz[i])
    f = lambda a, b: [(float(y), surfz(0.,float(y))) for y in np.arange(a, b, .05)]
    ul = max(f(-6.55,-5.4), key=lambda t: t[1]); ll = max(f(-8.1,-6.7), key=lambda t: t[1]); pog = max(f(-10.9,-9), key=lambda t: t[1]); sn = (-4.75, surfz(0.,-4.75)); gl = max(f(1.2,3), key=lambda t: t[1]); tip = max(f(-3.8,-2.4), key=lambda t: t[1])
    print('nasion y,z %.2f %.2f'%nas, '| ahead(+)/behind(-) of the nasion line, cm: upper lip %.2f lower lip %.2f chin %.2f nose tip %.2f'%(ul[1]-nas[1], ll[1]-nas[1], pog[1]-nas[1], tip[1]-nas[1]))
    ang = lambda a, b, c: math.degrees(math.acos(np.dot(nrm2(a,b), nrm2(c,b))))
    nrm2 = lambda a, b: (np.array(a)-np.array(b))/np.linalg.norm(np.array(a)-np.array(b))
    print('convexity', round(ang(gl, sn, pog),1), 'nose-lip angle', round(ang((next(y for y in np.arange(-6,-3,.02) if head_sdf(0.,float(y),float(sn[1]+.55)) < 0), sn[1]+.55), sn, ul),1), 'lips to nose-chin line', [round(l[1]-(tip[1]+(pog[1]-tip[1])*(l[0]-tip[0])/(pog[0]-tip[0])),2) for l in (ul, ll)])
    print('face widths', {y: round(float(width(float(y), np.arange(3.2 if y > -4.6 else (-.5 if y > -7.5 else 4.2), 9, .4))),1) for y in (3,1,0,-1,-2,-3,-4,-5,-6,-7,-8,-9,-10)})
    ex = []
    for y in np.arange(-5,3,.2):
        for z in np.arange(-3.6,2.6,.2):
            x = next((x for x in np.arange(11,6,-.04) if ear(x,float(y),float(z)) < 0), 0)
            if x: ex.append((x,y,z))
    ex = np.array(ex); i = ex[:,0].argmax(); r = ex[i]; b = next(x for x in np.arange(9,3,-.03) if head_sdf(x, r[1], ex[:,2].min()-.6) < 0)
    print('ear top %.1f bottom %.1f front %.1f back %.1f'%(ex[:,1].max(), ex[:,1].min(), ex[:,2].max(), ex[:,2].min()), 'rim at', r.round(2), 'stands off the skull', round(r[0]-b,2))
