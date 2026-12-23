"""Starting shapes of shirt, vest and jeans (before the cloth is dropped on the body)."""
from body import *
from head import head_sdf
def clip(v, f, g, extra=None):
    """keep the part of the mesh where g(v) < 0, cut cleanly along g = 0"""
    s = g; keep = s < 0; V = list(v); F = []; E = {}
    def cut(a, b):
        k = (min(a,b), max(a,b))
        if k not in E:
            t = s[a]/(s[a]-s[b]); t = min(.98, max(.02, t)); E[k] = len(V); V.append(v[a]+(v[b]-v[a])*t)
        return E[k]
    m = keep[f].sum(1); F = [tuple(x) for x in f[m == 3]]
    for t in f[(m == 1) | (m == 2)]:
        k = keep[t]
        if k.sum() == 1:
            i = int(np.argmax(k)); a, b, c = t[i], t[(i+1)%3], t[(i+2)%3]
            F.append((a, cut(a,b), cut(a,c)))
        else:
            i = int(np.argmin(k)); a, b, c = t[i], t[(i+1)%3], t[(i+2)%3]
            p, q = cut(a,b), cut(a,c); F.append((b, c, p)); F.append((c, q, p))
    V = np.array(V); F = np.array(F); u, inv = np.unique(F, return_inverse=True)
    return V[u], inv.reshape(-1, 3)
AX = (EL-SH)/np.linalg.norm(EL-SH); WD = (WR-EL)/np.linalg.norm(WR-EL); LONG = PP['sleeve'] == 'long'; CL, SR = PP['cloth'], PP['sleever']
@njit(fastmath=True)
def skin(x, y, z):             # body and neck together
    d = body_sdf(x, y, z)
    return smin(d, smax(head_sdf(x-HO[0], y-HO[1], z-HO[2]), (147.5-y)*.45, 1.5), 1.5) if y > 138 else d
@njit(fastmath=True)
def trunk(X, y, z):            # the body under the clothes, without arms and legs
    d = lofted(X, y, z, TB, TB0, TBd, 2.25)
    d = smin(d, ell(X, y, z, 8.2, 88, -5.2, 8.6, 9, 8), 3.)
    d = smin(d, ell(X, y, z, 8.0, 133, 5.4, 7.6, 6, 4.8), 4.)
    d = smin(d, cap(X, y, z, 6, 149.5, -4.5, SH[0]-4.0, 146.9, SH[2]-.6, 3.7, 4.3), 4.)
    return smin(d, cap(X, y, z, 0, 142, -3.6, 0, 158, -1.9, 5.6, 5.4), 3.)
@njit(fastmath=True)
def shirt_sdf(x, y, z):
    X = abs(x)
    s = cap(X, y, z, SH[0]-.8, 145.4, SH[2], SH[0]+AX[0]*32, SH[1]+AX[1]*32, SH[2]+AX[2]*32, 5.55, 5.35)
    if LONG:
        s = cap(X, y, z, SH[0]-.8, 145.4, SH[2], EL[0]+.1, EL[1], EL[2]-.2, 6.3*AR+SR*.6, 5.6*AR+SR)
        s = smin(s, cap(X, y, z, EL[0]+.1, EL[1], EL[2]-.2, WR[0]+WD[0]*3, WR[1]+WD[1]*3, WR[2]+WD[2]*3, 5.6*AR+SR, 3.75+SR*.7), 1.5)
    return smin(smin(trunk(X, y, z)-CL, s, 3.), skin(x, y, z)-.75*CL, 1.)
# ---- the vest: follows chest, a slight waist and the hip with a hand's room; no flare. Over a belly it drops from the fullest place, a little inwards
OPENV = PP['vestx'] < 22
def vest_rows():
    from scipy.interpolate import PchipInterpolator as Pc
    T = np.array(PP['torso'], float); A, B, C = [Pc(T[:,0], T[:,i]) for i in (1,2,3)]; o = []; e = .3*(CL-1)
    for y in np.linspace(80, 128, 25):
        hy = max(y, 93); t = min(1, max(0, (126-y)/33)); sag = 4*t*(1-t)
        o.append([A(hy)+2.1-.35*t+.25*sag-(.6 if OPENV else 1.5)*min(1, max(0, (121-y)/10)), C(hy)+B(hy)+1.7-1.0*min(1, max(0, (122-y)/12)), C(hy)-B(hy)-1.7-.9*sag])
    for i in range(len(o)-2, -1, -1): o[i][1] = max(o[i][1], o[i+1][1]-(.30 if OPENV else .42)); o[i][0] = max(o[i][0], o[i+1][0]-.30)
    return np.array([(w+e, (f-b)/2+e, (f+b)/2) for w, f, b in o])
VT, VT0, VTd = vest_rows(), 80., 2.
# soft pipes that start under the chest and open towards the hem: angle from the front (+ = person's left), width, depth, where they start, slant
FLUTE = np.array([(-.42,.15,.5,116,.004),(.36,.13,.45,113,-.005),(-.95,.17,1.0,118,.003),(.88,.16,1.15,120,-.004),(1.42,.17,.9,116,.0),(-1.50,.16,.8,114,.002),(2.05,.15,1.0,122,.003),(2.55,.17,1.15,124,-.002),(3.05,.15,.8,117,.002),(-2.72,.16,1.1,123,.003),(-2.20,.15,.95,120,-.003)])
@njit(fastmath=True)
def flute(x, y, z):
    a = math.atan2(x, z); o = 0.
    for i in range(len(FLUTE)):
        c, w, d, y0, sl = FLUTE[i]; k = a-c-sl*(y0-y); k -= 2*math.pi*round(k/(2*math.pi)); o += .7*d*(math.exp(-(k/w)**2)-.45*math.exp(-((abs(k)-w*2.0)/w)**2))*(1-ss(y0-19, y0+3, y))
    return o
@njit(fastmath=True)
def vest_sdf(x, y, z):
    X = abs(x)
    s = cap(X, y, z, SH[0]-.8, 145.4, SH[2], SH[0]+AX[0]*7., SH[1]+AX[1]*7., SH[2], 6.1*(.3+.7*AR)+SR*.6, 6.1*(.3+.7*AR)+SR)
    t = min(trunk(X, y, z)-CL, skin(x, y, z)-.75*CL) if y > 144 else trunk(X, y, z)-(CL+(min(CL, .8)-CL)*(1-ss(110, 120, y)))
    t = smin(t, s, 4.)-.7
    return smin(t, lofted(X, y, z, VT, VT0, VTd, 2.25)-flute(x, y, z), 1.2)
_vx = PP['vestx']-21.5
def armedge(y, z):              # how far out the vest reaches at each height: cut in over the shoulder, deep below the arm
    f = np.interp(y, [119.5,121.5,123.5,127,132,138,144,149,156], np.array([40,22.6,17.9,15.2,13.6,13.1,13.5,14.2,14.8])+_vx*.4); return f+.7*ss_np(2,-6,z)*ss_np(121,126,y)
def neckline(x, z):             # height of the neck edge: a V in front, a shallow scoop behind
    x = np.abs(x)/PP['neckhole'][0]; k = ss_np(-4.5, 1.5, z); return (1-k)*(150.2+5*(x/8.6)**4)+k*(127.5+24*(x/8.6)**1.12)
@njit(fastmath=True)
def jeans_sdf(x, y, z):
    X = abs(x)
    d = lofted(X, y, z, TB, TB0, TBd, 2.25)-.6
    d = smin(d, ell(X, y, z, 8.2, 88, -5.2, 9.0, 9.4, 8.5), 3.)
    l = cap(X, y, z, HIP[0]+.3, HIP[1]-6, HIP[2], KN[0], KN[1], KN[2]-.2, 9.5*LR, 6.9*(.5+.5*LR))
    l = smin(l, cap(X, y, z, KN[0], KN[1], KN[2]-.2, AN[0], AN[1]-7, AN[2]+.9, 6.9*(.5+.5*LR), 6.7), 3.)
    d = smin(smin(d, l, 3.), body_sdf(x, y, z)-.75, 1.5)
    return max(d, .25-X) if y < 80 else d      # the legs never fuse
