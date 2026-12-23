"""The pickup's outside as formulas: CAB (cab + nose) and BED are two bodies that share one side, plus the two steel bumpers."""
from surf import *
ZF, ZR, YW, RA, XW = 1.47, -1.68, .376, .452, .762       # axles, wheel centre, arch opening, wheel middle
CABZ, BEDZ, TAIL = -1.000, -1.026, -2.600                 # back of cab, front of bed, tailgate face
W = spline([2.4, 2.1, 1.47, .9, 0, -1.0, -1.7, -2.2, -2.6], [.838, .868, .884, .888, .889, .889, .888, .882, .872])
SEC = spline([.32, .42, .52, .65, .82, .99, 1.10, 1.20, 1.30], [-.075, -.040, -.018, -.010, -.0095, -.004, .0, -.012, -.040])
YS = spline([2.4, 1.5, .5, -.5, -1.5, -2.6], [1.062, 1.083, 1.096, 1.104, 1.110, 1.116])      # shoulder crease
YL = spline([2.4, 1, 0, -1, -2.6], [.615, .615, .615, .62, .63])                                # lower crease
FZ = spline([.32, .52, .70, .84, 1.00, 1.11, 1.19, 1.28], [2.33, 2.362, 2.378, 2.384, 2.378, 2.362, 2.330, 2.25])
HD = spline([2.4, 2.2, 1.9, 1.5, 1.0, .5, 0, -1.0], [1.160, 1.180, 1.200, 1.218, 1.234, 1.243, 1.248, 1.252])
BG = spline([1.1, .8, .2, -.4, -.8, -1.05], [.775, .795, .812, .814, .808, .798])
ZW = spline([1.05, 1.20, 1.35, 1.55, 1.70, 1.88], [1.090, .945, .802, .610, .468, .300])
RF = spline([.6, .3, 0, -.4, -.8, -1.05], [1.775, 1.812, 1.834, 1.842, 1.832, 1.815])
BT = spline([2.4, 1.4, 0, -1.6, -2.6], [.43, .405, .395, .405, .48])
RAIL = lambda z: 1.262 - .004 * (z + 1.8)
HANDLES = (.06, -.745)
def rho(z, y): return np.minimum(np.hypot(z - ZF, y - YW), np.hypot(z - ZR, y - YW))
def flare(z, y):
    q = 9.
    for zc in (ZF, ZR):
        a = .605 - .25 * step(.48, 1.08, y); u = np.abs(z - zc) / a; v = np.abs(y - .20) / .795
        q = np.minimum(q, (u**7 + v**7 + 1e-9)**(1 / 7.))
    return .036 * (1 - step(.925, 1.035, q))
def side(z, y):
    d = y - YS(z); r = .006; s = W(z) + SEC(y) - .10 * (np.sqrt(d * d + r * r) - r)
    d = y - YL(z); s = s - .10 * (np.sqrt(d * d + r * r) - r) * np.exp(-(d / .22)**2)
    for hz in HANDLES: s = s - .016 * np.exp(-(((z - hz) / .072)**4 + ((y - 1.022) / .030)**4))
    return s + flare(z, y)
def hood(x, z):
    e = .455 + .075 * (z - 1.0) / 1.4; dome = .024 * step(-.035, .035, e - x) - .010 * step(-.03, .10, .30 - x)      # raised middle with a shallow valley
    return HD(z) - .055 * x * x + dome * (1 - step(1.12, .98, z) if 0 else step(.95, 1.10, z))
def front(x): return .055 * x * x + .075 * x**4
def cab(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y); top = .98 * (y - hood(x, z)); fr = z - (FZ(y) - front(x))
    low = smax(s, top, .070); low = smax(low, .95 * fr, .120); low = smax(low, CABZ - z, .05); low = smax(low, BT(z) - y, .04)
    gs = .97 * (x - (BG(z) - .165 * (y - 1.20) - .15 * (y - 1.20)**2)); ws = .69 * (z - (ZW(y) - .12 * x2 - .08 * x2 * x2)); rf = y - (RF(z) - .085 * x2)
    rc = CABZ + .075 * np.maximum(y - 1.2, 0) + .045 * x2 - z
    gh = smax(smax(gs, rf, .10), ws, .060); gh = smax(gh, rc, .07); gh = smax(gh, 1.05 - y, .02)
    return smin(low, gh, .030)
def tailz(x, y):
    a, b = x - .655 + .045, np.abs(y - .965) - .178 + .045; q = np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - .045; press = .011 * (1 - step(-.022, .004, q))
    return TAIL + .016 * step(1.17, 1.262, y) * -1 + press + .035 * x**4
def bed(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    s = x - side(z, y); top = y - RAIL(z); b = smax(s, top, .045); b = smax(b, tailz(x, y) - z, .055); b = smax(b, z - BEDZ, .03); return smax(b, BT(z) - y, .04)
def bumpF(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    fr = z - (2.432 - .055 * x * x - .085 * x**4 - .9 * np.maximum(np.abs(y - .565) - .075, 0)**2 * 6)
    s = x - (.905 - .55 * np.maximum(z - 2.0, 0)**2 * .6); b = smax(s, .95 * fr, .16); b = smax(b, y - .680, .022); return smax(b, .425 + .05 * step(.55, .85, x) - y, .03)
def bumpR(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    dip = .055 * (1 - step(.24, .30, x))                                   # the middle steps down for the plate and the tailgate
    b = smax((-2.745 + .05 * x**4) - z, x - .905, .07); b = smax(b, y - .690, .014); b = smax(b, 0.485 + .035 * step(.45, .85, x) - y, .02); return smax(b, z + 2.485, .02)
BOXA = ((0, .30, -1.04), (.98, 1.90, 2.42)); BOXB = ((0, .30, -2.68), (.98, 1.32, -1.0))
