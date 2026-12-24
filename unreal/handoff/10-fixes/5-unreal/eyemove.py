"""The eye in motion, one lead position per frame (1/60 s); each frame prints SL.Eye and the true rotation of ring and eyeball. Biggest turn per frame, per sequence."""
import sys, math, re; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/5-unreal')
import numpy as np, run as r
RING, BALL, LID = 'StaticMeshActor_15', 'StaticMeshActor_0', 'StaticMeshActor_2'      # names in Lvl_Plant, from "getall StaticMeshActor Tags"
ex, ey, ez = r.EYE; fx, fy = r.at(0, 620); FRONT = f'{fx:.0f} {fy:.0f} 470 {ex} {ey} {ez} 42'; SIDE = '1700 800 660 800 1300 730 32'
s = r.START + ['SL.Eye 1', 'SL.Tap H', 'wait 2', r.STOP]
def seq(name, pts, cam, strip=None, at=0):
    global s
    s += [f'SL.Go {pts[0][0]:.1f} {pts[0][1]:.1f} 57', 'SL.Look ' + cam, 'wait 4', f'SL.Audit SEQ_{name}']
    for i, (x, y) in enumerate(pts):
        if strip and i == at: s.append(f'strip fixes1/after_eyemove_{name} {strip}')
        s += [f'SL.Go {x:.2f} {y:.2f} 57', 'SL.Eye'] + [f'getall StaticMeshComponent RelativeRotation OUTER={a}' for a in (RING, BALL, LID)] + ['wait .001']
    s += ['SL.Audit SEQ_end', 'wait .5']
hold = lambda p, n: [p] * n
TH = 'threshold' in sys.argv
if TH:                                                     # 15 degrees a second, 1.8 m/s: from the front to one side, over to the other, back again
    up = [r.at(a / 4, 700) for a in range(0, 241)]; over = [r.at(a / 4, 700) for a in range(240, -241, -1)]
    seq('threshold_first', up + hold(up[-1], 60), FRONT, '48 1', 122); seq('threshold_there', over + hold(over[-1], 60), FRONT, '48 1', 280); seq('threshold_back', over[::-1] + hold(over[0], 60), FRONT, '48 1', 280)
else:
    line = lambda off: [(800 - .5348 * d + .8450 * off, 1300 - .8450 * d - .5348 * off) for d in np.arange(400, -401, -400 / 60)]    # 4 m/s, off = cm beside the middle
    for n, o in (('under', 0), ('under_back', 0), ('under_beside', 25)):
        p = line(o); p = p[::-1] if n == 'under_back' else p; seq(n, p + hold(p[-1], 90), SIDE, '48 1' if n == 'under' else '48 3', 36 if n == 'under' else 0)
    cross = [(800 + .845 * d, 1300 - .5348 * d) for d in np.arange(-400, 401, 400 / 60)]; seq('under_across', cross + hold(cross[-1], 90), SIDE, '48 3')
    seq('sudden', hold(r.at(0, 700), 5) + hold(r.at(180, 700), 175), SIDE, '48 1', 4); seq('sudden_over', hold(r.at(0, 700), 5) + hold(r.at(180, 700), 175), SIDE, '45 4')
    seq('lap_run', [r.at(math.degrees(i * 10 / 500), 500) for i in range(315)], SIDE)                                          # 6 m/s
L = r.run('after_eye_move' + '_threshold' * TH, s + ['quit'], extra=r.FIX, limit=560) if 'read' not in sys.argv else [re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l.rstrip()) for l in open(r.LOGS + '/after_eye_move' + '_threshold' * TH + '.log', encoding='utf-8-sig')]
def mat(p, y, q):                                          # Unreal's rotator -> matrix, rows = the piece's X, Y, Z in the world
    p, y, q = map(math.radians, (p, y, q)); sp, cp, sy, cy, sr, cr = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(q), math.cos(q)
    return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]])
ang = lambda A, B: math.degrees(math.atan2(np.linalg.norm([(M := A.T @ B)[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]), np.trace(M) - 1))
D = {}; cur = None
for l in L:
    m = re.search(r'SEQ_(\w+)', l)
    if m and 'Audit' in l: cur = None if m[1] == 'end' else m[1]; D.setdefault(cur, dict(e=[], R=[], B=[], L=[])) if cur else None; continue
    if not cur: continue
    m = re.search(r'lids ([\d.]+) ring (moves|FIXED).*?lead ([\d.]+) deg.*?front ([\d.]+) .*?tipped ([-\d.]+), hinge off level ([-\d.]+)', l)
    if m: D[cur]['e'].append([float(m[i]) for i in (1, 3, 4, 5, 6)])
    m = re.search(r'Pitch=([-\d.]+),Yaw=([-\d.]+),Roll=([-\d.]+)', l)
    if m:
        for k, a in (('R', RING), ('B', BALL), ('L', LID)):
            if a + '.' in l: D[cur][k].append(mat(*map(float, m.groups())))
print('sequence      frames | biggest turn in one frame (deg): ring, eyeball | biggest CHANGE of that turn frame to frame: ring, eyeball | ring starts at frame | most off front | least tip | most off the lead, at the end | biggest hinge tilt | lid parts from ring by')
for n, d in D.items():
    e = np.array(d['e']); R = [ang(a, b) for a, b in zip(d['R'], d['R'][1:])]; B = [ang(a, b) for a, b in zip(d['B'], d['B'][1:])]
    first = next((i for i, v in enumerate(R) if v > .02), -1); lid = [ang(a, b) for a, b in zip(d['R'], d['L'])]
    print(f'{n:13} {len(e):5} | {max(R):5.2f} (frame {int(np.argmax(R))}) {max(B):5.2f} (frame {int(np.argmax(B))}) | {np.abs(np.diff(R)).max():.2f} {np.abs(np.diff(B)).max():.2f} | {first} | {e[:, 2].max():.1f} | {e[:, 3].min():.1f} | {e[:, 1].max():.1f}, {e[-1, 1]:.1f} | {np.abs(e[:, 4]).max():.1f} | {min(lid):.2f}-{max(lid):.2f}')
    np.savetxt(f'{r.LOGS}/eyemove_{n}.csv', np.column_stack([e, [0] + R, [0] + B]), fmt='%.3f', delimiter=',', header='lids,off_lead,off_front,head_tipped,hinge_off_level,ring_turn,ball_turn', comments='')
if r.TROUBLE: print('TROUBLE', r.TROUBLE)
