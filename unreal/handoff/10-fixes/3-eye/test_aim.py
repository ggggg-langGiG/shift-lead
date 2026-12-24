"""Walks the lead along paths round and under the eye and checks how the head and eyeball turn. Any python 3: python test_aim.py"""
import math, random, sys
from watcher_aim import *
EYE = (800, 1300, 720); DEG = 180 / math.pi; RUN = 650 * 1.6 * 1.3; bad = []                # sprint with all three boots upgrades
def way(x, y, feet=0): return unit((x - EYE[0], y - EYE[1], feet + 112.5 + 50 - EYE[2]))   # as in Draw: body middle + 50
def turned(a, b): d = qmul(b, (-a[0], -a[1], -a[2], a[3])); return 2 * math.atan2(size(d[:3]), abs(d[3]))
def run(name, path, secs, dts, settle=10., live=lambda t: True, start=None, quiet=False, passes=None):
    """path(t) -> x, y; after secs the lead stands still for `settle` seconds"""
    A = start or Aim(); t = 0; r = dict(head=0., ball=0., edge=0., late=0., tip=90., pin=0., acc=0.); lastw = None; k = 0; poses = []
    while t < secs + settle:
        dt = dts(k); k += 1; t += dt; to = way(*path(min(t, secs))) if live(t) else A.rest; h, b = A.head, A.ball(); A.tick(to, live(t), dt); d = min(dt, .25)
        w = turned(h, A.head) / d; r['head'] = max(r['head'], w); r['ball'] = max(r['ball'], turned(b, A.ball()) / d)
        f = qr(A.head, Y); r['edge'] = max(r['edge'], between(f, qr(A.ball(), Y))); r['tip'] = min(r['tip'], math.asin(-f[2]) * DEG); r['pin'] = max(r['pin'], abs(math.asin(qr(A.head, X)[2])) * DEG)
        if t > .8 and live(t) and t < secs: r['late'] = max(r['late'], between(qr(A.ball(), Y), to))
        poses.append((t, A.head, A.ball()))
    off = between(qr(A.ball(), Y), to if live(t) else A.rest) * DEG; ho = between(qr(A.head, Y), qr(A.ball(), Y)) * DEG; lev = abs(math.asin(qr(A.head, X)[2])) * DEG
    if not quiet: print(f"{name:44s} head turns at most {r['head']*DEG:4.0f} deg/s, eyeball {r['ball']*DEG:4.0f} | eyeball off head's front at most {r['edge']*DEG:4.1f}, at the end {ho:4.1f} | behind the lead at most {r['late']*DEG:4.1f}, at the end {off:.2f} | least tip {r['tip']:.1f}, pins off level at most {r['pin']:.0f}, at the end {lev:.2f}")
    def need(ok, what):
        if not ok: bad.append(f'{name}: {what}')
    need(r['edge'] * DEG <= EDGE * DEG + 1e-6, 'eyeball past the edge'); need(off < .1, f'not on the lead at the end {off}'); need(ho <= 30.01, 'eyeball left near the edge')
    need(r['head'] <= FAST + LEVELMOST + 1e-6, 'head too fast'); need(r['tip'] >= TIP * DEG - 1e-6, 'head tipped up into the mount'); need(r["pin"] < 50, "pins could reach the mount"); need(lev < 1, f'hinge not level at the end {lev}')
    A.poses = poses; A.r = r; return A
f60 = lambda k: 1 / 60; f20 = lambda k: 1 / 20; f165 = lambda k: 1 / 165
def wild(seed): R = random.Random(seed); return lambda k: R.choice((1 / 240, 1 / 144, 1 / 60, 1 / 30, 1 / 20, 1 / 12)) if R.random() > .01 else 1.5
def circle(rad, v, sg=1, a0=0): return lambda t: (800 + rad * math.cos(a0 + sg * v * t / rad), 1300 + rad * math.sin(a0 + sg * v * t / rad))
def line(x0, y0, x1, y1, v): L = math.hypot(x1 - x0, y1 - y0); return lambda t: (x0 + (x1 - x0) * min(1, v * t / L), y0 + (y1 - y0) * min(1, v * t / L))
if __name__ == '__main__':
    print(f'Numbers from SLShift.cpp: edge {EDGE*DEG:.0f}, ease {EASE*DEG:.0f}, least tip {TIP*DEG:.0f}, fast {FAST*DEG:.0f} deg/s, slow {SLOW*DEG:.0f}, gain {GAIN}, pick-up {PICK}\n')
    for fn, f in (('60', f60), ('20', f20), ('165', f165), ('wild + 1.5 s hitches', wild(1))):
        run(f'circle 6 m, walk, {fn} fps', circle(600, 650), 12, f); run(f'circle 3 m, sprint, {fn} fps', circle(300, RUN, -1), 8, f); run(f'circle 25 m, sprint, {fn} fps', circle(2500, RUN), 12, f)
        for off in (0, 5, 60, 200): run(f'sprint under, {off/100:.2f} m to the side, {fn} fps', line(800 - 1500, 1300 + off, 800 + 1500, 1300 + off, RUN), 3000 / RUN, f)
        run(f'under along the way it hangs, {fn} fps', line(800 - 957, 1300 - 1511, 800 + 957, 1300 + 1511, 650), 5.5, f)
        run(f'there and back every .7 s under it, {fn} fps', lambda t: (800 + 400 * (abs((t / .7) % 2 - 1) * 2 - 1), 1320), 9.8, f)
        run(f'eye opens with the lead right behind, {fn} fps', lambda t: (800 + 957, 1300 + 1511), 1, f)
        run(f'lead jumps from side to side, {fn} fps', lambda t: (2300, 1300) if int(t) % 2 else (-700, 1310), 9, f)
        run(f'eye shuts, back to rest, {fn} fps', circle(500, 650), 5, f, live=lambda t: t < 5)
    # jitter: the lead shuffles a few cm to and fro right where the head starts to follow, and just stands
    A = Aim(); a0 = None; x = 0; wob = 0
    for k in range(60 * 20):
        p = (800 - 400 + (4 * math.sin(k * .9)), 1300 + 300); to = way(*p); h = qr(A.head, Y); A.tick(to, True, 1 / 60)
        if k > 600: wob = max(wob, between(h, qr(A.head, Y)) * DEG)
    print(f'\nshuffling 8 cm to and fro at the threshold: head moves at most {wob:.4f} deg a frame'); 
    if wob > .5: bad.append('jitter')
    A = Aim(); [A.tick(way(1200, 1600), True, 1 / 60) for _ in range(1200)]; h = A.head; [A.tick(way(1200, 1600), True, 1 / 60) for _ in range(60)]; s = turned(h, A.head) * DEG
    print(f'standing still: head drifts {s:.6f} deg in a second'); 
    if s > .1: bad.append('drift')
    # the same walk at different frame rates ends up in the same place all along
    for nm, p, secs in (('circle', circle(400, RUN), 6), ('under', line(-400, 1330, 2000, 1330, RUN), 1.7)):
        q = {n: run('', p, secs, (lambda n: lambda k: 1 / n)(n), quiet=True).poses for n in (20, 60, 240)}; w = 0
        for t, h, b in q[20]:
            for n in (60, 240): m = q[n][min(len(q[n]) - 1, round(t * n) - 1)]; w = max(w, turned(h, m[1]) * DEG)
        print(f'{nm}: head at 20 and 240 fps never more than {w:.1f} deg from 60 fps'); 
        if w > 15: bad.append(f'frame rate matters: {nm} {w}')
    # random walks: ten minutes in all
    R = random.Random(7); wm = 0
    for i in range(60):
        pts = [(800 + R.uniform(-2500, 2500) * R.random() ** 2, 1300 + R.uniform(-2500, 700) * R.random() ** 2) for _ in range(8)]
        def path(t, pts=pts): k = min(6, int(t)); u = min(1, t - k); return tuple(pts[k][j] + (pts[k + 1][j] - pts[k][j]) * u for j in (0, 1))
        A = run(f'random {i}', path, 7, wild(i), quiet=True); wm = max(wm, A.r['pin'])
    print(f'60 random walks done, pins off level at most {wm:.0f} deg'); print('\n' + ('FAILED\n' + '\n'.join(bad) if bad else 'ALL PASSED')); sys.exit(bool(bad))
