import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ingame import *
print('N keys', {c: len(keys(c)) for c in FN}, 'leg short of its place cm', {c: round(max(f.short), 1) for c, f in FN.items()}, 'speeds', SPEED)
eu = lambda p, b: (p.cs(b).to_quaternion()@RQ[b].inverted()).to_euler('XYZ')
for n, G in (('old', OLD), ('new', NEW)):
    for v in (170, 260, 320, 380, 650, 1040):
        P = [posed(G, v, 0, i/40) for i in range(40)]; r = lambda f: '%.0f..%.0f' % (min(map(f, P)), max(map(f, P))); D = math.degrees; w, st, rt, cy = pace(G, v); s = slide(G, v)
        print('N', n, v, f'run {w:.2f} stride {st:.2f} rate {rt:.2f} steps/s {2*cy:.1f} slide {s[0]:.0f}% low {s[1]:.1f} miss {s[2]:.1f} | twist', r(lambda p: D(eu(p, 'Spine2').z-eu(p, 'Hips').z)), 'hipyaw', r(lambda p: D(eu(p, 'Hips').z)), 'tip', r(lambda p: D(eu(p, 'Hips').y)), 'lean', r(lambda p: D(eu(p, 'Spine2').x)), 'hand x', r(lambda p: p.pos('LeftHand').x*100), 'fwd', r(lambda p: -p.pos('LeftHand').y*100), 'z', r(lambda p: p.pos('LeftHand').z*100), 'ankle x', r(lambda p: p.pos('LeftFoot').x*100), 'head z', r(lambda p: p.pos('Head').z*100))
    for v, y in ((650, 45), (650, 90), (650, -90), (1040, 45)): s = slide(G, v, y); print('N', n, v, 'yaw', y, f'slide {s[0]:.0f}% low {s[1]:.1f} miss {s[2]:.1f}')

# the real shoes against the floor, and hands against the clothes, on the full mesh
import hemtest as H
o = bpy.data.objects[rig9.NAME+'_hi']; pt = H.parts(o); co = H.verts(o); W = H.weights(o); F = H.tris(o); fo = H.outer(co, F, pt['vest']); Fj = F[pt['jeans'][F].all(1)]; ix = lambda k: [i for i, b in enumerate(rig9.B) if k in b]; shoe = W[:, ix('Foot')+ix('Toe')].sum(1) > .9; hand = W[:, ix('Hand')].sum(1) > .6; Fh = F[hand[F].all(1)]; Fc = np.concatenate([F[pt['vest'][F].all(1)], Fj]); floor = co[shoe][:, 2].min()
for n, G in (('old', OLD), ('new', NEW)):
    for v, y, c in ((170, 0, 0), (320, 0, 0), (650, 0, 0), (650, 90, 0), (650, -90, 0), (650, 45, 0), (650, 0, 1), (1040, 0, 0), (1040, 45, 0)):
        r = []
        for i in range(24): q = H.skin(co, W, H.mats(posed(G, v, y, i/24, bool(c)))); x = H.crossing(q, fo, Fj); r.append((q[shoe][:, 2].min()-floor, x, H.seen(q, fo, Fj) if x else 0, H.crossing(q, Fc, Fh)))
        r = np.array(r); print('N mesh', n, v, 'yaw', y, 'box' if c else '', 'lowest shoe %.1f cm, vest cut mean %.1f max %.1f, jeans seen max %.1f cm2, hand in clothes max %.1f' % (r[:, 0].min()*125, r[:, 1].mean(), r[:, 1].max(), r[:, 2].max(), r[:, 3].max()))
