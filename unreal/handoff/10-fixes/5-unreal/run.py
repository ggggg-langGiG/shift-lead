"""Shoots or measures the game for fixes round 1, always the same way.
  python run.py shots before [general barcode station visual eye]     pictures -> build/shots/fixes1/before_*.png
  python run.py fps before                                    frame times -> build/shots/fixes1/before_fps.txt
  python run.py bat before                                    the frame limits a launch like the .bat has
Safety: every run has -saveddirsuffix=Test, so the game reads and writes ShiftLeadGame/Saved_Test (made fresh, thrown away after), never ShiftLeadGame/Saved.
It will not start while any UnrealEditor is open, and stops its OWN process if somebody else opens one meanwhile. ShiftLeadGame/Saved is fingerprinted round each run."""
import subprocess, sys, os, time, re, shutil, hashlib, json, csv, glob, math
R = 'C:/Users/justi/Desktop/Shift Lead Unreal'; UE = 'C:/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe'
PRJ = R + '/ShiftLeadGame/ShiftLeadGame.uproject'; SAVED = R + '/ShiftLeadGame/Saved'; TEST = R + '/ShiftLeadGame/Saved_Test'; LOGS = R + '/build/logs/fixes1'; OUT = R + '/build/shots/fixes1'; STEPS = LOGS + '/steps'
for d in (LOGS, OUT, STEPS): os.makedirs(d, exist_ok=True)

def editors():
    t = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return {int(r[1]): r[0] for r in csv.reader(t.splitlines()) if len(r) > 1 and r[0].lower().startswith('unrealeditor')}
def prints():
    o = {}
    for a, _, fs in os.walk(SAVED):
        for f in fs:
            p = os.path.join(a, f)
            with open(p, 'rb') as h: o[os.path.relpath(p, SAVED)] = hashlib.sha256(h.read()).hexdigest()
    return o
TROUBLE = []                                              # anything here: the script ends with exit code 1
CSVTEST = os.path.expandvars('$LOCALAPPDATA/UnrealEngine/5.9/Saved_Test').replace('\\', '/')      # -csvCaptureFrames makes Unreal keep Saved_Test here instead
def clean():
    if os.path.exists(CSVTEST): shutil.rmtree(CSVTEST, ignore_errors=True)
    assert TEST.endswith('/Saved_Test')
    for i in range(5):
        if not os.path.exists(TEST): return
        shutil.rmtree(TEST, ignore_errors=True); time.sleep(1)
    print('NOT STARTED: Saved_Test could not be cleared'); sys.exit(8)
def run(name, steps, res=(2560, 1440), extra=(), limit=300, cap=False, game_args=('-SLAutoStart',)):
    """cap=False: no frame limit. Returns the log lines."""
    e = editors()
    if e: print('NOT STARTED, open already:', e); sys.exit(9)
    clean(); before = prints(); f = f'{STEPS}/{name}.txt'; open(f, 'w', newline='\n').write('\n'.join(steps) + '\n'); log = f'{LOGS}/{name}.log'
    pre = '' if cap else 't.MaxFPS 0, r.VSync 0, '
    a = [UE, PRJ, '/Game/ShiftLead/Lvl_Plant', '-game', '-windowed', f'-ResX={res[0]}', f'-ResY={res[1]}', '-RenderOffscreen', '-nosound', '-unattended', *([] if cap else ['-novsync']), '-saveddirsuffix=Test', *game_args, *extra]
    # Unreal wants the quotes round the value only
    line = subprocess.list2cmdline(a) + f' -ExecCmds="{pre}SL.Play {f}" -abslog="{log}"'
    t = time.time(); p = subprocess.Popen(line, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); why = 'ended by itself'
    while p.poll() is None:
        time.sleep(2)
        others = {k: v for k, v in editors().items() if k != p.pid}
        if others: p.terminate(); why = f'STOPPED: somebody opened {others}'; break
        if time.time() - t > limit: p.terminate(); why = 'STOPPED: took too long'; break
    p.wait(); time.sleep(1); after = prints()
    ch = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    L = [re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l.rstrip()) for l in open(log, encoding='utf-8-sig', errors='replace')]
    bad = [l[:300] for l in L if 'UnifiedErrorTest' not in l and re.search(r'Fatal error|Assertion failed|Ensure condition|LogTemp: Error|NEVER CAME|TOO LONG', l)]
    print(f'{name}: {why}, code {p.returncode}, {time.time() - t:.0f} s | own Saved folder changed: {ch or "nothing"} | test save used: {os.path.isdir(TEST) or os.path.isdir(CSVTEST)} | trouble: {bad or "none"}', flush=True)
    if ch: TROUBLE.append(f'{name}: the OWNER\'S Saved changed {ch}')
    if why != 'ended by itself' or p.returncode or not any('SL play done' in l for l in L): TROUBLE.append(f'{name}: cut short ({why}, code {p.returncode})')
    return L

FIX = ('-UseFixedTimeStep', '-FPS=60', '-FixedSeed')      # every picture run plays the same frames: 1/60 s each. NOT the same random faults: these differ from run to run (seen 24 Dec)
def shot(n): return 'shot fixes1/' + n
START = ['wait 2', 'SL.Set Luck 0', 'SL.Warm 58', 'SL.Set Luck 0', 'wait 1']
STOP = 'SL.Until 0 0'                                     # stops the shift clock; the picture, the eye and the lead's place go on

def barcode(w):
    X = 5170; y = 1535
    return START + [STOP, 'SL.Tap H', 'wait .5',
        f'SL.Look {X} {y + 90} 168 {X} {y} 164 60', 'wait 2', shot(f'{w}_barcode_near'),
        f'SL.Look {X} {y + 400} 165 {X} {y} 125 60', 'wait 2', shot(f'{w}_barcode_mid'),
        f'SL.Look {X - 150} {y + 420} 165 {X + 250} {y} 125 85', 'wait 2', shot(f'{w}_barcode_mid_wide'),
        f'SL.Look 3700 {y + 250} 165 5200 {y} 125 60', 'wait 2', shot(f'{w}_barcode_far'),
        f'SL.Look 3700 {y + 250} 165 5200 {y} 125 20', 'wait 2', shot(f'{w}_barcode_far_zoom'),
        f'SL.Look {X} 2450 175 {X} {y} 150 85.6', 'wait 2', shot(f'{w}_barcode_far_front'),
        # the view slides 1 cm a frame, 4 m away: 12 frames in a row
        f'SL.Look 5300 1935 170 5300 1538 160 60', 'wait 2', f'strip fixes1/{w}_barcode_creep 12 1',
        *[c for i in range(16) for c in (f'SL.Look {5300 - i} 1935 170 {5300 - i} 1538 160 60', 'wait .001')], 'wait .5',
        # as the player sees them: standing, then moving sideways, walking and turning
        'SL.Cam', 'SL.Until', f'SL.Go 5400 {y + 350} 270 -4', 'wait 2', shot(f'{w}_barcode_player'),
        'SL.Tap D 1', 'wait .4', f'strip fixes1/{w}_barcode_move 8 1', 'wait .5', 'SL.Tap D 0',
        f'SL.Go 4000 {y + 350} 340 -2', 'wait 1.5', shot(f'{w}_barcode_player_far'), 'SL.Tap W 1', 'wait .5', f'strip fixes1/{w}_barcode_walk 8 1', 'wait .5', 'SL.Tap W 0',
        'SL.State end', 'wait .5', 'quit']

def visual(w, n=60):
    s = START + ['SL.Go 300 -200 90', 'wait .5']
    for k in range(n):
        s += ['SL.Set T 60', 'SL.Set Luck 0', 'SL.Set CapHopper 100', 'SL.Mini visual', 'until Play 4', 'wait .5', shot(f'{w}_visual_{k:02d}')]
        if k == 0: s += ['SL.Right', 'SL.Right', 'wait .4', shot(f'{w}_visual_marked')]
        s += ['SL.MiniSolve', 'until Result 6', 'wait .15', f'SL.Audit visual{k:02d} all', 'until Off 6', 'wait .1']
    return s + ['wait .5', 'quit']
def station(w):                                           # kickout close-up (control) and the inspection window from the hall, early in the shift
    s = START + ['SL.Go 300 -200 90', 'wait .5']
    s += ['SL.Mini reject', 'until Play 4', 'wait .5', shot(f'{w}_kickout'), 'SL.Tap Escape', 'until Off 4',
        STOP, 'SL.Tap H', 'SL.Go -1215 -1000 270', 'wait 2.5', shot(f'{w}_visual_hall_player'),
        'SL.Go -700 -900 270', 'SL.Look -1215 -900 175 -1215 -1250 140 75', 'wait 2', shot(f'{w}_visual_hall_front'),
        'SL.Look -850 -950 190 -1215 -1250 140 60', 'wait 2', shot(f'{w}_visual_hall_side'), 'wait .5', 'quit']
    return s

EYE = (800, 1300, 720); FWD = (-.5348, -.8450)            # where it is, and which way it hangs (on the floor)
def at(deg, r):                                           # deg round the eye from its front, seen from above
    a = math.radians(deg); return EYE[0] + r * (FWD[0] * math.cos(a) - FWD[1] * math.sin(a)), EYE[1] + r * (FWD[0] * math.sin(a) + FWD[1] * math.cos(a))
PLACES = dict(front=at(0, 1190), slant=at(-45, 1100), side_a=at(90, 1200), side_b=at(-90, 1000), behind=at(180, 1000), beneath=(800, 1301))
def find_eye(w): 
    s = ['wait 2', 'SL.Set Luck 0', 'SL.Go 163 294 57']
    for k in range(60): s += ['SL.Warm 2', 'SL.Set Luck 0', 'wait .1', f'SL.Audit eye{k:02d} all']
    return s + ['quit']
def eye(w, k, later=0):                                            # k: how many times 2 s until it is open
    s = ['wait 2', 'SL.Set Luck 0', 'SL.Go 163 294 57']
    for _ in range(k + 1): s += ['SL.Warm 2', 'SL.Set Luck 0', 'wait .1']
    s += [STOP]
    for _ in range(later): s += ['SL.Until', 'wait .3', STOP]          # a blink lasts .18 s
    s += ['SL.Audit eyenow all', 'SL.Tap H', 'wait .3']
    ex, ey, ez = EYE; fx, fy = at(0, 620); cam = f'{fx:.0f} {fy:.0f} 470 {ex} {ey} {ez} 42'
    ux, uy = at(90, 700); cam2 = f'{ux:.0f} {uy:.0f} 560 {ex} {ey} {ez} 42'
    for n, (x, y) in PLACES.items():
        d = math.hypot(ex - x, ey - y); yaw = math.degrees(math.atan2(ey - y, ex - x)) if d > 50 else 57
        dx, dy = ((ex - x) / d, (ey - y) / d) if d > 50 else (.53, .85); up = 200
        s += [f'SL.Go {x:.0f} {y:.0f} {yaw:.0f}', 'SL.Look ' + cam, 'wait 2', shot(f'{w}_eye_{n}_frontcam'), 'SL.Look ' + cam2, 'wait 1', shot(f'{w}_eye_{n}_sidecam'),
              # over the player's head, along the way he looks: what he sees of the eye
              f'SL.Look {x:.0f} {y:.0f} {up} {ex} {ey + (1 if d < 50 else 0)} {ez} {24 if d > 50 else 50}', 'wait 1', shot(f'{w}_eye_{n}_from_player'),
              f'SL.Look {x - dx * 420 - dy * 160:.0f} {y - dy * 420 + dx * 160:.0f} 260 {ex - (ex - x) * .35:.0f} {ey - (ey - y) * .35:.0f} 430 80', 'wait 1', shot(f'{w}_eye_{n}_wide')]
    for c, (v, cs) in enumerate((('front', cam), ('side', cam2))):  # the player goes once round it, 15 degrees each .25 s (about 7 m/s), 7 m away
        x, y = at(0, 700); s += [f'SL.Go {x:.0f} {y:.0f} 57', 'SL.Look ' + cs, 'wait 1.5']
        for i in range(25):
            x, y = at(i * 15, 700); s += [f'SL.Go {x:.0f} {y:.0f} {math.degrees(math.atan2(ey - y, ex - x)):.0f}', shot(f'{w}_eye_run_{v}_{i:02d}')]
    return s + ['wait .5', 'quit']

def general(w):
    return START + [STOP, 'SL.Go 300 -200 90', 'wait 3', shot(f'{w}_hall_player'), 'SL.Tap H', 'SL.Look -300 -300 330 900 900 150 85', 'wait 2.5', shot(f'{w}_hall'),
        'SL.Look 3650 1960 230 5900 1500 160 85', 'wait 2.5', shot(f'{w}_warehouse'), 'wait .5', 'quit']

def fps(w):
    out = []; SP = dict(startspot='300 -200 90', robots='800 300 60', warehouse='4300 1880 330', eye='163 294 57')
    for res in ((1920, 1080), (2560, 1440)):
        s = ['wait 2', 'SL.Warm 58', 'SL.AutoFix 1', 'SL.Set Luck 0', 'wait 12']; n = f'{w}_fps_{res[1]}'
        for k, v in SP.items(): s += [f'SL.Go {v}', 'wait 3', 'fps start', 'wait 8', f'fps {k}']
        L = run(n, s + ['wait .5', 'quit'], res, limit=180)
        out += [f'{res[0]}x{res[1]} ' + l.split('SL ')[1] for l in L if 'SL Frames' in l or 'SL Quality' in l]
        # the same measurement as tools/fps.sh: start spot, last 2000 of 4000 frames
        T0 = time.time(); run(n + '_csv', ['wait 90', 'quit'], res, extra=('-csvCaptureFrames=4000',), limit=130)
        fs = [f for d in (TEST, CSVTEST) for f in glob.glob(d + '/**/*.csv', recursive=True) if os.path.getmtime(f) > T0]
        for f in fs:
            csv.field_size_limit(10 ** 9); r = list(csv.reader(open(f, encoding='utf-8-sig', errors='replace'))); h = r[0]
            for k in ('FrameTime', 'GameThreadTime', 'RenderThreadTime', 'GPUTime'):
                if k not in h: continue
                v = []
                for x in r[1:]:
                    try: v.append(float(x[h.index(k)]))
                    except (ValueError, IndexError): pass
                late = sorted(v[2000:]) or [0]; out.append(f'{res[0]}x{res[1]} csv {k}: {len(late)} frames, average {sum(late) / len(late):.2f} ms, middle {late[len(late) // 2]:.2f}, slowest 1% {late[int(len(late) * .99)]:.2f}')
    open(f'{OUT}/{w}_fps.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
def bat(w):                                               # no frame-limit switches, as the .bat; only the window is off screen
    L = run(f'{w}_bat', ['wait 8', 't.MaxFPS', 'r.VSync', 'r.VSyncEditor', 'rhi.SyncInterval', 'r.ScreenPercentage', 'fps start', 'wait 8', 'fps likebat', 'SL.Go 4300 1880 330', 'wait 3', 'fps start', 'wait 8', 'fps likebat_warehouse', 'wait .5', 'quit'], limit=90, cap=True)
    for l in L:
        if re.search(r'SL Frames|SL Quality|(MaxFPS|VSync|SyncInterval|ScreenPercentage) *=', l): print(l[:200])

if __name__ == '__main__':
    what, w, *only = sys.argv[1:]
    if what == 'shots':
        only = only or ['general', 'barcode', 'station', 'visual', 'eye']
        if 'general' in only: run(f'{w}_general', general(w), extra=FIX)
        if 'barcode' in only: run(f'{w}_barcode', barcode(w), extra=FIX)
        if 'station' in only: run(f'{w}_station', station(w), extra=FIX)
        if 'visual' in only:
            L = run(f'{w}_visual', visual(w), extra=FIX, limit=700); T = []
            for l in L:
                if 'SL Audit visual' in l: k = l.split('SL Audit ')[1][:8]
                elif 'SL Texts' in l: T.append(k + ': ' + ' | '.join(x for x in l.split(' | ') if x.strip().startswith('Bottle ') or 'Bottle ' in x[:14]))
            open(f'{OUT}/{w}_visual_what.txt', 'w', encoding='utf-8').write('\n'.join(T) + '\n'); print('\n'.join(T))
        if 'eye' in only:
            L = run(f'{w}_eyefind', find_eye(w), extra=FIX, limit=200); k = -1; openAt = []
            for l in L:
                m = re.search(r'SL Audit eye(\d\d)', l); k = int(m[1]) if m else k
                if 'SL Texts' in l and 'Watcher Eye Open' in l: openAt.append(k)
            print('eye open at', openAt); two = [i for i in openAt if i - 1 in openAt and i + 2 in openAt]
            if not two: print('NEVER OPEN LONG ENOUGH'); sys.exit(1)
            L = run(f'{w}_eye', eye(w, two[0], int(os.environ.get('LATER', '0'))), extra=FIX, limit=400); ok = any('SL Texts' in l and 'Watcher Eye Open' in l for l in L); print('open while shooting:', ok)
            if not ok: TROUBLE.append('the eye was shut in the eye pictures')
    elif what == 'fps': fps(w)
    elif what == 'bat': bat(w)
    else: print(__doc__)
    if TROUBLE: print('TROUBLE:', *TROUBLE, sep='\n  '); sys.exit(1)
