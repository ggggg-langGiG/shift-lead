"""Body, hands and boots of the shift lead (cm, y up, z forward, feet on y 0), A-pose 35 deg."""
from sdf import *
HO = np.array([0, 167.0, 1.3])                  # head origin in the body
SH = np.array([17.6, 145.0, -3.0]); EL = np.array([34.2, 121.0, -3.6]); WR = np.array([47.6, 99.9, 2.2])
HIP = np.array([9.4, 93., -.5]); KN = np.array([10.6, 50., .9]); AN = np.array([11.6, 9., -2.2])
def nrm(a): return a/np.linalg.norm(a)
HD = nrm(nrm(WR-EL)+np.array([-.10,-.12,.0]))    # hand axes: D along, L to the thumb, N out of the palm
HL = np.array([-.10, 0, 1.]); HL = nrm(HL-HD*(HL@HD)); HN = np.cross(HD, HL)
if HN[0] > 0: HN = -HN
HM = np.stack([HD, HL, HN])

def loft(rows, y0, y1, n=80):
    r = np.array(rows, float); ys = np.linspace(y0, y1, n)
    from scipy.interpolate import PchipInterpolator as P
    return np.c_[P(r[:,0], r[:,1])(ys), P(r[:,0], r[:,2])(ys), P(r[:,0], r[:,3])(ys)], y0, (y1-y0)/(n-1)
@njit(fastmath=True)
def lofted(x, y, z, T, y0, dy, p):
    i = (y-y0)/dy; i = min(len(T)-1.001, max(0.0, i)); j = int(i); f = i-j
    a = T[j,0]*(1-f)+T[j+1,0]*f; b = T[j,1]*(1-f)+T[j+1,1]*f; c = T[j,2]*(1-f)+T[j+1,2]*f
    z -= c
    u = abs(x)/a; v = abs(z)/b
    k = (u**p+v**p)**(1/p)
    if k < 1e-6: return -min(a, b)
    gx = (u/k)**(p-1)/a; gz = (v/k)**(p-1)/b
    d = (k-1)/math.sqrt(gx*gx+gz*gz)
    return max(d, max(y0-y, y-(y0+dy*(len(T)-1))))
TB, TB0, TBd = loft(PP['torso'], 80, 150); AR, LR, GLOVE = PP['arms'], PP['legs'], .17 if PP['gloves'] else 0.; BELLY = max(0., PP['torso'][4][2]-10.6)

# ---- hand, local (d along fingers, l to thumb, n palm side)
def rot(ax, a):
    ax = nrm(np.asarray(ax, float)); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def fingers():
    B = [((9.0,2.75,.0),(4.6,2.7,2.0),(14,24,14),6,1.0),((9.4,.80,-.22),(5.0,3.05,2.2),(20,30,18),1.5,1.03),
         ((8.9,-1.15,-.12),(4.7,2.85,2.15),(25,33,20),-4,.98),((8.0,-2.9,.18),(3.7,2.15,1.9),(29,32,20),-10,.86)]
    out = []
    for b, L, fl, sp, r in B:
        p = np.array(b, float); a = 0; pts = [p]; s = math.radians(sp)
        for l, g in zip(L, fl):
            a += math.radians(g)
            p = p+l*np.array([math.cos(a)*math.cos(s), math.cos(a)*math.sin(s), math.sin(a)]); pts.append(p)
        out.append(np.c_[pts, np.array([1.0,.90,.80,.64])*r])
    t = [np.array([1.9,2.0,.9]), np.array([5.2,4.45,2.2]), np.array([8.1,5.35,3.1]), np.array([10.5,5.6,3.75])]
    out.append(np.c_[t, [1.25,1.12,1.02,.74]])
    return np.array(out)                        # 5 x 4 x (d,l,n,r)
FG = fingers()
def nailframes():
    o = []
    for i, F in enumerate(FG):
        a = nrm(F[3,:3]-F[2,:3]); up = np.array([0,0,-1.]) if i < 4 else nrm(np.array([-.35,.75,-.75]))
        up = nrm(up-a*(up@a)); sd = np.cross(a, up); c = F[3,:3]-a*.12+up*(F[3,3]*.62)
        o.append(np.concatenate([c, a, up, sd, [F[3,3]]]))
    return np.array(o)
NF = nailframes()

@njit(fastmath=True)
def hand_sdf(d, l, n):
    # palm: four metacarpals blended
    p = 1e9
    for i in range(4):
        q = cap(d, l, n, 1.0, 1.55-1.05*i*.95, .05, FG[i,0,0]-.15, FG[i,0,1], FG[i,0,2]+.12, 1.28, 1.08)
        p = q if i == 0 else smin(p, q, 1.5)
    p = smin(p, ell(d, l, n, 3.6, 2.05, 1.15, 2.9, 1.5, 1.35), 1.0)      # ball of the thumb
    p = smin(p, ell(d, l, n, 3.8, -2.35, .95, 3.2, 1.2, 1.25), 1.0)      # heel of the hand
    p = smax(p, -ell(d, l, n, 5.4, -.1, 3.1, 3.0, 1.9, 1.6), 1.2)        # hollow
    best = p; fd = 1e9
    for i in range(5):
        q = 1e9
        for j in range(3):
            A = FG[i,j]; B = FG[i,j+1]
            c = cap(d, l, n, A[0],A[1],A[2], B[0],B[1],B[2], A[3], B[3])
            q = c if j == 0 else smin(q, c, .25)
            if i < 4 or j > 0:
                # joint: fuller, with creases on the back
                if j > 0:
                    r2 = (d-A[0])**2+(l-A[1])**2+(n-A[2])**2
                    q -= .07*math.exp(-r2/(A[3]*1.15)**2)
        # pad of the fingertip
        k = .9 if i < 4 else 1.6
        far = ss(1.0, 3.6, d-FG[i,0,0]) if i < 4 else ss(3.5, 6.5, d)
        k = k*(1-far)+.12*far
        best = smin(best, q, k)
    # nails
    if GLOVE > 0:                 # work glove: a layer of leather, no nails or tendons, seams at the fingers
        return best-GLOVE-.05*math.sin(d*2.1+n)*math.sin(l*1.7)
    for i in range(5):
        N = NF[i]; r = N[12]
        x = d-N[0]; y = l-N[1]; z = n-N[2]
        a = x*N[3]+y*N[4]+z*N[5]; u = x*N[6]+y*N[7]+z*N[8]; s = x*N[9]+y*N[10]+z*N[11]
        w = r*.74; cu = u+.32*s*s/r+.10*a*a
        e = max(abs(s)-w, max(-a-.78, a-.62+.35*s*s/w))
        if abs(u) < 1.0:
            best += .055*math.exp(-((e-.02)/.07)**2)*ss(-.1, .2, u+.25)      # groove round the nail
            pl = max(max(e, abs(cu-.14)-.10), -9.)
            best = smin(best, pl, .05)
    # tendons on the back of the hand
    if n < 0:
        for i in range(4):
            q = cap(d, l, n, 1.6, .9-.55*i, -.9, FG[i,0,0], FG[i,0,1], FG[i,0,2]-.85, .1, .1)
            best -= .10*math.exp(-(max(q, 0.)/.33)**2)*ss(2., 5., d)
        for i in range(4):
            best -= .10*math.exp(-((d-FG[i,0,0])**2+(l-FG[i,0,1])**2+(n+.9)**2)/.5)
    return best

@njit(fastmath=True)
def arm_sdf(X, y, z):
    d = cap(X, y, z, SH[0], SH[1]-1, SH[2], EL[0], EL[1], EL[2], 5.7*AR, 4.7*AR)
    m = (SH*.45+EL*.55)
    d = smin(d, ell(X, y, z, m[0]-.2, m[1], m[2]+1.1, 4.4*AR, 7.5, 3.9*AR), 3.5)             # biceps
    f = EL*.70+WR*.30
    fo = cap(X, y, z, EL[0], EL[1], EL[2], f[0], f[1], f[2], 4.6*AR, 4.4*AR)
    fo = smin(fo, cap(X, y, z, f[0], f[1], f[2], WR[0], WR[1], WR[2], 4.25*AR, 2.55), 2.0)
    fo = smin(fo, cap(X, y, z, EL[0]+1.3, EL[1]+2, EL[2]+1.2, f[0]+.9, f[1], f[2]+1.0, 2.6*AR, 2.9*AR), 3.0)
    fo = smin(fo, ell(X, y, z, EL[0]+.4, EL[1]-.3, EL[2]-2.7, 1.7, 2.4, 1.6), 2.2)     # elbow point
    d = smin(d, fo, 3.0)
    # wrist is flat: a little wider thumb to little finger, bone bump on the outside
    x0 = X-WR[0]; y0 = y-WR[1]; z0 = z-WR[2]
    a = x0*HM[0,0]+y0*HM[0,1]+z0*HM[0,2]; l = x0*HM[1,0]+y0*HM[1,1]+z0*HM[1,2]; n = x0*HM[2,0]+y0*HM[2,1]+z0*HM[2,2]
    w = cap(a, l*.80, n*1.12, -5.0, .0, 0., 1.5, .0, 0., 2.62, 2.35)
    d = smin(d, w, 2.0)
    d = smin(d, ell(a, l, n, -1.2, -2.0, -1.2, .9, .8, .75), .9)
    # forearm tendons
    d += .10*math.exp(-((l-.1)/.3)**2)*ss(0,1.2,n)*ss(-9,-4,a)*ss(1.5,-1,a)
    if a > -6: d = smin(d, hand_sdf(a, l, n), 1.6)
    if GLOVE > 0: d = smin(d, max(math.sqrt((l*.86)**2+(n*1.08)**2)-3.15-.10*(-a-1.), abs(a+2.6)-2.2), .5)      # knitted cuff
    return d

@njit(fastmath=True)
def leg_sdf(X, y, z):
    d = cap(X, y, z, HIP[0], HIP[1]-6, HIP[2], KN[0], KN[1]+2, KN[2]-.3, 9.0*LR, 6.0*LR)
    d = smin(d, cap(X, y, z, KN[0], KN[1], KN[2], AN[0], AN[1]+14, AN[2], 5.7*LR, 4.6*LR), 2.5)
    d = smin(d, ell(X, y, z, KN[0]+.2, 36, -2.4, 5.4*LR, 10, 5.0*LR), 2.5)
    return d
@njit(fastmath=True)
def body_sdf(x, y, z):
    X = abs(x)
    d = lofted(X, y, z, TB, TB0, TBd, 2.25)
    d = smin(d, ell(X, y, z, 8.2, 88, -5.2, 8.6, 9, 8), 3.)
    d = smin(d, ell(X, y, z, 8.0, 133, 5.4, 7.6, 6, 4.8), 3.)
    d = smin(d, cap(X, y, z, 6, 149.5, -4.5, 17, 146.3, -3.6, 3.5, 4.6), 4.)
    d = smin(d, leg_sdf(X, y, z), 3.)
    d = smin(d, arm_sdf(X, y, z), 3.5)
    return d

# ---- boot, foot-local: x to the outside, z forward from the ankle, y up
@J
def solew(z):       # half width, centre shift of the sole outline
    t = (z+8.2)/30.2
    w = 3.9+1.55*ss(.35, .72, t)-.55*math.exp(-((t-.42)/.14)**2)
    c = .35*ss(.3, .7, t)-.5*ss(.7, 1.0, t)
    return w, c
@njit(fastmath=True)
def outline(x, z, grow):
    w, c = solew(min(22., max(-8.2, z)))
    # round heel and toe
    w += grow
    d1 = abs(x-c)-w
    hz = -8.2+3.9; tz = 22.0-5.6
    if z < hz: d1 = math.sqrt((x-c)**2+(z-hz)**2*(3.9+grow)**2/(3.9+grow)**2)-(3.9+grow)
    if z > tz: d1 = math.sqrt(((x-c)/(5.3+grow))**2+((z-tz)/(5.6+grow))**2)*5.4-5.4
    return d1
@njit(fastmath=True)
def upper_sdf(x, y, z):
    d = ell(x, y, z, .1, 2.7, 14.4, 4.95, 4.6, 7.3)
    d = smin(d, cap(x, y, z, .3, 4.6, 9.5, .1, 8.6, 3.6, 4.35, 4.3), 3.)
    d = smin(d, cap(x*1.03, y, z, 0, 8.5, .1, 0, 21, -.8, 5.1, 5.7), 3.)
    d = smin(d, ell(x, y, z, 0, 4.2, -3.6, 4.05, 5.6, 4.7), 2.)
    # toe seam and heel counter: stitched overlays
    s1 = z-(10.6+.10*x*x-.32*(y-4))
    d -= .11*ss(-.05, .05, s1)
    s2 = -z-(1.9+.10*(y-6)**2*.35)
    d -= .10*ss(-.05, .05, s2)*ss(12.0, 11.8, y)
    # tongue gap / lace opening
    op = abs(x)-(1.5+.05*(y-6)); up = z*.62+y*.8
    if y > 6.6 and z > 2: d += .28*ss(.12, -.12, op)
    # soft creases where the toes bend
    d += .10*math.sin((z-.25*y)*3.0)*math.exp(-((z-9.4)/1.5)**2)*ss(3.5, 5.5, y)
    return max(d, 2.4-y)
@njit(fastmath=True)
def sole_sdf(x, y, z):
    d = smax(outline(x, z, .55), abs(y-1.55)-1.25, .25)
    w = smax(outline(x, z, .72), abs(y-2.75)-.22, .15)
    lift = .85*math.exp(-((z-2.6)/2.6)**4)+.02*max(z-14, 0)**2*.55
    d = smax(d, lift+.3-y, .15)
    # lugs along the edge
    g = abs(((z+50)/1.55) % 1-.5)-.17
    d = smax(d, -max(max(g*1.55, y-1.15), -(outline(x, z, .55)+.55)), .08)
    d = smax(d, -(abs(y-1.75)-.06) if False else d, .05)
    return min(d, w)

def boot_parts(h=.16):
    out = []
    for fn, hi in ((upper_sdf, (7, 21, 24)), (sole_sdf, (7.5, 3.6, 24))):
        G, P = make_eval(fn); v, f = mesh(G, P, (-7.5, -.3, -11), hi, h); out.append((v, f))
    return out
