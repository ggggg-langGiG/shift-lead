"""Body, hands and boots of the shift lead (cm, y up, z forward, feet on y 0), A-pose 35 deg."""
from sdf import *
HO = np.array([0, 167.0, 1.3])                  # head origin in the body
SH = np.array([17.6, 145.0, -3.0]); EL = np.array([34.2, 121.0, -3.6]); WR = np.array([47.6, 99.9, 2.2])
_o = np.array([PP['shw'], 0, -PP['shb']]); SH, EL, WR = SH+_o, EL+_o, WR+_o          # shoulder breadth, shoulders set back
HIP = np.array([9.4, 93., -.5]); KN = np.array([10.6, 50., .9]); AN = np.array([11.6, 9., -2.2])
def nrm(a): return a/np.linalg.norm(a)
HD = nrm(nrm(WR-EL)+np.array([-.03,-.04,.0]))    # hand axes: D along, L to the thumb, N out of the palm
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
    B = [((8.35,2.98,.02),(4.35,2.55,1.80),(9,17,8),6.5,1.0),((8.60,1.0,-.22),(4.90,3.00,1.92),(13,21,10),1.5,1.03),
         ((8.15,-1.0,-.12),(4.55,2.80,1.88),(16,25,11),-4.,.98),((7.35,-2.85,.18),(3.60,2.02,1.70),(20,28,13),-10,.88)]
    out = []
    for b, L, fl, sp, r in B:
        p = np.array(b, float); a = 0; pts = [p]; s = math.radians(sp)
        for l, g in zip(L, fl):
            a += math.radians(g)
            p = p+l*np.array([math.cos(a)*math.cos(s), math.cos(a)*math.sin(s), math.sin(a)]); pts.append(p)
        out.append(np.c_[pts, np.array([.99,.94,.84,.70])*r])
    t = [np.array([1.7,1.9,1.0]), np.array([5.2,4.2,2.45]), np.array([8.25,5.05,3.2]), np.array([10.4,5.15,3.65])]
    out.append(np.c_[t, [1.25,1.08,1.0,.78]])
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

WEB = np.array([np.r_[(FG[i,0,:3]+FG[i+1,0,:3])/2, (FG[i,0,:3]*.58+FG[i,1,:3]*.42+FG[i+1,0,:3]*.58+FG[i+1,1,:3]*.42)/2] for i in range(3)])
PULP = np.array([np.r_[F[2,:3]*.42+F[3,:3]*.58, nrm(F[3,:3]-F[2,:3]), F[3,3]] for F in FG])      # soft tip of each finger: middle, direction, size
def nail_e(a, s, w): return np.maximum(np.abs(s)-w, np.maximum(-a-.80, a-.56+.40*s*s/w))
NW = .90                                        # half width of the nail over the radius of the tip
@njit(fastmath=True)
def hand_sdf(d, l, n):
    # palm: four metacarpals blended
    p = 1e9
    for i in range(4):
        q = cap(d, l, n, .4, 1.45-.95*i, -.55, FG[i,0,0]-.2, FG[i,0,1]*.97, FG[i,0,2]+.10, 1.30, 1.00)
        p = q if i == 0 else smin(p, q, 1.5)
    p = smin(p, ell(d, l, n, 3.7, 1.95, 1.15, 3.1, 1.5, 1.35), 1.2)      # ball of the thumb
    p = smin(p, ell(d, l, n, 3.9, -2.15, .95, 3.4, 1.15, 1.2), 1.2)      # heel of the hand
    p = smin(p, cap(d, l, n, 7.5, 2.3, .62, 6.7, -2.2, .72, .78, .72), 1.0)     # pads under the fingers
    p = smax(p, -ell(d, l, n, 5.2, -.1, 3.15, 3.0, 1.9, 1.55), 1.4)      # hollow
    p = smin(p, cap(d, l, n, 3.2, 2.6, 1.1, 5.4, 3.0, .90, .95, .60), 2.0)     # skin between thumb and index
    for i in range(3):                                                     # and between the fingers
        p = smin(p, cap(d, l, n, WEB[i,0], WEB[i,1], WEB[i,2]+.05, WEB[i,3], WEB[i,4], WEB[i,5]+.10, .80, .40), .8)
    best = p
    for i in range(5):
        q = 1e9; r3 = PULP[i,6]
        for j in range(3):
            A = FG[i,j]; B = FG[i,j+1]; ux = B[0]-A[0]; uy = B[1]-A[1]; uz = B[2]-A[2]
            t = ((d-A[0])*ux+(l-A[1])*uy+(n-A[2])*uz)/(ux*ux+uy*uy+uz*uz); t = min(1., max(0., t)); w = math.sin(math.pi*t)
            c = cap(d, l, n, A[0],A[1],A[2], B[0],B[1],B[2], A[3], B[3])
            c -= (.05 if i < 4 and j < 2 else 0.)*w*w
            q = c if j == 0 else smin(q, c, .22)
            if j > 0: q -= .012*math.exp(-((d-A[0])**2+(l-A[1])**2+(n-A[2])**2)/(A[3]*1.1)**2)
            elif i < 4:                 # flesh on the palm side of the first phalanx
                q = smin(q, cap(d, l, n, A[0]+ux*.35, A[1]+uy*.35, A[2]+uz*.35+.28, A[0]+ux*.72, A[1]+uy*.72, A[2]+uz*.72+.20, .80*A[3], .76*A[3]), .5)
        # soft tip, towards the palm
        N = NF[i]; x = d-PULP[i,0]+N[6]*.13; y = l-PULP[i,1]+N[7]*.13; z = n-PULP[i,2]+N[8]*.13
        a = x*N[3]+y*N[4]+z*N[5]; u = x*N[6]+y*N[7]+z*N[8]; s = x*N[9]+y*N[10]+z*N[11]
        q = smin(q, ell(a, u, s, .12, 0., 0., 1.30, r3*1.0, r3*1.10), .4)
        k = .9 if i < 4 else 1.6
        far = ss(.6, 3.8, d-FG[i,0,0]) if i < 4 else ss(3.5, 6.5, d)
        best = smin(best, q, k*(1-far)+.12*far)
    if GLOVE > 0:                 # work glove: a layer of leather, no nails or tendons, seams at the fingers
        return best-GLOVE-.05*math.sin(d*2.1+n)*math.sin(l*1.7)
    for i in range(5):            # nails: a flatter plate in a shallow groove, its edge just free of the tip
        N = NF[i]; r = N[12]; x = d-N[0]; y = l-N[1]; z = n-N[2]
        a = x*N[3]+y*N[4]+z*N[5]; u = x*N[6]+y*N[7]+z*N[8]; s = x*N[9]+y*N[10]+z*N[11]
        if abs(a) < 1.4 and abs(s) < 1.2 and u > -.5 and u < .9:
            w = r*NW; e = max(abs(s)-w, max(-a-.80, a-.56+.40*s*s/w)); g = ss(-.35, 0., u)
            best += (.050*math.exp(-((e-.03)/.06)**2)*ss(.62, .40, a)-.035*ss(.0, -.06, e))*g
            best += .06*g*ss(.03, .08, e)*ss(.42, .60, a)           # the tip falls away under the free edge
    # knuckles, and the tendons on the back of the hand
    if n < .3:
        for i in range(4):
            q = cap(d, l, n, 1.6, .9-.55*i, -.9, FG[i,0,0], FG[i,0,1], FG[i,0,2]-.85, .1, .1)
            best -= .07*math.exp(-(max(q, 0.)/.36)**2)*ss(2.5, 5.5, d)
            best -= .07*math.exp(-((d-FG[i,0,0]-.1)**2+(l-FG[i,0,1])**2+(n+.9)**2)/.55)
        for i in range(3):          # valleys between the knuckles
            best += .10*math.exp(-((d-WEB[i,0]+.1)**2/1.2+(l-WEB[i,1])**2/.12+(n+1.1)**2/.5))
    return best

# the arm from the lower upper arm to the wrist: half widths to the thumb side, the little-finger side, the palm side and the back of the hand,
# by distance from the elbow (cm, minus = above it)
ARMT = [(-30,4.9,4.6,4.9,4.5),(-17,4.75,4.3,4.6,4.3),(-13,4.6,4.15,4.35,4.15),(-9,4.4,4.0,4.0,4.0),(-6,4.1,3.85,3.8,3.95),(-3,3.75,3.7,3.8,4.0),(-.5,3.6,3.65,3.9,4.15),(2,3.85,3.72,4.0,4.45),(5,4.12,3.85,4.1,4.65),(8,4.08,3.85,4.05,4.35),(11,3.65,3.5,3.6,3.65),
        (14,3.35,3.2,3.1,3.0),(17,3.08,2.95,2.6,2.5),(20,2.92,2.8,2.22,2.12),(23,2.88,2.8,1.98,1.92),(25.7,2.95,2.9,1.92,1.8),(28,3.0,2.95,1.8,1.62),(31,2.8,2.8,1.6,1.4)]
def armtable():
    from scipy.interpolate import PchipInterpolator as P
    r = np.array(ARMT, float); s = np.arange(-30, 31.01, .5); m = AR/.86 if AR < .86 else 1+(AR/.86-1)*.4; k = np.clip((s-6)/16, 0, 1); k = k*k*(3-2*k)
    from scipy.ndimage import gaussian_filter1d as gs
    return gs(np.stack([P(r[:,0], r[:,i])(s) for i in (1,2,3,4)], 1), 3.2, axis=0, mode='nearest')*(m*(1-k)+math.sqrt(m)*k)[:,None]
AT = armtable()
def _fr(u): l = nrm(HL-u*(HL@u)); n = np.cross(u, l); return np.stack([u, l, n if n@HN > 0 else -n])
AU, AF = _fr(nrm(EL-SH)), _fr(nrm(WR-EL)); AB = nrm(AU[0]+AF[0]); FL_ = float(np.linalg.norm(WR-EL))
@njit(fastmath=True)
def limb(s, l, n):
    i = min(121.49, max(0., (s+30)*2)); j = int(i); f = i-j; f1 = 1-f
    a = AT[j,0]*f1+AT[j+1,0]*f if l > 0 else AT[j,1]*f1+AT[j+1,1]*f
    b = AT[j,2]*f1+AT[j+1,2]*f if n > 0 else AT[j,3]*f1+AT[j+1,3]*f
    u = abs(l)/a; v = abs(n)/b; k = (u**2.12+v**2.12)**(1/2.12)
    if k < 1e-6: return -min(a, b)
    gx = (u/k)**1.12/a; gz = (v/k)**1.12/b; d = (k-1)/math.sqrt(gx*gx+gz*gz)
    t = math.atan2(n, l)*57.29578                    # muscle borders: 0 thumb side, 90 palm side, 180 along the ulna, -90 back of the hand
    if d < 2.:
        d += .17*math.exp(-((t-32)/17)**2)*ss(-3., 1., s)*ss(11., 5., s)
        d += .13*math.exp(-((t+150)/13)**2)*ss(1., 4., s)*ss(18., 10., s)
        d += .08*math.exp(-((t+80)/11)**2)*ss(3., 6., s)*ss(17., 11., s)
        d -= .10*math.exp(-((t+38)/22)**2)*ss(-3., 3., s)*ss(12., 6., s)
    return d
@njit(fastmath=True)
def arm_sdf(X, y, z):
    d = cap(X, y, z, SH[0], SH[1]-1, SH[2], EL[0], EL[1], EL[2], 5.4*AR, 4.35*AR)
    d = smin(d, cap(X, y, z, SH[0]+.3, SH[1]-1.2, SH[2], SH[0]*.72+EL[0]*.28, SH[1]*.72+EL[1]*.28, SH[2]*.72+EL[2]*.28, 5.3*AR, 4.7*AR), 2.)            # deltoid
    m, e = SH*.62+EL*.38, SH*.25+EL*.75
    d = smin(d, cap(X, y, z, m[0], m[1], m[2]+1.0, e[0], e[1], e[2]+.9, 3.9*AR, 3.7*AR), 2.5)             # biceps, along the arm
    # below the biceps the arm is one limb, bent a little at the elbow
    x0 = X-EL[0]; y0 = y-EL[1]; z0 = z-EL[2]; b = x0*AB[0]+y0*AB[1]+z0*AB[2]
    su = x0*AU[0,0]+y0*AU[0,1]+z0*AU[0,2]; lu = x0*AU[1,0]+y0*AU[1,1]+z0*AU[1,2]; nu = x0*AU[2,0]+y0*AU[2,1]+z0*AU[2,2]
    sf = x0*AF[0,0]+y0*AF[0,1]+z0*AF[0,2]; lf = x0*AF[1,0]+y0*AF[1,1]+z0*AF[1,2]; nf = x0*AF[2,0]+y0*AF[2,1]+z0*AF[2,2]
    w = ss(-4., 4., b); L = limb(su, lu, nu)*(1-w)+limb(sf, lf, nf)*w
    if abs(b) < 7:      # point of the elbow with its two dimples and soft creases, the bone ends at the sides
        sm = su*(1-w)+sf*w; lm = lu*(1-w)+lf*w; nm = nu*(1-w)+nf*w; q = math.sqrt(AR/.86)
        L = smin(L, ell(sm, lm, nm, -.2, -2.85*q, .4, 2.2, 1.30, 1.45), 1.2)
        L += .17*gau(sm, lm, nm, .2, -3.3*q, -1.9*q, 1.8, 1.2, .8)+.12*gau(sm, lm, nm, .0, -3.3*q, 2.4*q, 1.5, 1.2, .7)
        L -= .22*gau(sm, lm, nm, -1.2, -.9, 3.9*q, 1.2, 1.1, 1.2)+.12*gau(sm, lm, nm, -.8, -.8, -4.1*q, 1.1, 1.1, 1.2)
        L += .014*math.cos(sm*5.6+.35*nm*nm)*math.exp(-((sm+.4)/1.5)**2)*ss(-1.6, -3.2, lm)*ss(2.6, 1., abs(nm-.4))
    d = d*(1-ss(-17., -11., b))+L*ss(-17., -11., b) if b > -17 else d
    x0 = X-WR[0]; y0 = y-WR[1]; z0 = z-WR[2]
    a = x0*HM[0,0]+y0*HM[0,1]+z0*HM[0,2]; l = x0*HM[1,0]+y0*HM[1,1]+z0*HM[1,2]; n = x0*HM[2,0]+y0*HM[2,1]+z0*HM[2,2]
    if a > -4: d = smax(d, a-2.4, 1.5)
    d = smin(d, ell(a, l, n, -1.7, -1.80, -.80, 1.35, .95, 1.0), 1.0)       # end of the ulna
    # tendons at the inside of the wrist
    d -= (.07*math.exp(-((l-.15)/.22)**2)+.06*math.exp(-((l-.95)/.24)**2))*ss(.8, 1.6, n)*ss(-10, -5, a)*ss(.5, -1.2, a)
    if a > -4: d = smin(d, hand_sdf(a, l, n), 1.4)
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
    d = smin(d, cap(X, y, z, 6, 149.5, -4.5, SH[0]-.6, 146.3, SH[2]-.6, 3.5, 4.6), 4.)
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
