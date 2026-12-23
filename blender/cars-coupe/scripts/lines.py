"""every panel, glass and lamp outline of the coupe (all as f<0 inside)"""
from surf import *; import coupe_shape as S
X, Y, Z = (lambda P: np.abs(P[:, 0])), (lambda P: P[:, 1]), (lambda P: P[:, 2])
uF = lambda P: X(P) + .9 * (2.07 - Z(P)); uR = lambda P: X(P) + .9 * (Z(P) + 2.07)
neg = lambda g: (lambda P: -g(P)); AND = lambda *g: (lambda P: np.max([q(P) for q in g], 0)); OR = lambda *g: (lambda P: np.min([q(P) for q in g], 0))
def poly(pts, u, v, r=.03, mask=None):
    Q = roundpoly(pts, r)
    return (lambda P: sdpoly(Q, u(P), v(P))) if mask is None else (lambda P: np.maximum(sdpoly(Q, u(P), v(P)), mask(P)))
FRONT, REAR = (lambda P: 1.2 - Z(P)), (lambda P: Z(P) + 1.35)
arch = lambda P: S.rho(Z(P), Y(P)); HOLE = lambda P: np.where(X(P) > .45, S.RA - arch(P), -1.)
# side glass
DLO = poly([(.488, .903, .015), (-.002, 1.186, .06), (-.30, 1.214, .4), (-.64, 1.186, .25), (-1.045, 1.010, .025), (-.985, .938, .05), (-.55, .912, .4), (.0, .900, .3)], Z, Y)
DLOX = lambda P: DLO(P) - .013
DF = poly([(.640, .1, 0), (.645, .40, .2), (.665, .72, .12), (.640, .868, .05), (.462, .925, .02), (.2, 1.0, .05), (-.50, 1.0, .03), (-.655, .93, .03), (-.660, .78, .25), (-.600, .50, .2), (-.585, .1, 0)], Z, Y)
YC = spline([2.12, 1.7, .85, -.85, -1.6, -2.12], [.232, .222, .222, .230, .270, .330])
CLAD = lambda P: Y(P) - YC(Z(P))
# bonnet and its stripe
he = spline([.6, 1.0, 1.5, 2.0], [.664, .655, .628, .575])
HOODR = lambda P: X(P) - he(Z(P)); HOODF = lambda P: Z(P) - (2.010 - .05 * X(P) - .10 * X(P)**2 - .30 * X(P)**4); COWLL = lambda P: (.838 - .14 * X(P)**2) - Z(P)
HOOD = AND(HOODR, HOODF, COWLL)
STRIPE = lambda P: np.maximum(X(P) - (.186 + .055 * step(2.0, .8, Z(P))), .3 - Z(P)); PIN = lambda P: np.maximum(np.abs(X(P) - (.186 + .024 + .055 * step(2.0, .8, Z(P)))) - .007, .3 - Z(P))
SCOOP = poly([(.040, 1.290, .010), (.150, 1.335, .018), (.158, 1.400, .016), (.040, 1.355, .010)], X, Z, mask=lambda P: .7 - Y(P))
WS = poly([(-.5, .900, 0), (.562, .894, .035), (.598, .912, .03), (.452, 1.208, .05), (-.5, 1.232, 0)], X, Y, mask=lambda P: -.15 - Z(P)); WSX = lambda P: WS(P) - .010
COWL = AND(lambda P: X(P) - .690, neg(COWLL), lambda P: Y(P) - .925, lambda P: .50 - Z(P), neg(DF))
RW = poly([(-.5, .952, 0), (.425, .955, .05), (.470, .985, .05), (.420, 1.182, .06), (-.5, 1.204, 0)], X, Y, mask=lambda P: Z(P) + .55)
# face: one dark slot from lamp to lamp, lower mouth, brake ducts
GR = poly([(-.5, .528, 0), (.285, .528, .02), (.440, .592, .015), (.472, .682, .01), (.36, .678, .03), (-.5, .670, 0)], uF, Y, mask=FRONT)
LF = poly([(.462, .598, .010), (.494, .686, .012), (.86, .704, .2), (1.045, .694, .012), (.970, .628, .03), (.80, .590, .05)], uF, Y, mask=FRONT)
IN = poly([(-.5, .262, 0), (.42, .262, .02), (.500, .405, .025), (-.5, .405, 0)], uF, Y, mask=FRONT)
DUCT = poly([(.640, .285, .015), (.905, .300, .02), (.945, .470, .02), (.875, .478, .02)], uF, Y, mask=FRONT)
BF = lambda P: np.maximum(1.660 + .16 * (Y(P) - .45) - Z(P), np.minimum(Y(P) - (.708 + .030 * step(1.0, .70, uF(P))), uF(P) - .705))
FQ = roundpoly([(2.5, .05, 0), (2.5, 1.3, 0), (.800, 1.3, 0), (.800, .875, .01), (.60, .875, .01), (.60, .05, 0)]); FEND = lambda P: sdpoly(FQ, Z(P), Y(P))
VENT = [poly([(.842 - .042 * i, .520 + .010 * i, .005), (.864 - .042 * i, .520 + .010 * i, .005), (.836 - .042 * i, .672, .005), (.812 - .042 * i, .672, .005)], Z, Y, mask=lambda P: .5 - X(P)) for i in range(3)]
# tail: dark band with the lamps in it
LR = poly([(.255, .662, .012), (.300, .772, .012), (.74, .782, .3), (1.045, .772, .012), (1.015, .700, .02), (.80, .655, .05)], uR, Y, mask=REAR)
BAND = poly([(-.5, .672, 0), (.236, .672, .01), (.270, .760, .01), (-.5, .760, 0)], uR, Y, mask=REAR)
TL = AND(lambda P: X(P) - (.600 + .03 * step(-1.6, -2.1, Z(P))), lambda P: Z(P) + 1.575 + .10 * X(P)**2, lambda P: .795 - Y(P))
BR = lambda P: np.maximum(Z(P) + 1.590 - .14 * (Y(P) - .4), Y(P) - .642)
DIFF = poly([(-.5, .05, 0), (.60, .05, 0), (.515, .345, .03), (-.5, .345, 0)], X, Y, mask=lambda P: Z(P) + 1.85)
FUEL = poly([(-1.02, .845, .02), (-1.02, .765, .02), (-1.13, .775, .02), (-1.13, .858, .02)], Z, Y, mask=lambda P: .5 - P[:, 0])
def draw(P):
    e = lambda g, w=.004: np.abs(g(P)) < w; s = X(P) > .5; out = np.zeros(len(P), bool)
    for g in (HOOD, AND(DF, neg(DLOX)), WS, RW, GR, LF, IN, DUCT, LR, BAND, TL, DLO, *VENT, SCOOP, STRIPE if 0 else HOOD): out |= e(g)
    out |= e(CLAD) | (e(FEND) & (DF(P) > 0)) | (e(BF) & (HOOD(P) > 0) & (LF(P) > 0)) | (e(BR) & (Y(P) > .2)) | (e(DIFF)) | (HOOD(P) < 0) & (STRIPE(P) < 0) & (np.abs(STRIPE(P)) < .006)
    for g in (GR, LF, IN, DUCT, LR, BAND, WS, DLO, RW): out |= (g(P) < -.004) & (np.arange(len(P)) % 3 > 0)
    return out
