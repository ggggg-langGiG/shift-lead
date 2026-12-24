"""Skeleton, skin weights and hand-written clips for the plant people. cm, y up, facing +z, rest = 35 degree A-pose.
A pose is a dict bone -> 3x3 turn in body axes (relative to the parent), plus the hip offset."""
from body import *
from head import lid_u, lid_l, EX, EY, EZ, ER
from scipy.interpolate import CubicSpline, PchipInterpolator
M_ = np.diag([-1., 1, 1])
def build():
    J = {'Hips': (None, (0,97,-.5)), 'Spine': ('Hips', (0,104,-.2)), 'Spine1': ('Spine', (0,115,-.3)), 'Spine2': ('Spine1', (0,127,-1.2)), 'Neck': ('Spine2', (0,148.5,-3.4)), 'Head': ('Neck', (0,HO[1]-9.5,HO[2]-3.0))}
    T = {'Head': (0, HO[1]+11, HO[2]-3.0)}
    for s, S_ in ((1,'Left'),(-1,'Right')):
        m = np.array([s,1,1]); H = lambda q: tuple((WR+HM.T@np.array(q, float))*m)
        J[S_+'Shoulder'] = ('Spine2', (3.2*s,143.5,-1.8)); J[S_+'Arm'] = (S_+'Shoulder', tuple(SH*m)); J[S_+'ForeArm'] = (S_+'Arm', tuple(EL*m)); J[S_+'Hand'] = (S_+'ForeArm', tuple(WR*m))
        T[S_+'Hand'] = H((8.5,0,0))
        for i, n in enumerate(('Index','Middle','Ring','Pinky','Thumb')):
            p = S_+'Hand'
            for j in range(3): b = f'{S_}Hand{n}{j+1}'; J[b] = (p, H(FG[i,j,:3])); p = b
            T[p] = H(FG[i,3,:3])
        J[S_+'UpLeg'] = ('Hips', tuple(HIP*m)); J[S_+'Leg'] = (S_+'UpLeg', tuple(KN*m)); J[S_+'Foot'] = (S_+'Leg', tuple(AN*m))
        a = .10*s; tz = 11.8; J[S_+'ToeBase'] = (S_+'Foot', ((AN[0]+tz*math.sin(.10))*s, 3.2, AN[2]+tz*math.cos(.10))); T[S_+'ToeBase'] = ((AN[0]+21*math.sin(.10))*s, 2.6, AN[2]+21*math.cos(.10))
    for s, S_ in ((1,'Left'),(-1,'Right')): J[S_+'Vest'] = (S_+'UpLeg', (9.4*s, 98., 9.)); T[S_+'Vest'] = (9.4*s, 92., 13.)      # hem of the vest: rides with the thigh, lifted onto the lap when seated
    for s, S_ in ((1,'Left'),(-1,'Right')): J[S_+'VestSide'] = (S_+'UpLeg', (17.*s, 99., -.5)); T[S_+'VestSide'] = (17.5*s, 92., -.5)      # hem at the hip: slides up when the thigh lifts
    J['VestWaist'] = ('Hips', (0, 107., 10.)); T['VestWaist'] = (0, 101., 13.)
    N = list(J); return N, {n: J[n][0] for n in N}, {n: np.array(J[n][1], float) for n in N}, {k: np.array(v, float) for k, v in T.items()}
BN, PAR, POS, TIP = build(); IX = {n: i for i, n in enumerate(BN)}
def tail(n):
    if n in TIP: return TIP[n]
    c = {'Hips':'Spine','Spine2':'Neck'}.get(n) or next(k for k in BN if PAR[k] == n); return POS[c]

# ------------------------------------------------------------------ weights, by place on the resting body: every layer of
# clothing at one place gets the same weights, so layers move together
WIDE = max(0., PP['torso'][5][1]-15.4)               # broad trunk: the arm takes hold further out
def segd(p, a, b):
    u = b-a; t = np.clip(((p-a)@u)/(u@u), 0, 1); return np.linalg.norm(p-a-t[:,None]*u, axis=1)
def weights(P, part=''):
    W = np.zeros((len(P), len(BN))); x, y, z = P.T; X = np.abs(x); q = np.c_[X, y, z]; L_ = x >= 0
    c = [ss_np(97,110,y), ss_np(108.5,121,y), ss_np(119,133,y), ss_np(146.5,153,y+.25*np.maximum(-z-4,0)), ss_np(HO[1]-13.5, HO[1]-5.5, y+.7*np.maximum(z-.5,0))]
    if part in ('head','eye','hair'): c = [np.ones(len(P))]*3+c[3:]; c[3] = np.maximum(c[3], c[4])
    if part in ('eye','hair'): c = [np.ones(len(P))]*5
    r = np.ones(len(P))
    for n, k in zip(('Hips','Spine','Spine1','Spine2','Neck'), c): W[:,IX[n]] = r*(1-k); r = r*k
    W[:,IX['Head']] = r
    # collar bones
    if part not in ('head','eye','hair'):
        wS = .65*ss_np(4,14,X)*ss_np(126,142,y)
        for S_, m in (('Left',L_),('Right',~L_)): W[m,IX[S_+'Shoulder']] = wS[m]
        W[:,:6] *= (1-wS)[:,None]
    if part != 'boot' and part not in ('head','eye','hair'):
        dA = np.maximum(np.minimum(np.minimum(segd(q,SH,EL), segd(q,EL,WR)), segd(q,WR,WR+HD*12))-4.5, 0)+.05; dT = np.maximum(X-12.5-WIDE-(5.5*ss_np(127.5, 121.5, y) if WIDE >= 1 else 0), 0)
        wA = ss_np(.18, .82, dT/(dT+dA))*(y > 60)
        if WIDE >= 1 and part == 'tee':         # wide sleeve close to a wide trunk: what lies on the ribs stays with them, what lies on the arm goes with it
            hw = np.interp(y, [r_[0] for r_ in PP['torso']], [r_[1] for r_ in PP['torso']])*np.sqrt(np.clip(1-(z/17)**2, .3, 1))+.4+1.8*ss_np(112, 122, y); tT = np.maximum(X-hw, 0); tA = np.maximum(np.minimum(segd(q,SH,EL), segd(q,EL,WR))-6.6, 0); k_ = ss_np(141, 133, y)
            wA = wA*(1-k_)+k_*ss_np(.2, .8, (tT+.3)/(tT+tA+.6))*(y > 60)
        if part in ('arm','watch'): wA[:] = 1
        if part == 'radio': wA[:] = 0
        if part == 'vest': wA *= .25*ss_np(122, 134, y) if WIDE < 1 else .40*ss_np(118, 131, y)
        W *= (1-wA)[:,None]
        d2 = nrm(nrm(EL-SH)+nrm(WR-EL)); fr_ = (q-EL)@nrm(HL-d2*(HL@d2)); hw_ = 5-2.3*ss_np(-1, 3.5, fr_); e = ss_np(-1, 1, (q-EL)@d2/hw_); loc = (q-WR)@HM.T; h = ss_np(-3.0, 2.0, loc[:,0])
        if part == 'watch': h[:] = 0; e[:] = 1
        for S_, m in (('Left',L_),('Right',~L_)):
            W[m,IX[S_+'Arm']] += (wA*(1-e))[m]; W[m,IX[S_+'ForeArm']] += (wA*e*(1-h))[m]; W[m,IX[S_+'Hand']] += (wA*e*h)[m]
        if part == 'arm':
            D = np.stack([np.min([segd(loc, FG[i,j,:3], FG[i,j+1,:3])-(FG[i,j,3]+FG[i,j+1,3])/2 for j in (range(3) if i < 4 else (0,1,2))], axis=0) for i in range(5)], 1); near = D.argmin(1)
            sf = .03+.40*ss_np(3.2, .8, loc[:,0]-FG[1,0,0]); sh_ = np.exp(-(D-D.min(1, keepdims=True))/sf[:,None]); sh_ /= sh_.sum(1, keepdims=True); hb_ = {S_: W[:,IX[S_+'Hand']].copy() for S_ in ('Left','Right')}      # skin between two fingers goes with both
            for S_, m in (('Left',L_),('Right',~L_)): W[m,IX[S_+'Hand']] = 0
            for i, n in enumerate(('Index','Middle','Ring','Pinky','Thumb')):
                m = sh_[:,i] > .02; F = FG[i,:,:3]; dr = [nrm(F[j+1]-F[j]) for j in range(3)]
                b = [nrm(HD*0+np.array([1.,0,0])+dr[0]) if i < 4 else dr[0], nrm(dr[0]+dr[1]), nrm(dr[1]+dr[2])]
                w0 = [(1.1,1.3),(.75,.75),(.6,.6)] if i < 4 else [(.3,3.4),(1.0,1.0),(.8,.8)]
                t = [ss_np(-w0[j][0], w0[j][1], (loc-F[j])@b[j]) for j in range(3)]
                if i == 4: t[0] = t[0]*ss_np(1.3, .1, D[:,4])
                t[1] = np.minimum(t[1], t[0]); t[2] = np.minimum(t[2], t[1])
                for S_, k in (('Left',L_&m),('Right',(~L_)&m)):
                    hb = hb_[S_][k]*sh_[k,i]; W[k,IX[S_+'Hand']] += hb*(1-t[0][k])
                    for j in range(3): W[k,IX[f'{S_}Hand{n}{j+1}']] = hb*(t[j][k]-(t[j+1][k] if j < 2 else 0))
    # legs
    if part in ('jeans','vest','tee','boot','trunk',''):
        y0 = 88.5+.38*np.clip(z, -13, 11)+(4.5 if part == 'vest' else 0); wL = ss_np(y0+8.5, y0-8.5, y)*(X < 26)
        if part == 'boot': wL[:] = 1
        if part == 'vest': wL *= ss_np(-13, 1, z)
        
        lr = ss_np(*((-5, 5) if part == 'vest' else (-2.2, 2.2)), x) if part != 'boot' else L_*1.; kn = ss_np(57.5, 43.5, y+.25*z); ft = .30*ss_np(15, 4, y) if part != 'boot' else np.ones(len(P))
        W *= (1-wL)[:,None]
        for S_, s in (('Left',lr),('Right',1-lr)):
            u = wL*s; W[:,IX[S_+'UpLeg']] += u*(1-kn); W[:,IX[S_+'Leg']] += u*kn*(1-ft); a = u*kn*ft
            if part == 'boot':
                t = ss_np(-2.2, 2.6, (q-POS['LeftToeBase'])@nrm(np.array([math.sin(.1),0,math.cos(.1)])))*ss_np(9, 6.5, y); W[:,IX[S_+'ToeBase']] += a*t; a = a*(1-t)
            W[:,IX[S_+'Foot']] += a
        if part == 'vest':
            sd = ss_np(9.5, 17, X)*ss_np(11, 5, z)
            for S_ in ('Left','Right'): m = W[:,IX[S_+'UpLeg']].copy(); W[:,IX[S_+'UpLeg']] = 0; W[:,IX[S_+'Vest']] += m*(1-sd); W[:,IX[S_+'VestSide']] += m*sd
            m = W[:,:6].sum(1)*ss_np(114.5, 105, y)*ss_np(-3, 4, z); t_ = W[:,:6].sum(1)+1e-9; W[:,:6] *= (1-m/t_)[:,None]; W[:,IX['VestWaist']] += m
    k = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, k, 0, 1); W[W < (.002 if part == 'arm' else .012)] = 0
    return W/W.sum(1, keepdims=True)

def evened(v, f, W, reach=2.6):
    """wide sleeves only: evens the weights out along the cloth (not through the air), so the fold in the armpit stretches instead of tearing"""
    if WIDE < 1: return W
    import scipy.sparse as sp
    e = np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); l = np.median(np.linalg.norm(v[e[:,0]]-v[e[:,1]], axis=1)); n = int(np.clip((reach/l)**2*2, 2, 80)); N = len(v)
    A = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]])), (N, N)).tocsr(); A.data[:] = 1; A = sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
    y = v[:,1]; b = (ss_np(100, 106, y)*ss_np(141, 134, y)*ss_np(31, 28, np.abs(v[:,0])))[:,None]; o = W.copy()
    for _ in range(n): o = o*(1-.6*b)+.6*b*(A@o)
    k = np.argsort(-o, 1)[:, 4:]; np.put_along_axis(o, k, 0, 1); return o/o.sum(1, keepdims=True)
def armpit(v, f, W):
    """wide sleeves, game mesh only: the cloth under the arm is laid smoother and shares the turn of the arm over a wider strip, so it bends instead of folding into itself"""
    if WIDE < 1: return v, evened(v, f, W)
    import scipy.sparse as sp
    e = np.vstack([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); l = np.median(np.linalg.norm(v[e[:,0]]-v[e[:,1]], axis=1)); N = len(v); A = sp.coo_matrix((np.ones(2*len(e)), (np.r_[e[:,0],e[:,1]], np.r_[e[:,1],e[:,0]])), (N, N)).tocsr(); A.data[:] = 1; A = sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
    X, y = np.abs(v[:,0]), v[:,1]; b = (ss_np(113, 119, y)*ss_np(140, 130, y)*ss_np(15, 18, X)*ss_np(33, 28, X))[:,None]; W2, W5 = evened(v, f, W), evened(v, f, W, 5.); g = ss_np(112, 119, y)[:,None]; o = W2*(1-g)+W5*g; p = v.copy()
    for _ in range(int(round(8*min(1.5, (2.2/l)**2)))): p = p+.5*b*(A@p-p)
    k = np.argsort(-o, 1)[:, 4:]; np.put_along_axis(o, k, 0, 1); return p, o/o.sum(1, keepdims=True)
def follow(P, W, VP, VW, edge, deep=(.3, 2.8)):
    """points that lie under the vest take the weights of the vest above them; edge = distance of every vest point to its rim"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(VP).query(P, k=4); w = 1/(d+.05); w /= w.sum(1, keepdims=True); near = ss_np(4.5, 2.5, d[:,0]); t = near*ss_np(deep[0], deep[1], (edge[i]*w).sum(1))*(1-ss_np(.35, .8, W[:,[IX[a+b] for a in ('Left','Right') for b in ('Arm','ForeArm','Hand')]].sum(1)))
    VW = VW.copy()
    for S_ in ('Left','Right'): VW[:,IX[S_+'UpLeg']] += VW[:,IX[S_+'Vest']]+VW[:,IX[S_+'VestSide']]; VW[:,IX[S_+'Vest']] = VW[:,IX[S_+'VestSide']] = 0
    VW[:,IX['Hips']] += VW[:,IX['VestWaist']]; VW[:,IX['VestWaist']] = 0
    N = (VW[i]*w[:,:,None]).sum(1); o = W*(1-t)[:,None]+N*t[:,None]; k = np.argsort(-o, 1)[:, 4:]; np.put_along_axis(o, k, 0, 1); return o/o.sum(1, keepdims=True), t
def covered(c, part, VP, edge):
    """what the game mesh leaves out because the vest always hides it (c = resting points)"""
    from scipy.spatial import cKDTree
    d, i = cKDTree(VP).query(c); h = lambda deep: (d < np.where(np.abs(c[:,0]) < 15, 7, 4 if WIDE < 1 else 3.))&(edge[i] > deep)
    if part == 'tee': w = weights(c, 'tee'); return (w[:,[IX[a+b] for a in ('Left','Right') for b in ('Arm','ForeArm','Hand')]].sum(1) < (.3 if WIDE < 1 else .2))&(h(5.5 if PP['vestx'] < 22 else np.where(c[:,1] > 130, 5.5, 2.4))|((c[:,1] <= 101.5)&(np.abs(c[:,0]) <= 30)))
    return h(3.)&(c[:,1] > 97) if part == 'jeans' else np.zeros(len(c), bool)
# ------------------------------------------------------------------ moving
def rx(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[1,0,0],[0,c,-s],[0,s,c]])      # + tips forward (up -> forward)
def ry(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c,0,s],[0,1,0],[-s,0,c]])      # + turns to the person's left
def rz(d): c, s = math.cos(math.radians(d)), math.sin(math.radians(d)); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def frame(a, p):
    a = nrm(a); p = nrm(p-a*(p@a)); return np.stack([a, p, np.cross(a, p)], 1)
class Pose:
    def __init__(s, hip=(0,0,0)): s.R = {}; s.loc = {}; s.hip = np.array(hip, float)
    def fk(s):
        G, T = {}, {}
        for n in BN:
            p = PAR[n]; r = s.R.get(n, np.eye(3))
            if p is None: G[n] = r; T[n] = POS[n]+s.hip
            else: G[n] = G[p]@r; T[n] = T[p]+G[p]@(POS[n]-POS[p]+s.loc.get(n, 0))
        return G, T
    def set(s, n, R): s.R[n] = R
    def two(s, a, b, tgt, pole, end=None, endG=None, soft=.9988):
        """two-bone reach: a -> b -> end at tgt, middle joint towards pole"""
        G, T = s.fk(); p = PAR[a]; S_ = T[a]; l1 = np.linalg.norm(POS[b]-POS[a]); l2 = np.linalg.norm(POS[end]-POS[b]); d = tgt-S_; D = np.linalg.norm(d); L = (l1+l2)
        k = D/L
        k0 = .982
        if k > k0: D = L*(k0+(soft-k0)*(1-math.exp(-(k-k0)/(soft-k0))))
        d = nrm(d); ca = (l1*l1+D*D-l2*l2)/(2*l1*D); ca = max(-1, min(1, ca)); pl = nrm(pole-d*(pole@d)); u = d*ca+pl*math.sqrt(1-ca*ca); lo = nrm(S_+d*D-(S_+u*l1))
        ur, lr = POS[b]-POS[a], POS[end]-POS[b]; pr = np.array([0,0,1.]) if 'Leg' in a else np.array([0,0,-1.])
        Gu = frame(u, pl)@frame(ur, pr).T; Gl = frame(lo, pl)@frame(lr, pr).T
        s.R[a] = G[p].T@Gu; s.R[b] = Gu.T@Gl
        if endG is not None: s.R[end] = Gl.T@endG
    def leg(s, S_, ankle, footG, out=.12):
        sg = 1 if S_ == 'Left' else -1; s.two(S_+'UpLeg', S_+'Leg', np.array(ankle, float), np.array([out*sg,0,1.]), S_+'Foot', footG)
    def fingers(s, S_, curl, spread=0, thumb=None, close=0):
        """curl in degrees for the three joints (list) added to the resting curl"""
        ax = HM.T@np.cross([1.,0,0],[0,0,1.]); cu = curl if hasattr(curl, '__len__') else (curl, curl*1.15, curl*.7)
        def turn(a, d): a = nrm(a); K = np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); t = math.radians(d); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
        for i, n in enumerate(('Index','Middle','Ring','Pinky')):
            for j in range(3):
                R = turn(ax, (cu[i][j] if hasattr(cu[0], '__len__') else cu[j]*(1+.08*i)))
                if j == 0 and spread: R = turn(HM.T@np.array([0,0,1.]), spread*(1.2-i*.8))@R
                s.R[f'{S_}Hand{n}{j+1}'] = R if S_ == 'Left' else M_@R@M_
        if thumb is not None and hasattr(thumb[0], '__len__'):       # ball of the thumb: any turn (hand axes); the two joints bend towards the pulp
            ax2 = -HM.T@NF[4,9:12]; v = np.array(thumb[0], float); a = float(np.linalg.norm(v)); Q = [turn(HM.T@v, a) if a > 1e-6 else np.eye(3), turn(ax2, thumb[1]), turn(ax2, thumb[2])]
            for j, R in enumerate(Q): s.R[f'{S_}HandThumb{j+1}'] = R if S_ == 'Left' else M_@R@M_
            return
        for j, d in enumerate(thumb or (0,0,0)):
            R = turn(HM.T@nrm(np.array([.2,-.45,.9])) if j else HM.T@nrm(np.array([.9,.1,.35])), d)
            if j == 0 and close: R = turn(np.cross(HM.T@np.array([0,1.,0]), HM.T@np.array([1.,0,0])), close)@R
            s.R[f'{S_}HandThumb{j+1}'] = R if S_ == 'Left' else M_@R@M_
    def arm(s, S_, flex, abd, elbow, twist=0, hand=np.eye(3), sh=0):
        """hanging arm: flex = swing forward, abd = away from the body, elbow bend, all degrees"""
        R = rx(-flex)@rz(-(35-abd))@np.eye(3); fa = nrm(EL-SH); up = R@fa
        # turn about the upper arm so the elbow points back, thumb forward
        R = turn_about(up, twist)@R; ea = nrm(np.cross(fa, nrm(WR-EL))); base = math.degrees(math.acos(nrm(WR-EL)@fa))
        E = turn_about(nrm(np.array([-1.,-.12,.05])), elbow-base*.6); sg = S_ == 'Left'; m = (lambda q: q) if sg else (lambda q: M_@q@M_)
        s.R[S_+'Shoulder'] = m(rz(sh)); s.R[S_+'Arm'] = m(R); s.R[S_+'ForeArm'] = m(E); s.R[S_+'Hand'] = m(hand)
def turn_about(a, d):
    a = nrm(np.asarray(a, float)); K = np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); t = math.radians(d); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def skin(P, W, pose):
    G, T = pose.fk(); o = np.zeros_like(P)
    for i, n in enumerate(BN):
        w = W[:, i]
        if w.any(): o += w[:, None]*((P-POS[n])@G[n].T+T[n])
    return o
RELAX = rx(0)
OPEN = PP['armout'] < 3
def hang(p, S_, flex=-3, abd=11, elbow=7, curl=12, twist=0, add=5, back=7, down=3.5, wrist=(1,2)):
    """a loose arm from an open chest: collar bone back and down, upper arm a little off the ribs, forearm plumb below the elbow, palm to the thigh.
    flex and abd are the same angles as in arm(); add brings the forearm back to the plumb line, wrist = (inward, straightening)"""
    p.arm(S_, flex, abd+PP['armout']*.4, elbow, twist=twist, hand=rz(wrist[0])@rx(wrist[1])); m = (lambda q: q) if S_ == 'Left' else (lambda q: M_@q@M_)
    p.R[S_+'Shoulder'] = m(ry(back)@rz(-down)); p.R[S_+'Arm'] = m(ry(-back)@rz(down))@p.R[S_+'Arm']; p.R[S_+'ForeArm'] = m(rz(-add))@p.R[S_+'ForeArm']; p.fingers(S_, (curl, curl*1.3, curl*.8), thumb=(0,6,8))
def relaxed(p, S_, flex=2, abd=5, elbow=14, curl=4):
    if OPEN: return hang(p, S_, flex-4, abd+7, elbow-7, curl)
    p.arm(S_, flex, abd+PP['armout'], elbow+PP['armout'], twist=6, hand=turn_about([1,0,0], 0)@rz(5)); p.fingers(S_, (curl, curl*1.3, curl*.8), thumb=(0,6,8))
def foot(sg, pitch=0, yaw=0): return ry(yaw*sg)@rx(pitch)
def plant(p, dx=0, z=(0,0), yaw=(2,4), knee=.14):
    for S_, sg, k in (('Left',1,0),('Right',-1,1)): p.leg(S_, POS[S_+'Foot']+np.array([dx*sg,0,z[k]]), foot(sg, 0, yaw[k]), knee)

def idle(t):                       # 6 s, weight on the right leg, slow breath (two in a loop) and a look round
    a = 2*math.pi*t; p = Pose((-3.6-.6*math.sin(a), -.45-.08*math.cos(2*a), .6)); br = math.sin(2*a-.6)
    p.set('Hips', rz(-3.8-.5*math.sin(a))@ry(4)@rx(-1)); p.set('Spine', rz(2.6+.4*math.sin(a))@rx(-.5)); p.set('Spine1', rz(2.6)@rx(-1.5-.6*br)@ry(-2)); p.set('Spine2', rz(.6)@rx(-1.2-.9*br)@ry(-2.5)); p.set('Neck', rx(3.5+.7*br)@rz(-.8)); p.set('Head', rx(-.5+.6*math.sin(2*a)+.6*br)@ry(5*math.sin(a+.6)+1.5*math.sin(2*a))@rz(-1.0))
    if OPEN: hang(p, 'Left', -2+.5*br, 13+.4*br, 9, 5, twist=3, add=6, back=7-.6*br, down=3.6-1.0*br); hang(p, 'Right', -4+.5*br, 15.5+.4*br, 7, 7, twist=-2, add=6, back=8-.6*br, down=4.6-1.0*br)
    else:
        relaxed(p, 'Left', -2+.5*br, 9.4, 13); relaxed(p, 'Right', -4+.5*br, 11.2, 12, 7)
        for S_ in ('Left','Right'): p.R[S_+'Shoulder'] = p.R[S_+'Shoulder']@rz((.5*br-2.5)*(1 if S_ == 'Left' else -1))
    plant(p, .3, (5.0, -1.4), (12, 5)); return p
def gait(T, v, st, strike, off, keys, zc):
    """ankle path relative to the ground under the hips. st = share of the cycle on the ground; no sliding while down"""
    an = np.array([0, 9.0]); heel = np.array([-6.8, 0.]); ball = np.array([12.5, 0.]); ph, Z, Y, A = [], [], [], []
    for u in np.linspace(0, st, 26):
        g = v*T*(zc-u); f = u/st; a = strike*(1-ss_np(0, .20, f)) if f < .2 else off*ss_np(.55, 1.0, f)**1.15; pv = heel if a >= 0 else ball; r = math.radians(a)
        d = an-pv; c, s_ = math.cos(r), math.sin(r); q = pv+np.array([d[0]*c-d[1]*s_, d[0]*s_+d[1]*c]); ph.append(u); Z.append(g+q[0]); Y.append(q[1]); A.append(a)
    for u, z, y, a in keys: ph.append(u); Z.append(z); Y.append(y); A.append(a)
    ph.append(1.); Z.append(Z[0]); Y.append(Y[0]); A.append(A[0]); return [CubicSpline(ph, q, bc_type='periodic') for q in (Z, Y, A)]
WALK = dict(T=32/30, v=113.4); RUN = dict(T=.70, v=285.)
_w = gait(WALK['T'], WALK['v'], .61, 17, -38, [(.70,-30,21.0,-44),(.80,-1,18.0,-14),(.90,26,12.2,9)], .275)
_r = gait(RUN['T'], RUN['v'], .34, 4, -40, [(.46,-46,34,-66),(.60,-24,45,-62),(.76,24,30,-20),(.90,41,15.5,2)], .135)
def stride(p, t, c, x):
    for S_, sg, o in (('Left',1,0),('Right',-1,.5)):
        u = (t+o) % 1; z, y, a = [float(f(u)) for f in c]; p.leg(S_, (x*sg, y, z+POS['LeftFoot'][2]), foot(sg, -a, 3), .10)
        # toes stay flat on the floor while the heel is up
        p.set(S_+'ToeBase', rx(max(-34, min(0, a*.85))) if a < 0 and u < .72 else rx(-4))
def walk(t):
    a = 2*math.pi*t; p = Pose((1.9*math.sin(a-.25), -2.2-2.0*math.cos(2*(a-.17)), 0)); yw = 5*math.cos(a)
    p.set('Hips', ry(-yw)@rz(-2.2*math.sin(a-.2))@rx(2)); p.set('Spine', ry(yw*.7)@rz(1.4*math.sin(a-.2))@rx(0)); p.set('Spine1', ry(yw*.95)@rx(-.7)); p.set('Spine2', ry(yw*.95)@rz(.8*math.sin(a-.2))@rx(-.5)); p.set('Neck', ry(-yw*.9)@rx(1)); p.set('Head', ry(-yw*.7)@rx(-2.5+.7*math.cos(2*a)))
    for S_, s in (('Left',-1),('Right',1)):
        q = s*math.cos(a-.12)
        if OPEN: hang(p, S_, -1+21*q, 13-2*q, 12+13*max(q, -.5), 9, twist=2+5*max(q, 0), add=5+1*max(q, 0), back=5-6*q, down=3.5, wrist=(1,2))
        else: relaxed(p, S_, 1+19*q, 9., 20+10*max(q, -.6), 9)
    stride(p, t, _w, 9.3); return p
FIST = ([(48,62,30),(52,64,32),(54,62,32),(54,58,30)], ((-4.7, 5.6, 7.1), 11.6, 21.8))          # loose, thumb against the index finger (thumbfit.py)
def run(t):
    a = 2*math.pi*t; p = Pose((1.2*math.sin(a-.6), -6.2-3.4*math.cos(2*(a-1.06)), 0)); yw = 8*math.cos(a-.1)
    p.set('Hips', rx(7)@ry(-yw)@rz(-2.5*math.sin(a-.6))); p.set('Spine', ry(yw*.7)@rx(2)); p.set('Spine1', ry(yw*.8)@rx(1)); p.set('Spine2', ry(yw*.8)@rx(1)); p.set('Neck', ry(-yw*.7)@rx(-3)); p.set('Head', ry(-yw*.6)@rx(-6))
    for S_, s in (('Left',-1),('Right',1)):
        q = s*math.cos(a-.2); p.arm(S_, -4+33*q, 15 if OPEN else 10+PP['armout'], 80+12*q, twist=12 if OPEN else 24, hand=rz(4), sh=1); p.fingers(S_, FIST[0], spread=-4, thumb=FIST[1])
        if OPEN: m = (lambda x: x) if S_ == 'Left' else (lambda x: M_@x@M_); p.R[S_+'Shoulder'] = m(ry(5-7*q)@rz(-3)); p.R[S_+'Arm'] = m(ry(-5)@rz(3))@p.R[S_+'Arm']
    stride(p, t, _r, 7.0); return p
SEAT = [([0,103.,12.],[0,62.,14.]), ([0,87.,13.],[0,61.,27.])]          # waist and hem of the vest: place on the standing body -> place on the lap; filled in from the clothes by set_lap()
def drive(t):                      # seated, hands on a wheel tilted back, small corrections
    a = 2*math.pi*t; st = 9*math.sin(a)+4*math.sin(2*a); p = Pose((0, -44.5+.25*math.sin(4*a), -2)); p.set('Hips', rx(-9)); p.set('Spine', rx(4)); p.set('Spine1', rx(5)); p.set('Spine2', rx(4)@ry(st*.12)); p.set('Neck', rx(3)); p.set('Head', rx(-4)@ry(4*math.sin(a-.5)))
    C = np.array([0, 85., 43.]); up = nrm(np.array([0,.80,.60])); 
    for S_, sg in (('Left',1),('Right',-1)):
        g = math.radians(sg*68+st*-1.); rim = C+16.5*(np.array([math.sin(g),0,0])+up*math.cos(g)); d = nrm(np.array([-.30*sg,.42,.86])); th = nrm(np.array([-.72*sg,.62,-.2])); F = frame(d, th); r = frame(HD, HL) if sg > 0 else frame(HD*[-1,1,1], HL*[-1,1,1])
        if sg < 0: F = F@np.diag([1,1,1.])
        p.R[S_+'Shoulder'] = ry(-6*sg); p.two(S_+'Arm', S_+'ForeArm', rim-d*8.2+nrm(np.cross(up, [1,0,0]))*2.2, np.array([.85*sg,-1,-.25]), S_+'Hand', F@r.T); p.fingers(S_, (38,48,30), thumb=(8,16,18), close=14)
    for S_, sg in (('Left',1),('Right',-1)): p.leg(S_, (12.5*sg, 9.6, 41 if sg > 0 else 44), foot(sg, -6, 6), .16)
    return lapfold(p, SEAT)
def lapfold(p, SEAT, ex=None):          # ex: small extra place and turn for the two hem bones (out, up, forward, roll, yaw, tip) and the waist bone (up, forward, tip)
    G, T = p.fk()
    for n, src, dst, tip in [('VestWaist', *SEAT[0], -40)]+[(S_+'Vest', [9.*sg, *SEAT[1][0][1:]], [9.3*sg, *SEAT[1][1][1:]], -84) for S_, sg in (('Left',1),('Right',-1))]:      # the front of the vest folds out onto the lap
        a = PAR[n]; dst = np.array(dst, float); Rd = rx(tip)
        if ex is not None:
            if n == 'VestWaist': dst = dst+[0,ex[6],ex[7]]; Rd = rx(tip+ex[8])
            else: g_ = 1 if n[0] == 'L' else -1; dst = dst+[ex[0]*g_,ex[1],ex[2]]; Rd = rz(ex[3]*g_)@ry(ex[4]*g_)@rx(tip+ex[5])
        q = dst-Rd@(np.array(src)-POS[n]); p.R[n] = G[a].T@Rd; p.loc[n] = G[a].T@(q-T[a])-(POS[n]-POS[a])
    return p
# ---- the forklift: places below are its own measures turned into centimetres of this person, whose floor point stands at FL_ROOT
FL_SCALE = 1.25; FL_ROOT = np.array([0,.44,-.47]); FL_K = 100/(PP['scale']*FL_SCALE)
fl = lambda x, y, z: (np.array([x,y,z], float)-FL_ROOT)*FL_K
SEATF = [list(map(list, s)) for s in SEAT]
FL = dict(hip=(0,-21.5,.3), lean=-15., bend=(3.,4.,5.), neck=4., head=3., foot=((13.,9.0,39.,0.),(12.5,20.5,64.5,-12.)), knee=.12, belly=-4.6, lap=[0.16, 4.21, -9.28, 4.97, 0.06, 50.71, 4.4, -0.25, 11.75], hand={'wrist': [-2.464, 3.873, 4.835], 'turn': [0.771, 0.942, 0.837], 'curl': [[36.964, 44.231, 27.723], [49.579, 55.176, 32.909], [46.648, 50.871, 30.31], [47.455, 48.304, 27.86]], 'thumb': [16.046, 19.079, 7.383], 'close': -13.459, 'spread': 5.463, 'sh': [-6.0, 0.0]})
FL_RIM = dict(c=fl(0,1.61,-.131), r=.15*FL_K, up=np.array([0,-math.cos(2.18),math.sin(2.18)]), g=70.)
def hands(p, st, h=None):
    """closed hands on the rim; h: wrist place and hand turn in the rim's own frame, finger bends. Worked out for the left, mirrored for the right"""
    h = h or FL['hand']; w = FL_RIM
    for S_, sg in (('Left',1),('Right',-1)):
        m = (lambda q: q) if sg > 0 else (lambda q: M_@q@M_); g = math.radians(w['g']-st*sg); X = np.array([1.,0,0]); r = X*math.sin(g)+w['up']*math.cos(g); T_ = -X*math.cos(g)+w['up']*math.sin(g); B = np.stack([T_, r, np.cross(T_, r)], 1)
        a = np.array(h['turn'], float); E = B@turn_about(a+[0,0,1e-9], math.degrees(np.linalg.norm(a))); wr = w['c']+w['r']*r+B@np.array(h['wrist']); f = np.array([sg,1,1])
        p.R[S_+'Shoulder'] = m(ry(h['sh'][0])@rz(h['sh'][1])); p.two(S_+'Arm', S_+'ForeArm', wr*f, np.array([.85,-1,-.25])*f, S_+'Hand', m(E)); p.fingers(S_, h['curl'], thumb=h['thumb'], close=h['close'], spread=h['spread'])
def forklift(t):                   # seated high, close to a flat wheel, small corrections
    a = 2*math.pi*t; st = 3.*math.sin(a)+1.2*math.sin(2*a); q = FL; p = Pose(np.array(q['hip'])+[.25*math.sin(a), 0, 0]); b = q['bend']
    p.set('Hips', rx(q['lean'])); p.set('Spine', rx(b[0])@rz(.5*math.sin(a))); p.set('Spine1', rx(b[1]+.4*math.sin(2*a))); p.set('Spine2', rx(b[2])@ry(st*.2)); p.set('Neck', rx(q['neck'])); p.set('Head', rx(q['head']+.8*math.sin(2*a))@ry(5*math.sin(a-.5)))
    if q['hand']: hands(p, st)
    for S_, sg, f in (('Left',1,q['foot'][0]),('Right',-1,q['foot'][1])): p.leg(S_, (f[0]*sg, f[1], f[2]), foot(sg, -f[3], 5), q['knee'])
    return lapfold(p, SEATF, q.get('lap'))
def reachpose(k, tgt, press=0):
    p = Pose((0, -.4-1.0*k, 2.2*k)); p.set('Hips', ry(7*k)@rx(2*k)); p.set('Spine', rx(2.5*k)); p.set('Spine1', ry(5*k)@rx(1.5*k)); p.set('Spine2', ry(5*k)); p.set('Neck', ry(-6*k)@rx(4*k)); p.set('Head', ry(-7*k)@rx(5*k)); relaxed(p, 'Left', 2-5*k, 5.5 if OPEN else 8.5, 15); relaxed(p, 'Right', 1, 7.6 if OPEN else 8.5, 12); return p
def push(t):                       # 2 s: arm comes up, finger presses, arm goes down again
    k = float(ss_np(.05,.38,t)*ss_np(.97,.62,t)); pr = float(ss_np(.40,.47,t)*ss_np(.58,.50,t)); p = reachpose(k, None); plant(p, 0, (2.5*1, -1.), (5, 4))
    if k > 0:
        G, T = p.fk(); a = T['RightHand']; b = np.array([-15., 121., 33.+3.2*pr]); m = np.array([-24., 112., 22.]); w = a*(1-k)**2+2*m*k*(1-k)+b*k*k
        d = nrm(np.array([.10,.12,1.])); F = frame(d, np.array([.80,.55,0.])); r = frame(HD*[-1,1,1], HL*[-1,1,1]); E = F@r.T; H0 = G['RightHand']; Q = H0.T@E; an = math.acos(max(-1, min(1, (np.trace(Q)-1)/2))); ax = np.array([Q[2,1]-Q[1,2], Q[0,2]-Q[2,0], Q[1,0]-Q[0,1]])
        Hk = H0@turn_about(ax, math.degrees(an)*k); el = T['RightForeArm']; s0 = T['RightArm']; pole0 = el-(s0+a)/2; pole = nrm(pole0)*(1-k)+np.array([-.55,-1,-.35])*k
        p.two('RightArm', 'RightForeArm', w, pole, 'RightHand', Hk)
        cu = np.array([11,14.3,8.8]); p.fingers('Right', tuple(cu*(1-k)+np.array([46,58,34])*k), thumb=(6*k,6+16*k,8+14*k))
        ax_ = HM.T@np.cross([1.,0,0],[0,0,1.])
        for j, (a0, a1) in enumerate(zip(cu, (-10,-18,-10))): p.R[f'RightHandIndex{j+1}'] = M_@turn_about(ax_, a0*(1-k)+a1*k)@M_
    return p
def carry(t):                      # a box held against the front, 38 cm wide
    b = math.sin(2*math.pi*t); p = Pose((0, -.6, -.8)); p.set('Hips', rx(-2)); p.set('Spine', rx(-3)); p.set('Spine2', rx(1-.6*b)); p.set('Head', rx(5)); plant(p, .8, (2,-1), (6,6))
    for S_, sg in (('Left',1),('Right',-1)):
        d = nrm(np.array([-.10*sg,-.10,1.])); F = frame(d, np.array([-.35*sg,1.,0])); r = frame(HD, HL) if sg > 0 else frame(HD*[-1,1,1], HL*[-1,1,1]); p.two(S_+'Arm', S_+'ForeArm', np.array([21.5*sg, 108+.3*b, 27.]), np.array([.55*sg,-1,-.5]), S_+'Hand', F@r.T); p.fingers(S_, [(7,9,5),(6,10,5),(6,10,6),(5,9,6)], spread=-3, thumb=(0,4,4))
    return p
def reach(t):                      # test pose: both arms up and out
    p = Pose((0,-2,0)); p.set('Spine1', rx(-3)); p.set('Head', rx(-12)); plant(p)
    for S_, sg, y, z in (('Left',1,185,28),('Right',-1,148,52)):
        d = nrm(np.array([0,.9,.5]) if sg > 0 else np.array([0,.1,1.])); F = frame(d, np.array([-1.*sg,.2,0])); r = frame(HD, HL) if sg > 0 else frame(HD*[-1,1,1], HL*[-1,1,1]); p.R[S_+'Shoulder'] = rz(14*sg if sg > 0 else -4); p.two(S_+'Arm', S_+'ForeArm', np.array([20.*sg,y,z]), np.array([.9*sg,-.5,-.2]), S_+'Hand', F@r.T); p.fingers(S_, 2)
    return p
def set_lap(vest, nrim, jeans):
    lap_of(vest, nrim, jeans, drive, SEAT)
    if WHO == 'driver': lap_of(vest, nrim, jeans, forklift, SEATF); SEATF[0][1][2] += FL['belly']
def lap_of(vest, nrim, jeans, drive, SEAT):
    v = vest[:nrim]; w = weights(jeans, 'jeans'); q = skin(jeans, w, drive(0.)); X = np.abs(v[:,0]); fr = (v[:,2] > 4)&(np.abs(X-9) < 2.5)
    top = lambda z: float(q[(np.abs(np.abs(q[:,0])-10.) < 5.5)&(np.abs(q[:,2]-z) < 3)&(q[:,1] > 50)][:,1].max())+1.2
    y1 = float(v[fr][:,1].min()); z1 = float(v[fr&(v[:,1] < y1+2.5)][:,2].mean()); wv = weights(v, 'vest'); hz = skin(v, wv*0+np.eye(len(BN))[IX['Hips']], drive(0.)); c = (X < 9)&(v[:,2] > 4)
    k = np.argmin(np.abs(hz[c][:,1]-top(15.)-1.)); yw, zw = float(v[c][k,1]), float(v[c&(np.abs(v[:,1]-v[c][k,1]) < 2)][:,2].mean()); zl = float(hz[c&(np.abs(v[:,1]-yw) < 2)][:,2].mean())
    yk = min(yw, 103.); ln = yk-y1; SEAT[0] = ([0,yk,zw],[0,top(zl)+1.8,zl+(yw-yk)*.6]); ze = SEAT[0][1][2]+ln*.93; SEAT[1] = ([0,y1+.3,z1],[0,top(ze)+1.8,ze]); print('lap', SEAT, 'waist', yw)
HEM = ('LeftVest','RightVest','LeftVestSide','RightVestSide','VestWaist')
def expm(w): a = float(np.linalg.norm(w)); return np.eye(3) if a < 1e-9 else turn_about(w, math.degrees(a))
def hem(p, q):                     # q: 5 x 6, a small shift (cm) and turn of each hem bone on top of the clip
    for n, d in zip(HEM, q): p.loc[n] = np.asarray(p.loc.get(n, np.zeros(3)))+d[:3]; p.R[n] = p.R.get(n, np.eye(3))@expm(d[3:])
    return p
import json, os
_hf = [f for f in (f'../work/{WHO}/hem.json', os.path.join(os.path.dirname(os.path.abspath(__file__)), f'hem_{WHO}.json')) if os.path.exists(f)]; HEMT = json.load(open(_hf[0])) if _hf and not os.environ.get('NOHEM') else {}
def rolled(f):                     # the forearm takes half of the turn of the hand, so the wrist does not wring
    def g(t):
        p = f(t)
        for S_ in ('Left','Right'):
            u = nrm(WR-EL)*([1,1,1] if S_ == 'Left' else [-1,1,1]); Q = p.R.get(S_+'Hand')
            if Q is None: continue
            a = 2*math.degrees(math.atan2(np.array([Q[2,1]-Q[1,2], Q[0,2]-Q[2,0], Q[1,0]-Q[0,1]])@u, 1+np.trace(Q))); k = turn_about(u, a*.5); p.R[S_+'ForeArm'] = p.R.get(S_+'ForeArm', np.eye(3))@k; p.R[S_+'Hand'] = k.T@Q
        return p
    return g
def dressed(n, f, loop):           # the clip with its hem table (worked out by hemfit.py so that no thigh comes through the vest)
    if n not in HEMT: return f
    K = np.array(HEMT[n]); m = len(K)
    if m == 1: return lambda t: hem(f(t), K[0])
    c = CubicSpline(np.arange(m+1)/m, np.concatenate([K, K[:1]]), bc_type='periodic'); return lambda t: hem(f(t), c(t % 1))
CLIPS = {'Idle': (idle, 6., True), 'Walk': (walk, WALK['T'], True), 'Run': (run, RUN['T'], True), 'Drive': (drive, 4., True), 'Push': (push, 2., False), 'Carry': (carry, 3., True)}
if WHO == 'driver': CLIPS['Forklift'] = (forklift, 4., True)
CLIPS = {n: (rolled(f), T, l) for n, (f, T, l) in CLIPS.items()}; RAW = dict(CLIPS); CLIPS = {n: (dressed(n, f, l), T, l) for n, (f, T, l) in RAW.items()}
if __name__ == '__main__':
    for n, (f, T, loop) in CLIPS.items():
        # foot slide while on the ground, sole height, wrist to body
        P = [f(i/60) for i in range(61)]; Q = [p.fk() for p in P]; a = np.array([q[1]['LeftFoot'] for q in Q]); lo = min(q[1]['LeftFoot'][1] for q in Q); jump = np.abs(np.diff(np.array([[q[1][b] for b in BN] for q in Q]), axis=0)).max()
        print(n, 'ankle low %.1f'%lo, 'biggest step between 1/60ths %.1f cm'%jump, 'loop gap %.2f'%np.abs(np.array([Q[0][1][b]-Q[-1][1][b] for b in BN])).max(), 'hand', Q[0][1]['LeftHand'].round(0), 'reach', )
