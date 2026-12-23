# How much air there is round the carried bottles, over the whole path of both arms. Used by check_robots.py.
# Shapes come from build/full/meshes.glb: the bottle with its cap as a turned outline, everything else as points on its surface.
import json, struct, math, os
import numpy as np
# height above the base, radius (metres): body, shoulder, neck, cap
PROF = np.array([(0, 0), (0, .145), (.02, .166), (.40, .166), (.46, .152), (.51, .102), (.54, .054), (.561, .057), (.64, .057), (.64, 0)])
def outline(h, r):                                # signed distance to the bottle, metres; negative = inside
    p = np.stack([h, r], -1)[..., None, :]; a, b = PROF[:-1], PROF[1:]; ab = b - a
    t = np.clip(((p - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1); d = np.sqrt((((a + t[..., None] * ab) - p) ** 2).sum(-1)).min(-1)
    return np.where((h > 0) & (h < .64) & (r < np.interp(h, PROF[1:-1, 0], PROF[1:-1, 1])), -d, d)
def skin(step=.03, n=16):                         # points on a bottle
    out = []
    for a, b in zip(PROF[:-1], PROF[1:]):
        for t in np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / step) + 1)): out.append(a + (b - a) * t)
    return np.array([(r * math.cos(k * 2 * math.pi / n), h, r * math.sin(k * 2 * math.pi / n)) for h, r in out for k in range(n if r > 0 else 1)])
SKIN = skin()
def load(root, names, step=.02):                  # meshes as points, game axes (y up)
    raw = open(os.path.join(root, 'build', 'full', 'meshes.glb'), 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; g = json.loads(raw[20:20 + n]); body = raw[28 + n:]
    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; c = {'SCALAR': 1, 'VEC3': 3}[a['type']]; t = np.dtype({5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']])
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); s = v.get('byteStride') or t.itemsize * c
        return np.ndarray((a['count'], c), t, body, o, (s, t.itemsize)).copy()
    out = {}
    for nd in g['nodes']:
        nm = nd.get('name', '')[8:]
        if nm not in names: continue
        pts = []
        for p in g['meshes'][nd['mesh']]['primitives']:
            P = acc(p['attributes']['POSITION']).astype(float); T = P[acc(p['indices']).reshape(-1, 3).astype(int)]
            for t in T:
                m = max(1, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])) / step))
                i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); k = i + j <= m; u, w = i[k] / m, j[k] / m; pts.append(t[0] + u[:, None] * (t[1] - t[0]) + w[:, None] * (t[2] - t[0]))
        out[nm] = np.unique(np.round(np.concatenate(pts), 3), axis=0)
    return out
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([(c, 0, s), (0, 1, 0), (-s, 0, c)])
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([(1, 0, 0), (0, c, -s), (0, s, c)])
LIE = rx(-math.pi / 2)                             # a bottle in a rack: neck toward the robots
FAR = .10                                          # only air under 10 cm is measured
AX = np.array([(0, h, 0) for h in np.linspace(.08, .6, 7)])
def pairs(A, B):                                  # bottles against bottles, the points of each on the other
    if not A or not B: return FAR, None
    ca, cb = [np.stack([AX * (s[0], s[1], s[0]) @ R.T + o for R, o, s in Q]) for Q in (A, B)]
    d = np.sqrt(((ca[:, None, :, None] - cb[None, :, None, :]) ** 2).sum(-1)).min((2, 3)) - 2 * .166 * .85 - .05; best = FAR; where = None
    for i, j in zip(*np.nonzero(d < FAR)):
        for P, Q in ((A[i], B[j]), (B[j], A[i])):
            g, w = gap(SKIN * (P[2][0], P[2][1], P[2][0]) @ P[0].T + P[1], [Q])
            if g < best: best, where = g, w
    return best, where
def gap(pts, mats):                                # least distance from points to each bottle (rotation, base, (scale across, scale along))
    best = FAR; where = None
    for R, o, s in mats:
        c = o + R @ np.array((0, .32 * s[1], 0)); q = pts - c; q = q[(np.abs(q) < .32 * s[1] + .1).all(1)]
        if not len(q): continue
        l = q @ R / (s[0], s[1], s[0]); l[:, 1] += .32; r = np.hypot(l[:, 0], l[:, 2]); k = (r < .3) & (np.abs(l[:, 1] - .32) < .46)
        if not k.any(): continue
        d = outline(l[k, 1], r[k]) * s[0]; i = d.argmin()
        if d[i] < best: best = d[i]; where = q[k][i] + c
    return best, where

def rack_bottles(g, r):                            # as SLRobots.cpp DrawRack puts them
  x,z=g['path'](r.s);out=[]
  def j(row,c,m): out.append((LIE,np.array((x+(c-1.5)*.35,.35+.327+row*.35,z+m+.255)),(.85,.85)))
  e=g['ease'];t=40-r.ret
  for G in range(3):
    if r.ret<=0: break
    h=8 if G<2 else 4;tg=max(0,min(2*h,t));t-=tg
    for J in range(h):
      n=(0 if J<tg-h else 1) if tg>=h else (1 if J<tg else 2);row=G*2+J//4;c=J%4
      if n==2: j(row,c,.27);j(row,c,-.365)
      elif n==1: j(row,c,.27+(-.635)*e(r.slide/.5) if r.slide>=0 and r.srow==G*2 else -.365)
  k=0
  for a,b,back in g['PASS']:
    for row in range(a,b+1):
      for c in range(4):
        if k<r.full:
          m=.27 if back else -.365
          if r.fs>=0 and r.fk0<=k<r.fk0+r.fn: m=-.365+.635*e(r.fs/.5)
          j(row,c,m)
        k+=1
  return out

def survey(g, secs=62, every=2):
    """Runs both arms for `secs` with nothing in the way. Returns {(robot, what): (gap, second, place, arm step)} and lane 5's own neck measure."""
    pi = math.pi; ease = g['ease']; low = {}; neck = [-9, 0]; n = 0; passes = [set(), set()]
    M = load(g['ROOT'], {'BottleRack_Lo', 'Robot_Turntable', 'Robot_LowerArm', 'Robot_UpperArm', 'Robot_Pedestal'}, .03); s = g['Sim'](g['Always']())
    while s.now < secs:
        s.step(); n += 1
        for a in s.arms:
            r = s.rob(a.load); p = r and s.passat(r.full if a.load else 40 - r.ret)
            if p and a.k == 6: passes[a.load].add(p[0])
            if n % every or not a.n(): continue
            X = 15 if a.load else 1; yaw, R, y, rot, hy = a.cur; y -= a.dip
            RY = ry(yaw); O = np.array((X, 1.05, 10.95)); H = O + RY @ np.array((0, y - .55, -R)); RH = ry(yaw + hy) @ rx(rot)
            lv = max(0, min(1, rot / (pi / 2))); sc = 1 - .15 * lv; wd = sc * (1 - g['SLIM'] * lv * (1 - ease((R - g['SLIMEND']) / (g['IN'] - g['SLIMEND']))))
            B = [(RH, H + RH @ np.array((-.525 + .35 * c, -.08 - .6 * sc, -.175 if h else .175)), (wd, sc)) for h in (0, 1) for c in range(a.hi if h else a.lo)]
            def note(what, d, w):
                if w is not None and d < low.get((a.load, what), (9,))[0]: low[a.load, what] = (d, round(s.now, 2), np.round(w, 2).tolist(), a.k)
            for r in s.racks:
                x, z = g['path'](r.s)
                if abs(x - H[0]) > 2.2 or abs(z - H[2]) > 2: continue
                Q = rack_bottles(g, r); note('bottles in the racks', *pairs(B, Q)); note('rack frame', *gap(M['BottleRack_Lo'] + np.array((x, .35, z)), B))
                for Rm, o, (w, l) in B:            # SLTestLine.cpp: the neck point .60 up a rack bottle, inside a carried bottle's body?
                    K = (np.array([q[1] + q[0] @ np.array((0, .6 * .85, 0)) for q in Q]) - o) @ Rm if Q else np.zeros((0, 3))
                    if len(K):
                        v = np.minimum(np.minimum(K[:, 1], .42 * l - K[:, 1]), .165 * l - np.hypot(K[:, 0], K[:, 2])).max(); neck[0] = max(neck[0], v); neck[1] += v > 0
            dy = y - .82; d = math.hypot(dy, R); th = math.atan2(dy, R) + math.acos((1.25 ** 2 + d * d - 1.45 ** 2) / (2 * 1.25 * d)); ev, eh = .82 + 1.25 * math.sin(th), 1.25 * math.cos(th)
            note('own arm', *gap(M['Robot_Turntable'] @ RY.T + O, B)); note('own arm', *gap(M['Robot_Pedestal'] + np.array((X, 0, 10.95)), B))
            for nm, ang, at in (('Robot_LowerArm', -math.atan2(ev - .82, -eh), (0, .82, 0)), ('Robot_UpperArm', -math.atan2(y - ev, -(R - eh)), (0, ev, -eh))):
                Q = RY @ rx(ang); note('own arm', *gap(M[nm] @ Q.T + O + RY @ np.array(at), B))
    return low, neck, passes
