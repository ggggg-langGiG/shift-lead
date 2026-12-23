"""Where the skin is divided: every shut line, lamp and window as a function that is negative inside."""
from surf import *; import sport_shape as S
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.0 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 1.9)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.1 - Z(P)), (lambda P: Z(P) + 1.3)
arch = lambda P: S.rho(Z(P), Y(P)); HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
# windows (side view z,y)
PIL = lambda P: (lambda g: g[1] - g[0])(S.glasshouse(P))                       # windscreen plane minus side plane: 0 along the pillar
DLOP = poly([(.60, .884, .015), (.10, 1.100, .20), (-.28, 1.112, .45), (-.62, 1.088, .35), (-1.00, .968, .025), (-.945, .922, .05), (-.45, .894, .5)], Z, Y, mask=lambda P: .34 - X(P))
DLO = lambda P: np.maximum(smax(DLOP(P), PIL(P) + .030, .02), S.glasshouse(P)[0] - .010)
DLOX = lambda P: np.minimum(DLO(P) - .013, 9.)
ZQ = lambda P: -.612 - .25 * (Y(P) - .9) - Z(P)                                   # the upright between door glass and quarter glass (minus: ahead of it)
DOORLOW = poly([(.610, .178, 0), (.625, .40, .15), (.560, .70, .25), (.470, .868, .02), (.392, .8905, .02), (-.30, .898, .5), (-.605, .912, .02), (-.655, .72, .25), (-.600, .47, .25), (-.520, .33, .1), (-.505, .178, 0)], Z, Y, mask=lambda P: .665 - X(P))
DOOR = OR(DOORLOW, AND(DLOX, ZQ, lambda P: .884 - Y(P)))
WSP = poly([(-.9, .872, 0), (.9, .880, 0), (.9, 1.106, .0), (.45, 1.122, .3), (-.9, 1.142, 0)], X, Y, mask=lambda P: -.24 - Z(P))
WS = lambda P: smax(WSP(P), .036 - PIL(P), .035)
WSX = lambda P: WS(P) - .011
RW = poly([(-.5, -.700, 0), (.470, -.735, .06), (.405, -1.10, .5), (.265, -1.395, .06), (-.5, -1.430, 0)], X, Z, mask=lambda P: .86 - Y(P))
RWX = lambda P: RW(P) - .011
# hood, cowl, boot lid
he = spline([.4, .8, 1.2, 1.6, 1.9], [.600, .560, .520, .455, .36])
HOODF = lambda P: Z(P) - (1.760 - .22 * X(P)**2); COWLL = lambda P: (.628 - .24 * X(P)**2 - 2. * np.maximum(X(P) - .50, 0)**2) - Z(P)
HOOD = lambda P: np.maximum(smax(X(P) - he(Z(P)), HOODF(P), .10), np.maximum(COWLL(P), .5 - Y(P)))
COWL = AND(lambda P: .027 - PIL(P), neg(COWLL), neg(WSX), lambda P: .30 - Z(P), neg(DOOR), lambda P: Y(P) - .905)
LID = lambda P: np.maximum(smax(X(P) - (.60 + .10 * (Z(P) + 1.5)), Z(P) + 1.485 - .10 * X(P)**2, .10), .660 - Y(P))
HV = poly([(.215, 1.205, .02), (.330, 1.235, .02), (.395, 1.02, .02), (.300, .965, .02)], X, Z, mask=lambda P: .5 - Y(P))      # hood vents
# face
LF = poly([(.500, .497, .012), (.80, .516, .2), (1.06, .556, .2), (1.345, .655, .010), (1.12, .632, .25), (.80, .578, .2), (.525, .545, .03)], uF, Y, mask=FRONT)
GR = poly([(-.5, .205, 0), (.500, .205, .05), (.455, .318, .05), (.33, .378, .15), (-.5, .392, 0)], X, Y, mask=FRONT)
IN = poly([(.700, .205, .025), (1.00, .222, .025), (1.075, .400, .03), (.86, .362, .1), (.665, .300, .025)], uF, Y, mask=FRONT)
LIP = AND(lambda P: Y(P) - (.172 + .02 * step(1.55, 1.9, Z(P))), FRONT)
SV = poly([(.782, .585, .012), (.664, .612, .012), (.690, .47, .05), (.735, .405, .02), (.800, .500, .05)], Z, Y, mask=lambda P: .55 - X(P))
NOSE = lambda P: np.maximum(1.560 + .10 * (.6 - Y(P)) - Z(P), -1.)            # bumper cover against the wing
# tail
LR = poly([(.455, .705, .05), (.445, .770, .05), (.80, .790, .2), (1.150, .768, .02), (1.055, .690, .05), (.80, .672, .1)], uR, Y, mask=REAR)
DIFF = AND(lambda P: smin(Y(P) - .300, X(P) * .5 - .5 + 1.0, .01) + .10 * step(.55, .80, X(P)), REAR)
PLATE = poly([(-.5, .405, 0), (.215, .405, .03), (.245, .585, .03), (-.5, .585, 0)], X, Y, mask=REAR)
BUMP = lambda P: np.maximum(Z(P) + 1.700 + .15 * (Y(P) - .6), -1.)
SILL = AND(lambda P: Y(P) - .178, neg(FRONT), neg(REAR))

HANDLE = poly([(-.520, .758, .012), (-.350, .752, .012), (-.352, .778, .012), (-.520, .784, .012)], Z, Y, mask=lambda P: .55 - X(P))
