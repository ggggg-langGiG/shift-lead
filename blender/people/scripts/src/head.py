"""The shift lead's head: every shape is written here by hand as distance functions. Origin = midway between the eyes in height, ear canal in depth."""
from sdf import *
SETB, JAWX, JAWR, SKW = PP['setback'], PP['jawx'], PP['jawr'], PP['skull']; CHY, CHZ, CHA, CHB, CHC = PP['chin']; CHEEK, BONE, MUZ, JOWL = PP['cheek'], PP['bone'], PP['muzzle'], PP['jowl']
NOSW, NOSZ, BRI, TIPR, LIPF, LIPO, BROW = PP['nosew'], PP['nosez'], PP['bridge'], PP['tip'], PP['lipfull'], PP['lipout'], PP['brow']
LIDU, LIDL, HOOD, BAG, FOLDD, EARS, ADAM = PP['lidu'], PP['lidl'], PP['hood'], PP['bag'], PP['fold'], PP['ears'], PP['adam']; NK0, NK1 = PP['neck']; FLEN, FWID, FTOP = PP['flen'], PP['fwid'], PP['ftop']
SOFT = PP.get('soft', 0.)     # 0 = strong cheekbones over a hollow cheek .. 1 = low flat cheekbones, full cheek, fuller jaw corner
_g = lambda k, d=0.: float(PP.get(k, d))      # extra shape numbers, all neutral unless a person sets them
MOUW, SMILE, EARW, EARX, EARO, BACK, SLOPE, MLF, STRT, RIDGE, CHW, LIPL = _g('mouw', 1.), _g('smile'), _g('earw', 1.), _g('earx'), _g('earo'), _g('back'), _g('slope'), _g('mlf'), _g('straight'), _g('ridge'), _g('chinw'), _g('liplow', 1.)
EX, EY, EZ, ER = 3.2, 0.0, 6.85, 1.32     # eyeball centre, radius

LIPY = .28
LIP_U = curve([(0,-6.50,9.98,.33),(.5,-6.38,10.0,.37),(1.25,-6.53,9.76,.33),(2.0,-6.74,9.25,.22),(2.6,-6.88,8.6,.08)], 14)
LIP_L = curve([(0,-7.24,9.78,.42),(.7,-7.22,9.73,.40),(1.45,-7.10,9.42,.33),(2.1,-6.97,9.0,.20),(2.6,-6.89,8.55,.08)], 14)
SLIT  = curve([(0,-6.87,10.35,.045),(.6,-6.81,10.28,.045),(1.2,-6.86,10.0,.05),(1.9,-6.87,9.45,.045),(2.62,-6.92,8.82,.02)], 14)
BRIDGE = curve([(0,.95,8.5,.50),(0,-.3,9.0,.45),(0,-1.4,9.72,.55),(0,-2.6,10.22,.58),(0,-3.1,10.42,.62)], 12)
WING = curve([(.45,-3.38,10.42,.46),(1.02,-3.44,10.12,.50),(1.40,-3.62,9.72,.50),(1.42,-3.92,9.1,.40)], 40)
WCREASE = curve([(1.02,-2.72,10.35,.05),(1.62,-2.95,9.75,.05),(1.98,-3.45,9.15,.05),(1.92,-4.15,8.95,.05)], 48)
NOSTRIL = curve([(.36,-4.18,10.5,.15),(.62,-4.16,10.2,.27),(.88,-4.16,9.85,.27),(.98,-4.15,9.5,.17)], 10)
CORNER = curve([(3.30,-6.0,8.2,.05),(3.42,-6.6,8.0,.05),(3.36,-7.3,8.0,.05)], 8)
if STRT > 0:
    FOLD = curve([(2.25,-3.3,9.0,.05),(2.75,-4.2,8.9,.08),(3.35,-5.3,8.4,.1),(3.75,-6.4,7.8,.1),(3.8,-7.3,7.5,.05)], 16)
if STRT > 0:      # straight bridge, round lifted tip, clear wings; own creases and nostrils
    WCREASE = curve([(1.08,-3.05,10.7,.04),(1.42,-2.90,10.2,.04),(1.90,-2.98,9.55,.05),(2.20,-3.40,9.1,.05),(2.22,-3.85,8.95,.02)], 48)
    NOSTRIL = curve([(.52,-4.40,11.25,.16),(.78,-4.36,11.0,.29),(.96,-4.32,10.5,.34),(1.02,-4.40,9.95,.25)], 10)
SCAPHA = curve([(.55,2.35,.86,.2),(-.45,2.35,.98,.24),(-1.28,1.55,1.02,.26),(-1.38,.2,.95,.24),(-1.0,-1.1,.8,.2)], 16)
FOLD  = curve([(1.75,-3.5,9.5,.1),(2.3,-4.5,9.2,.1),(2.85,-5.7,8.75,.1),(3.15,-6.8,8.2,.1)], 12)
# ear, local: a = forward, b = up, c = out from the head
HELIX = curve([(.55,-.25,.05,.17),(.95,.35,.25,.2),(1.15,1.2,.45,.22),(.75,2.35,.62,.24),(-.3,2.95,.78,.26),(-1.35,2.45,.92,.27),(-1.8,1.2,.95,.27),(-1.6,-.3,.88,.24),(-1.1,-1.5,.7,.22),(-.55,-2.4,.5,.24)], 30)
ANTI  = curve([(.45,1.75,.42,.12),(-.45,1.45,.66,.2),(-.9,.7,.75,.25),(-.95,-.3,.7,.25),(-.6,-1.15,.6,.24),(-.05,-1.45,.5,.2)], 18)
ANTI2 = curve([(-.2,2.15,.5,.12),(-.6,1.6,.62,.18),(-.85,.9,.72,.22)], 8)

@J
def lid_u(t, s):   # upper lid margin height, t 0 inner .. 1 outer
    t = min(1.0, max(0.0, t)); q = 4*t*(1-t)
    return -.14+.22*t + LIDU*(.335+.02*s)*q**.62*(1.12-.24*t)-HOOD*q*ss(.35,1.0,t)
@J
def lid_l(t, s):
    t = min(1.0, max(0.0, t)); q = 4*t*(1-t)
    return -.14+.22*t - LIDL*.50*q**.75*(.80+.34*t)

@J
def lipcurves(X):
    # line between the lips: dips under the bow, lifts, then falls slightly to the corner
    m = -6.88-.075*math.exp(-(X/.42)**2)+.035*math.exp(-((X-1.05)/.55)**2)-.09*ss(1.5, 2.6, X)
    u = max(0., 1-(X/2.62)**1.6); l = max(0., 1-(X/2.52)**(2.7 if STRT == 0 else 2.4))
    return m, LIPF*.70*u+(.05 if STRT == 0 else .10)*math.exp(-((X-.48)/.30)**2)-(.045 if STRT == 0 else .07)*math.exp(-(X/.24)**2)+.001, LIPL*(.5+.5*LIPF)*.96*l+.001
@J
def lipform(q):        # q 0 at the line .. 1 at the border: rolls out of the line, melts into the skin
    r = 1-(1-min(q/.50, 1.))**2
    return r*(1-.80*ss(.55, 1.45, q))-.20*ss(.0,.5,q)*ss(1.75, 1.2, q)*0
@J
def lips(X, y):
    X = X/MOUW; y = y-SMILE*ss(.9, 2.7, X)
    m, hu, hl = lipcurves(X); f = ss(2.75, 1.2, X)
    if y > m: q = (y-m)/max(hu, .16); t = LIPO*.21*f*lipform(q)*ss(2.6, 1.3, q)
    else: q = (m-y)/max(hl, .18); t = LIPO*.30*f*lipform(q)*ss(2.0, 1.1, q)
    return t-.07*ss(2.85, 2.2, X)*math.exp(-((y-m)/.075)**2)
@njit
def lipmask(X, y):
    X = X/MOUW; y = y-SMILE*ss(.9, 2.7, X)
    m, hu, hl = lipcurves(X); q = (y-m)/hu if y > m else (m-y)/hl
    if STRT > 0: return ss(1.30, .60, q)*ss(2.66, 1.7, X)
    return ss(1.16, .78, q)*ss(2.62, 2.0, X)

@njit(fastmath=True)
def ear(x, y, z):
    # attach at (7.0,-1.6,-.7); lean back 12 deg, open 24 deg
    k_ = 1.06/EARS; x = (x-6.62-EARX-.55*(SKW-1)*7)*k_; y = (y+1.15)*k_; z = (z+.75)*k_
    c, s = math.cos(.20), math.sin(.20)
    y, z = y*c - z*s, z*c + y*s
    c, s = math.cos(.18+EARO), math.sin(.18+EARO)
    w = x*c + z*s
    a = (z*c - x*s)
    a = a/EARW if a < .6 else a-.6+.6/EARW
    b = y
    r2 = (a+.35)**2/1.55**2 + (b-.35)**2/2.55**2
    w0 = .30 + .13*r2 - .12*a                    # dish
    d = ell(a, b, w, -.32, .3, .0, 1.55, 2.6, 9.0)
    d = smax(d, abs(w-w0)-.13, .15)
    d = smin(d, tube(a, b, w, HELIX), .14)
    d = smin(d, tube(a, b, w, ANTI), .22)
    d = smin(d, tube(a, b, w, ANTI2), .18)
    d = smax(d, -tube(a, b, w, SCAPHA), .12)
    d = smax(d, -ell(a, b, w, -.05, 1.95, .80, .42, .28, .2), .15)      # hollow between the two arms
    d = smin(d, ell(a, b, w, -.12, -2.1, .42, .50, .58, .26), .35)     # lobe
    d = smax(d, -ell(a, b, w, -.05, -.25, .66, .78, 1.05, .44), .22)    # concha bowl
    d = smin(d, ell(a, b, w, .62, -.55, .42, .34, .52, .28), .22)       # tragus
    d = smin(d, ell(a, b, w, -.1, -.2, -.62, 1.2, 1.7, .86), .4)        # root
    d = smax(d, -ell(a, b, w, .22, -.55, .26, .20, .28, .16), .10)        # canal
    return d/k_

@J
def setback(y):
    return SETB*ss(-3.1, -7.2, y)-.24*ss(-7.0, -10.2, y)
@njit(fastmath=True)
def warp(x, y, z):
    """place on this face -> same place on the basic face (length of the lower face, width of cheeks and jaw, height of the skull); eyes stay put"""
    yc = y+FLEN*ss(-1.6, -9.0, y)*ss(-21., -12.5, y)-FTOP*ss(3., 11., y)
    k = 1+FWID*math.exp(-((y+7.0)/4.2)**2)*ss(-3., 3., z)
    return x/k, yc, z
@njit(fastmath=True)
def head_sdf(x, y, z):
    x, y, z = warp(x, y, z)
    s = 1.0 if x > 0 else -1.0
    # a little asymmetry: nose leans, jaw a touch heavier one side
    x = x + .10*math.exp(-((y+3)/3.5)**2)*ss(6, 11, z) - .06*math.exp(-((y+9)/3)**2)
    X = abs(x); z0 = z
    # lower face set back under the brow, fading out towards the jaw corner
    z = z+setback(y)*ss(1.0, 8.0, z)
    # --- skull
    d = ell(X, y, z, 0, 3.75, 1.7, 6.95*SKW, 7.55, 7.45)
    d = smin(d, ell(X, y, z, 0, 3.1, -2.8, 7.55*SKW, 7.7, 7.0), 3.0)
    if BACK > 0: d = smin(d, ell(X, y, z, 0, 4.0, -2.8-BACK*.75, 7.1*SKW, 7.85, 7.0+BACK*.25), 2.4)      # longer back of the head
    d += SLOPE*ss(2.6, 8.5, y)*ss(2.5, 8., z)      # forehead leans back
    d = smin(d, ell(X, y, z, 0, -3.4, 3.9, 5.7, 6.4, 5.0), 2.0)
    # --- jaw
    d = smin(d, cap(X, y, z, JAWX-1.45, -6.7, 1.7, 0.85, -10.05, 7.6, 1.3, 1.25), 1.6)
    d = smin(d, cap(X, y, z, JAWX-1.3, -6.7, 1.7, JAWX, -2.0, 1.2, JAWR, JAWR-.15), 1.6)
    d = smin(d, ell(X, y, z, 0, -7.4, 4.2, 4.1, 3.3, 4.4), 1.5)
    d = smin(d, ell(X, y, z, 0, CHY, CHZ, CHA, CHB, CHC), 2.1)
    # --- cheek bones, cheeks
    w = SOFT
    d = smin(d, ell(X, y, z, 3.65-.40*w, -3.3-.7*w, 5.5-.40*w, 1.45+BONE-.15*w, 1.6+BONE*.5+.40*w, 2.1+BONE-.25*w), 2.4)
    d = smin(d, cap(X, y, z, 4.35-.35*w, -3.2-.8*w, 5.0-.6*w, 5.7-.35*w, -2.3-.5*w, 1.5, .95-.20*w, .85-.10*w), 2.4)
    d = smin(d, ell(X, y, z, 3.7, -5.2, 2.6, 1.5+CHEEK*1.6, 3.0+CHEEK*.6, 2.4+CHEEK), 1.6)
    d = smin(d, ell(X, y, z, 2.8, -5.4, 5.35, 1.95+CHEEK, 2.9+CHEEK*.5, 2.6+CHEEK*.8), 1.8)
    d += .05*(1-w)*gau(X, y, z, 4.5, -5.2, 5.8, 1.3, 1.1, 2.4)
    if w > 0:
        d = smin(d, ell(X, y, z, 2.75, -5.8, 4.9, 1.8*w, 2.8*w, 2.45*w), 2.2)         # soft cheek between cheekbone and jaw
        d = smin(d, ell(X, y, z, 3.8, -4.6, 2.2, 1.45*w, 2.8*w, 2.8*w), 2.2)          # side of the face in front of the ear
        d = smin(d, ell(X, y, z, 4.25, -1.0, 2.5, 1.75*w, 2.6*w, 2.8*w), 2.0)            # no dent between eye and ear
        d = smin(d, ell(X, y, z, 2.2, -9.0, 5.3, 1.5*w, 1.35*w, 2.3*w), 2.6)           # beside the chin
    d = smin(d, ell(X, y, z, 4.55, .1, 4.3, 1.55, 2.2, 2.4), 1.6)      # outer rim of the eye socket
    if JOWL > 0:
        d = smin(d, ell(X, y, z, 3.7, -8.6, 4.6, 1.5+JOWL, 1.7+JOWL, 2.6), 1.8)
        d = smin(d, ell(X, y, z, 4.2, -7.6, 1.6, 1.6+JOWL, 2.6+JOWL, 3.6), 2.6)
        d = smin(d, ell(X, y, z, 0, -11.6, 4.2, 3.6+JOWL, 1.6+JOWL*1.5, 3.0), 2.2)
    # --- muzzle
    d = smin(d, ell(X, y, z, 0, -6.4, 7.45, 3.3+MUZ, 3.0, 2.8+MUZ), 1.7)
    # --- brow
    d = smin(d, cap(X, y, z, 1.4, 1.95, 8.05, 4.5, 2.05, 6.55, .95+BROW, .85+BROW*.6), 1.3)
    d = smin(d, ell(X, y, z, 0, 1.75, 8.35, 1.7, 1.15, 1.08+BROW), 1.1)
    if RIDGE > 0: d -= RIDGE*(gau(X, y, z, 2.6, 1.9, 8.6, 2.3, .85, 2.)+.5*gau(X, y, z, 0, 1.9, 9.2, 1.3, .9, 1.5))      # brow ridge
    if CHW > 0: d = smin(d, ell(X, y, z, 1.7+CHW, -9.45, 7.3, 1.3+CHW*.5, 1.35, 1.7), 1.6)      # broad chin
    # temples slightly hollow
    d += .16*gau(X, y, z, 6.9, 2.2, 4.6, 1.6, 2.6, 2.2)
    # --- sockets
    d = smax(d, -ell(X, y, z, 3.25, -.05, 9.35, 2.05, 1.30, 1.75), 1.3)
    d = smax(d, -ell(X, y, z, 1.75, .2, 9.4, .75, 1.0, 1.35), .9)
    # --- nose
    Xn = X/(1+(NOSW-1)*ss(0., -3., y)); zn = z-NOSZ*ss(0., -2.5, y)-BRI*math.exp(-((y+.6)/1.7)**2)
    if STRT > 0:
        n = cap(X, y, z, 0, .7, 8.80, 0, -2.75, 10.72, .48, .82)                          # narrow round bridge
        n = smin(n, cap(X, y, z, .42, .1, 7.95, .85, -2.7, 9.05, .55, .80), 1.6)            # its sides
        n = smin(n, ell(X, y, z, .24, -3.50, 11.0, 1.0, .98, 1.02), 1.0)                   # round tip
        w = ell(X, y, z, 1.34, -3.64, 9.72, .74, .70, 1.15)                                # wing
        n = smin(n, w, .46)
        n = smin(n, cap(X, y, z, 0, -4.32, 11.1, 0, -4.52, 9.9, .36, .42), .4)             # between the nostrils
        d = smin(d, n, .65)
        q = tube(X, y, z, WCREASE); d += .12*ss(10.95, 10.1, z)*math.exp(-(max(q, 0.)/.22)**2)
        d = smax(d, -tube(X, y, z, NOSTRIL), .12)
    else:
        n = tube(Xn, y, zn, BRIDGE)
        n = smin(n, ell(Xn, y, zn, 0, -1.15, 9.45, .62, .75, .62), .7)                    # where bone meets cartilage
        n = smin(n, cap(Xn, y, zn, .45, .1, 7.75, 1.0, -3.0, 8.8, .62, .85), 1.3)
        n = smin(n, ell(Xn, y, zn, .16, -3.38, 10.38, .80+TIPR, .76+TIPR*.8, .82+TIPR), .9)
        n = smin(n, tube(Xn, y, zn, WING), .75)
        n = smin(n, cap(Xn, y, zn, 0, -4.30, 10.45, 0, -4.22, 9.3, .25, .30), .35)
        d = smin(d, n, .8)
        q = tube(Xn, y, zn, WCREASE); d += .10*math.exp(-(max(q, 0.)/.20)**2)
        d = smax(d, -tube(Xn, y, zn, NOSTRIL), .16)
    # --- lips
    if z > 6. and abs(y+7) < 3 and X < 4.2: d -= lips(X, y-.28)*ss(6.5, 7.6, z)
    d += .10*math.exp(-(((X)/.34)**2+((y+5.15)/.75)**2))*ss(9, 10, z)               # philtrum
    d -= .035*math.exp(-(((X-.58)/.24)**2+((y+5.15)/.65)**2))*ss(9, 10, z)
    d += (.13+MLF)*gau(X, y, z, 0, -8.4, 9.7, 1.7, .50, 1.6)                             # under the lip
    d += (.15*gau(X, y, z, 2.78*MOUW, -6.72+SMILE, 8.8, .36, .45, 1.6) if STRT == 0 else .10*gau(X, y, z, 3.22, -6.45, 8.4, .50, .55, 1.6));                            # corner dimple
    # --- fold beside the nose and mouth
    q = tube(X, y, z, FOLD)
    d += FOLDD*math.exp(-(max(q, 0.)/.40)**2)
    if STRT > 0:
        d -= .07*gau(X, y, z, 3.9, -4.9, 7.6, .7, 1.3, 1.6)                                # cheek just outside the fold
        d += .06*math.exp(-(max(tube(X, y, z, CORNER), 0.)/.26)**2)
    # --- lids
    ex = X-EX; ey = y-EY; ez = z-EZ
    re = math.sqrt(ex*ex+ey*ey+ez*ez)
    lid = re-(ER+.22)
    fo = 1. if STRT > 0 else 0.
    d = smin(d, lid+.30*max(0., .5-ez)**2, .55)
    t = (ex+1.62)/(3.14)
    uu = lid_u(t, s); ll = lid_l(t, s)
    if ez > 0:
        # crease above the lid and soft bag below
        cr = ey-(uu*.75+.50-.18*fo)
        w = math.exp(-((t-.52)/.42)**4)
        d += .115*w*math.exp(-(cr/.12)**2)*ss(.2, .8, ez)
        d -= (.15+.05*fo)*w*math.exp(-((cr-.36+.04*fo)/(.26+.04*fo))**2)*ss(.2, .8, ez)
        c2 = ey-(ll*.8-.62)
        d += (.055+.5*BAG)*w*math.exp(-(c2/.16)**2)*ss(.1, .7, ez)-BAG*w*math.exp(-((ey-(ll*.8-.30))/.28)**2)*ss(.1, .7, ez)+BAG*.9*w*math.exp(-((ey-(ll*.8-1.0))/.22)**2)*ss(0., .5, ez)
        d += .10*math.exp(-(((ex+.9)*.75+(ey+1.25)*.9)/.22)**2-(((ex+.9)*.9-(ey+1.25)*.75)/.9)**2)   # tear trough
    # opening
    op = max(max(ey-uu, ll-ey), max(-ex-1.62, ex-1.52))
    if ez > 0:
        cut = max(op, .25-ez) if ex > -1.05 else max(op, .98+.25*(ex+1.05)-ez)
        cut = max(cut, -(re-ER))
        d = smax(d, -cut, .10)
    d = max(d, -(re-ER+.0))
    # --- ears
    if X > 5.0 and z < 3.2:
        d = smin(d, ear(X, y, z), .45)
    # --- neck
    z = z0
    nk = cap(X, y, z, 0, -6.5, -1.6, 0, -19.5, -3.2, NK0, NK1)
    nk = smin(nk, cap(X, y, z, 5.1+(NK0-4.7)*.7, -3.9, -1.8, 1.6, -19.2, 1.9-3.2*max(0., NK0-4.7), .9, .95), 1.5)     # sternomastoid
    nk = smin(nk, ell(X, y, z, 0, -13.8, 2.15+(NK0-4.7)*.5, ADAM, 1.4, 1.0), 1.8)                  # voice box
    nk = smin(nk, cap(X, y, z, 2.4, -3.0, -5.3, 4.2, -19.0, -6.0, 1.9+(NK0-4.7)*.8, 2.4+(NK0-4.7)*.8), 2.5)    # back of the neck
    nk = smin(nk, cap(X, y, z, 4.4, -15.6, -5.6, 15.5, -20.6, -5.0, 2.2, 3.2), 3.0)  # trapezius
    if NK0 > 5.3: nk = smin(nk, cap(X, y, z, 0, -9.5, 1.6, 0, -20.0, 1.2, 3.0, 3.6), 2.5)      # soft front of a heavy neck
    d = smin(d, nk, 1.5)
    d = smin(d, ell(X, y, z, 0, -27, -3.2, 18.0, 8.5, 10.0), 3.0)
    return d

G, Pf = make_eval(head_sdf)
