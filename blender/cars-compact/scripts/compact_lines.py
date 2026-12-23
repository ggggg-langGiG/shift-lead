"""Every line on the body: windows, doors, lamps, bumpers, as signed distances (minus inside)."""
import numpy as np, compact_shape as S
from surf import *
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (1.62 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 1.54)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r); return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
def circ(cx, cy, r, u, v, mask): return lambda P: np.maximum(np.hypot(u(P) - cx, v(P) - cy) - r, mask(P))
FRONT, REAR = (lambda P: 1.0 - Z(P)), (lambda P: Z(P) + 1.05)
# ---- the lines: side view (z,y)
DLOP = [(.560, .962, .02), (.165, 1.312, .09), (-.25, 1.352, .5), (-.70, 1.340, .5), (-.985, 1.292, .10), (-1.130, 1.110, .22), (-1.010, .984, .10), (-.5, .968, .3), (0, .962, .3)]
DLO = poly(DLOP, Z, Y); DLOX = lambda P: DLO(P) - .016
DF = poly([(.740, .200, 0), (.742, .40, .1), (.752, .70, .2), (.750, .900, .04), (.612, .960, .05), (.165, 1.352, .11), (-.10, 1.374, .3), (-.352, 1.378, .03), (-.372, .95, .3), (-.348, .62, .3), (-.318, .36, .08), (-.310, .200, 0)], Z, Y)
YC = spline([1.7, 1.3, .9, -.75, -1.3, -1.65], [.318, .290, .238, .238, .290, .330])
arch = lambda P: S.rho(Z(P), Y(P))
CLAD = lambda P: Y(P) - YC(Z(P)); HOLE = lambda P: np.where(X(P) > .42, S.RA - arch(P), -1.)
he = spline([.6, .9, 1.2, 1.4, 1.55, 1.65], [.632, .628, .600, .556, .490, .430])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.752 + .03 * X(P)**2) - Y(P); COWLL = lambda P: (.868 - .20 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, .972, 0), (.555, .960, .06), (.612, .985, .05), (.500, 1.332, .08), (-.5, 1.362, 0)], X, Y, mask=lambda P: -.3 - Z(P)); WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .665, neg(COWLL), lambda P: Y(P) - .972, lambda P: .5 - Z(P), neg(DF))
LC = (.532, .630, .100); LF = circ(*LC, X, Y, FRONT); LFX = lambda P: LF(P) - .013                 # round head lamps
NOS = poly([(-.5, .640, 0), (.300, .632, .02), (.345, .650, .012), (.300, .672, .02), (-.5, .684, 0)], X, Y, mask=FRONT)      # the slim slot between them
IN = poly([(-.5, .305, 0), (.27, .305, .06), (.455, .385, .02), (.440, .432, .02), (.27, .402, .12), (-.5, .392, 0)], X, Y, mask=FRONT)   # the smile
IND = circ(.560, .455, .034, X, Y, FRONT)                                                             # small round indicators
BF = lambda P: np.maximum(1.330 - .12 * (Y(P) - .5) - Z(P), Y(P) - .520)
TG = poly([(-.5, .505, 0), (.470, .505, .05), (.545, .60, .10), (.560, .90, .15), (.540, 1.10, .3), (.470, 1.322, .05), (-.5, 1.352, 0)], X, Y, mask=lambda P: Z(P) - S.RR(Y(P)) - .13)
RW = poly([(-.5, .955, 0), (.430, .955, .07), (.488, 1.00, .06), (.425, 1.262, .07), (-.5, 1.286, 0)], X, Y, mask=REAR)
LR = poly([(.625, .570, .080), (.790, .570, .080), (.790, .895, .080), (.625, .895, .080)], uR, Y, mask=REAR); LRX = lambda P: LR(P) - .009
BR = lambda P: np.maximum(Z(P) + 1.250 + .15 * (Y(P) - .4), Y(P) - .490)
FQ = roundpoly([(1.9, .05, 0), (1.9, 1.1, 0), (.842, 1.1, 0), (.842, .893, .01), (.70, .893, .01), (.70, .05, 0)]); FEND = lambda P: sdpoly(FQ, Z(P), Y(P))
ST = lambda a, b: poly([(a, .468, .008), (a, .512, .008), (b, .512, .008), (b, .468, .008)], Z, Y, mask=lambda P: .4 - X(P))
STR = poly([(-.6, .436, .01), (-.6, .480, .01), (.60, .480, .01), (.60, .436, .01)], X, Y, mask=REAR)
