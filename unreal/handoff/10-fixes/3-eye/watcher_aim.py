"""FSLWatcherAim from SLShift.cpp, line for line in Python (same x y z w quaternions, same A*B = B first, same component formulas as Unreal's FQuat / FVector; Z up).
The numbers are read out of the C++ file, so the test always runs with what the game has."""
import math, os, re
D = os.path.dirname(os.path.abspath(__file__)); SRC = open(os.path.join(D, 'SLShift.cpp')).read()
RAD = math.pi / 180
def num(n, s=1.0): return float(re.search(r'\b' + n + r' = ([\d.]+)', SRC[SRC.index('struct FSLWatcherAim'):]).group(1)) * s
EDGE, EASE, TIP, FAST, SLOW, LEVELMOST = (num(n, RAD) for n in ('Edge', 'Ease', 'Tip', 'Fast', 'Slow', 'LevelMost')); GAIN, PICK, LEVEL = num('Gain'), num('Pick'), num('Level')
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def size(a): return math.sqrt(dot(a, a))
def unit(a): return mul(a, 1 / size(a))
def qmul(a, b):                               # FQuat::operator*: b first, then a
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)
def qn(q): s = math.sqrt(sum(v * v for v in q)); return tuple(v / s for v in q)
def qa(ax, t): s = math.sin(t / 2); return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(t / 2))
def qr(q, v): u = q[:3]; t = mul(cross(u, v), 2); return add(add(v, mul(t, q[3])), cross(u, t))
def qbetween(a, b):                           # FQuat::FindBetweenNormals
    w = 1 + dot(a, b)
    if w < 1e-6: raise ValueError('opposite directions')
    c = cross(a, b); return qn((c[0], c[1], c[2], w))
X, Y, UP = (1, 0, 0), (0, 1, 0), (0, 0, 1)
def between(a, b): return math.atan2(size(cross(a, b)), dot(a, b))
def toward(a, b, by):
    ax = cross(a, b); s = size(ax); whole = math.atan2(s, dot(a, b))
    if by >= whole or s < 1e-9: return b if by > 0 else a
    return unit(qr(qa(mul(ax, 1 / s), by), a)) if by > 0 else a
def tipped(a):
    if a[2] <= -math.sin(TIP): return a
    s = math.hypot(a[0], a[1])
    if s < 1e-4: return (0, 0, -1)
    return (a[0] / s * math.cos(TIP), a[1] / s * math.cos(TIP), -math.sin(TIP))
class Aim:
    def __init__(o):
        o.hung = qn((-.064002, -.220688, .934762, .270964)); f = qr(o.hung, Y); o.rest = tipped(f)
        o.head = qmul(qbetween(f, o.rest), o.hung); o.gaze = o.rest; o.speed = 0.; o.over = False
    def step(o, to, live, dt):
        goal = tipped(to); was = qr(o.head, Y)
        want = min(FAST if live else SLOW, GAIN * max(0., between(was, to) - EASE if live else between(was, goal)))
        o.speed = min(want, o.speed + PICK * dt); now = toward(was, goal, o.speed * dt)
        o.head = qn(qmul(qbetween(was, now), o.head))
        f, x = qr(o.head, Y), qr(o.head, X); l = mul(cross(f, UP), -1 if o.over else 1); flat = size(l)
        if flat > 1e-4:
            off = math.atan2(dot(f, cross(x, l)), dot(x, l))
            if abs(off) > 100 * RAD: o.over = not o.over; off -= math.copysign(math.pi, off)
            most = LEVELMOST * flat * dt
            o.head = qn(qmul(qa(f, max(-most, min(most, off * (1 - math.exp(-LEVEL * flat * dt))))), o.head))
        look = to if live else goal; o.gaze = toward(o.gaze, look, between(o.gaze, look) * (1 - math.exp(-6 * dt)))
        if between(f, o.gaze) > EDGE: o.gaze = toward(f, o.gaze, EDGE)
    def tick(o, to, live, dt):
        dt = min(dt, .25); n = math.ceil(dt * 60 - 1e-3)
        for _ in range(n): o.step(to, live, dt / n)
    def ball(o): return qmul(qbetween(qr(o.head, Y), o.gaze), o.head)
