"""Where the panels, windows and lamps are cut out of the skin."""
from kit import *
import hatch_shape as S
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.05 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.0)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.15 - Z(P)), (lambda P: Z(P) + 1.3)
SY = lambda z: .238 + .012 * np.clip(-z, -1, 1)                                                     # top of the black sill
DLO = poly([(.735, .948, .018), (.045, 1.323, .09), (-.35, 1.344, .5), (-.80, 1.333, .4), (-1.005, 1.302, .07), (-1.165, 1.120, .035), (-1.075, 1.012, .06), (-.55, .985, .4), (0, .966, .3)], Z, Y)
DLOX = lambda P: DLO(P) - .015
DF = poly([(.800, .10, 0), (.805, .40, .1), (.850, .62, .2), (.872, .83, .1), (.855, .930, .03), (.765, .965, .04), (.055, 1.352, .11), (-.205, 1.370, .02), (-.217, .98, .3), (-.195, .50, .5), (-.195, .10, 0)], Z, Y)
DR = poly([(-.1995, .10, 0), (-.1995, .50, .5), (-.2215, .98, .3), (-.2095, 1.370, .02), (-.60, 1.376, .3), (-1.030, 1.343, .06), (-1.215, 1.125, .07), (-1.190, .98, .15), (-1.105, .84, .12), (-.93, .715, .2), (-.795, .54, .15), (-.745, .36, .1), (-.740, .10, 0)], Z, Y)
arch = lambda P: S.rho(Z(P), Y(P))
HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
SILL = AND(lambda P: Y(P) - SY(Z(P)), lambda P: np.abs(Z(P) - .005) - 1.05)
he = spline([.8, 1.2, 1.6, 1.85, 2.0], [.735, .725, .690, .635, .590])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: (.704 + .062 * X(P)) - Y(P); COWLL = lambda P: (1.082 - .19 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
WS = poly([(-.5, .966, 0), (.640, .950, .05), (.692, .972, .04), (.555, 1.366, .06), (-.5, 1.388, 0)], X, Y, mask=lambda P: -.3 - Z(P))
WSX = lambda P: WS(P) - .012
COWL = AND(lambda P: X(P) - .735, neg(COWLL), lambda P: Y(P) - .966, lambda P: .70 - Z(P), neg(DF))
LF = poly([(.405, .630, .012), (.415, .672, .012), (.80, .716, .3), (1.245, .783, .02), (1.275, .766, .012), (1.10, .683, .06), (.90, .600, .05), (.80, .592, .04), (.66, .625, .08)], uF, Y, mask=FRONT)
GR = poly([(-.5, .588, 0), (.33, .588, .02), (.395, .620, .02), (.385, .668, .015), (-.5, .672, 0)], X, Y, mask=FRONT)
IN = poly([(-.5, .238, 0), (.500, .238, .03), (.545, .275, .03), (.415, .462, .03), (-.5, .468, 0)], X, Y, mask=FRONT)
FOG = poly([(.690, .262, .025), (.965, .285, .03), (1.000, .530, .02), (.950, .560, .02), (.835, .400, .06)], uF, Y, mask=FRONT)
SKF = AND(lambda P: Y(P) - .213, lambda P: 1.55 - Z(P))
BF = lambda P: np.maximum(1.50 + 1.2 * (Y(P) - .60) - Z(P), np.minimum(Y(P) - .683, uF(P) - .50))
TG = poly([(-.5, .508, 0), (.52, .508, .05), (.625, .610, .08), (.680, .88, .12), (.615, 1.15, .3), (.550, 1.347, .05), (-.5, 1.372, 0)], X, Y, mask=lambda P: Z(P) - S.RR(Y(P)) - .115)
RW = poly([(-.5, .994, 0), (.545, .994, .05), (.592, 1.022, .05), (.505, 1.312, .06), (-.5, 1.326, 0)], X, Y, mask=REAR)
LR = poly([(.405, .846, .010), (.425, .892, .012), (.85, .906, .3), (1.215, .926, .015), (1.225, .908, .012), (1.090, .780, .03), (.900, .742, .03), (.800, .752, .03), (.760, .818, .05)], uR, Y, mask=REAR)
SKR = poly([(-.5, 0, 0), (.80, 0, 0), (.80, .285, .03), (.64, .315, .03), (.555, .440, .03), (-.5, .440, 0)], X, Y, mask=lambda P: Z(P) + 1.72)
BR = lambda P: np.maximum(Y(P) - np.minimum(.615 + .72 * (-1.50 - Z(P)), .757), Z(P) + 1.35)
FQ = roundpoly([(2.5, 0, 0), (2.5, 1.1, 0), (.955, 1.1, 0), (.955, .950, .01), (.775, .950, .01), (.775, 0, 0)]); FEND = lambda P: np.maximum(sdpoly(FQ, Z(P), Y(P)), -1.)
FLAP = lambda P: np.where(X(P) > .5, (np.abs((Z(P) + 1.42) / .078)**4 + np.abs((Y(P) - .830) / .066)**4)**.25 * .07 - .07, 1.)
