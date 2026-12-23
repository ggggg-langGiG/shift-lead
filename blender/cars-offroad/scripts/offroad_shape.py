"""The off-roader's body as one formula: a crowned tub and an upright cabin. Axles, arches and lines the panels use."""
from surf import *
ZF, ZR, YW, RW, RA = 1.24, -1.24, .39, .39, .465        # axles, wheel centre height, tyre radius, arch opening
W = spline([2.0, 1.8, 1.4, .8, 0, -.8, -1.4, -1.8, -2.0], [.792, .806, .826, .840, .846, .846, .838, .822, .810])
SEC = spline([.35, .50, .62, .80, .95, 1.05, 1.16, 1.3], [-.040, -.018, -.006, 0., -.003, -.008, -.018, -.045])
YS, YL = .995, .640                                       # shoulder ledge and lower pressing along the side
FZ = spline([.42, .60, .80, .95, 1.05, 1.15], [1.795, 1.826, 1.840, 1.838, 1.828, 1.810])
RR = spline([.42, .60, .90, 1.20, 1.50, 1.80], [-1.795, -1.825, -1.840, -1.834, -1.812, -1.780])
HD = spline([1.9, 1.6, 1.2, .8, 0, -2.], [1.092, 1.112, 1.134, 1.150, 1.158, 1.158])
RF = spline([.8, .3, -.4, -1.1, -1.9], [1.752, 1.788, 1.800, 1.796, 1.770])
DETAIL = 1.                                               # 0 = without the pressings and handle scoops (the light mesh; its normal map carries them)
HANDLES = (.055, -.785)
def rho(z, y):
    """squared-off wheel arch: a fat circle on straight legs"""
    y = np.maximum(y - YW, 0); g = lambda c: (np.abs(z - c)**2.6 + y**2.6)**(1 / 2.6); return np.minimum(g(ZF), g(ZR))
def ledge(y, y0, h, w=.012): return -h * step(y0 - w, y0 + w, y)
def side(z, y):
    if not DETAIL: return W(z) + SEC(y) - .010 * step(YS - .15, YS + .15, y)
    s = W(z) + SEC(y) + ledge(y, YS, .010) - .011 * step(YL + .012, YL - .012, y) * step(1.60, 1.50, np.abs(z))
    for hz in HANDLES: s = s - .020 * np.exp(-(((z - hz) / .082)**6 + ((y - .905) / .036)**6))
    return s
def hood_x(z): return .47 + .06 * (1.8 - z)               # the raised middle of the bonnet
def body(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; x2 = x * x
    s = x - side(z, y)
    rise = .020 * (step(.018, -.030, x - hood_x(z)) if DETAIL else .5) * step(.80, .92, z) * step(1.80, 1.66, z)
    top = y - (HD(z) - .040 * x2 + rise)
    fr = z - (FZ(y) - .050 * x2 - .075 * x2 * x2); rr = RR(y) + .030 * x2 + .05 * x2 * x2 - z
    low = smax(s, top, .085); low = smax(low, fr, .115); low = smax(low, rr, .10); low = smax(low, .44 - y, .04)
    t = y - 1.15; gs = x - (.812 + .010 * z * step(0, 1, -z) * 0 - .080 * t - .060 * t * t)
    ws = .90 * (z - (.905 - .42 * t - .10 * t * t - .060 * x2 - .05 * x2 * x2)); rf = y - (RF(z) - .055 * x2)
    gh = smax(smax(gs, rf, .085), ws, .060); gh = smax(gh, rr, .085); gh = smax(gh, .95 - y, .02)
    return smin(low, gh, .022)
BOX = ((0, .40, -1.92), (.90, 1.86, 1.92))
