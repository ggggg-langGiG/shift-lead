"""The turning eye standing still: numbers at worker 3's five spots, what the player sees, the eye shut, a blink, names of the pieces."""
import sys, math; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/5-unreal')
import run as r
ex, ey, ez = r.EYE; SP = dict(front=(465,771), right=(166,1701), left=(1434,899), behind=(1135,1829), beneath=(800,1300))
def yp(x, y):
    d = math.hypot(ex - x, ey - y); return (math.degrees(math.atan2(ey - y, ex - x)) if d > 5 else 57), math.degrees(math.atan2(ez - 175, d))
def still():
    s = r.START + ['getall StaticMeshActor Tags', 'SL.Eye 1', r.STOP, 'SL.Tap H']
    fx, fy = r.at(0, 620); cam = f'{fx:.0f} {fy:.0f} 470 {ex} {ey} {ez} 42'
    for n, (x, y) in SP.items(): s += [f'SL.Go {x} {y} 0', 'wait 4', 'SL.Eye', 'SL.Look 1700 800 660 800 1300 730 32', 'wait .6', r.shot(f'after_eye2_{n}_aside')]
    for n, (x, y) in r.PLACES.items():                    # as in run.py, only higher over the head
        s += [f'SL.Go {x:.0f} {y:.0f} {yp(x, y)[0]:.0f}', f'SL.Look {x:.0f} {y:.0f} 235 {ex} {ey + (1 if n == "beneath" else 0)} {ez} {24 if n != "beneath" else 50}', 'wait 3', 'SL.Eye', r.shot(f'after_eye_{n}_from_player')]
    s += ['SL.Go 465 771 0', 'SL.Look ' + cam, 'wait 3', 'SL.Until', 'SL.Eye 1', 'wait 3.8', 'strip fixes1/after_eye_blink 24 2', 'wait 2']
    s += ['SL.Go 1135 1829 0', 'SL.Eye 1', 'wait 3', 'SL.Look 1700 800 660 800 1300 730 32', 'wait .5', 'SL.Eye 0', 'strip fixes1/after_eye_shutting 24 8', 'wait 6', 'SL.Eye', r.shot('after_eye_shut_aside'), 'SL.Look ' + cam, 'wait .8', r.shot('after_eye_shut_front'), 'SL.Look 800 1301 200 800 1300 720 42', 'wait .8', r.shot('after_eye_shut_beneath')]
    ux, uy = r.at(90, 700); return s + [f'SL.Look {ux:.0f} {uy:.0f} 700 {ex} {ey} {ez} 30', 'wait .8', r.shot('after_eye_shut_side'), 'SL.Until', 'SL.Eye 1', 'strip fixes1/after_eye_opening 24 4', 'wait 3', 'quit']
def head():                                               # the head in the test camera: the lead's sway, and what first person really shows
    x, y = r.PLACES['front']; s = r.START + ['SL.Eye 1', 'SL.Tap V 1', 'wait .1', 'SL.Tap V 0', 'wait 2', 'SL.State firstperson', r.STOP, 'SL.Tap H', f'SL.Go {x:.0f} {y:.0f} {yp(x, y)[0]:.0f}', f'SL.Look {x:.0f} {y:.0f} 200 {ex} {ey} {ez} 24', 'wait 2', 'trace fixes1/headsway', 'strip fixes1/headsway 24 30', 'wait 13', 'trace']
    s += ['SL.Cam', 'wait .5', 'SL.State firstperson', 'trace fixes1/headfirst']
    for n, (x, y) in SP.items(): s += [f'SL.Go {x} {y} {yp(x, y)[0]:.0f} {min(68, yp(x, y)[1]):.0f}', 'wait 4', 'SL.Eye', r.shot(f'after_eye_firstperson_{n}')]
    return s + ['trace', 'quit']
for a in sys.argv[1:]:
    L = r.run('after_eye_' + a, globals()[a](), extra=r.FIX, limit=170)
    for l in L:
        if 'SL Eye' in l or 'irst' in l and 'SL ' in l and 'Exec' not in l: print(l[-260:])
        if 'WatcherEye' in l: print(l[-200:])
if r.TROUBLE: print(r.TROUBLE)
