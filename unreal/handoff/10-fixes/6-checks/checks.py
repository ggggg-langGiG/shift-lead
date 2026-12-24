"""Regression checks for fixes round 1. See HANDOVER.txt.
  python checks.py run before [names]    plays the check runs on the OLD build      (Unreal; worker 5 only)
  python checks.py run after  [names]    the same runs on the NEW build, plus the eye runs
  python checks.py source [prepared]     only reads code: are the rules and the odds untouched? "prepared" looks at the handoff copies
  python checks.py eval                  prints PASS / FAIL / NOT CHECKED per check with the numbers; exit code 0 only if everything passed
Names: shift minis visual catch fps (both builds), eye eye20 eyerules (new build only).
Every run has -saveddirsuffix=Test (ShiftLeadGame/Saved_Test, thrown away before each run). The owner's ShiftLeadGame/Saved is only read, to prove it did not change."""
import subprocess, sys, os, time, re, shutil, hashlib, json, csv, math, glob
R = os.environ.get('SL_CHECK_ROOT', 'C:/Users/justi/Desktop/Shift Lead Unreal'); H = 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes'
UE = 'C:/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe'; PRJ = R + '/ShiftLeadGame/ShiftLeadGame.uproject'
SAVED = R + '/ShiftLeadGame/Saved'; TEST = R + '/ShiftLeadGame/Saved_Test'; LOGS = R + '/build/logs/fixes1/checks'
BACK = 'C:/Users/justi/Desktop/Shift Lead Unreal/build/backup-before-fixes-1/ShiftLeadGame'; LIVE = R + '/ShiftLeadGame'; SRC = '/Source/ShiftLeadGame/'; DLL = '/Binaries/Win64/UnrealEditor-ShiftLeadGame.dll'
read = lambda p: open(p, encoding='utf-8-sig', errors='replace').read(); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

# ================================================================ the steps
START = ['wait 2', 'SL.Set Luck 0', 'SL.Warm 58', 'SL.Set Luck 0', 'wait 1']; MARK = 'SL.State '
MINIS = ['unload', 'decap', 'leak', 'leaker', 'visual', 'fill', 'reject', 'load', 'dose', 'motor0', 'motor1', 'motor2']
def minis():
    s = START[:]
    for m in MINIS:           # opened and left with Esc; then opened and won with real clicks. SL.Warm 1 refills everything, so nothing else ends the shift meanwhile
        s += ['SL.Warm 1', 'SL.Set T 60', 'SL.Set Luck 0', 'SL.Mini ' + m, 'until Play 5', f'{MARK}{m}:open', 'SL.Right list', 'SL.Tap Escape', 'until Off 5', f'{MARK}{m}:left', 'SL.Right list', 'SL.Mini ' + m, 'until Play 5']
        if m == 'reject': s += ['SL.Tap Enter', 'wait .1', f'{MARK}{m}:early', 'SL.Right list']
        s += ['solve', f'{MARK}{m}:won', 'SL.Right list', 'wait .15', f'SL.Audit {m}_won all', 'until Off 8', f'{MARK}{m}:shut', 'SL.Right list']
    for v in ('1', '1.3', '1.6'): s += [f'{MARK}run{v}:x', 'SL.RunShift ' + v]
    return s + [f'{MARK}end:x', 'wait .5', 'quit']
KEYS = ('One', 'Two', 'Three'); ROUNDS = [k % 8 for k in range(24)]        # which bottles are marked: bit 0 = bottle 1 ...
def visual():
    s = START[:]
    for i, m in enumerate(ROUNDS):
        s += ['SL.Warm 1', 'SL.Set T 60', 'SL.Set Luck 0', 'SL.Mini visual', 'until Play 5'] + [f'SL.Tap {KEYS[b]}' for b in range(3) if m >> b & 1]
        s += ['wait .1', f'SL.Audit v{i:02d}pre all', 'SL.Tap Enter', 'until Result 3', 'wait .15', f'SL.Audit v{i:02d}post all', 'until Off 5']
    return s + ['wait .5', 'quit']
HOP = ['SL.Go -1200 300 270', 'wait .4']
def catch():                  # hops the belt every 5 s of the shift, eye open or not (its own times), until fired or nearly over
    s = ['wait 2', 'SL.Set Luck 0', 'SL.Warm 3']
    for i in range(44): s += ['SL.Warm 4', 'SL.Set Luck 0'] + HOP + [f'{MARK}c{i:02d}a', f'SL.Audit c{i:02d}a all', 'SL.Hop', 'wait .75', f'{MARK}c{i:02d}b', f'SL.Audit c{i:02d}b all']
    return s + ['quit']
def eyerules():               # the eye held shut or open: hop, and a machine left down for 60 s (the limit is 45)
    hop = lambda n: HOP + [f'{MARK}{n}:a', 'SL.Hop', 'wait .75', f'{MARK}{n}:b']
    return ['wait 2', 'SL.Set Luck 0', 'SL.Warm 3', 'SL.Eye 0', 'wait 1'] + hop('hopshut') + ['SL.Eye 1', 'wait 1'] + hop('hopopen') + [
        'SL.Warm 32', 'SL.Eye 0', 'wait 1', f'{MARK}downshut:a', 'SL.Fault 1', 'SL.Until 999 1', 'SL.Until', 'wait .3', 'SL.Machines down', f'{MARK}downshut:b',
        'SL.Eye 1', f'{MARK}downopen:a', 'wait 1.5', f'{MARK}downopen:b', 'quit']
EYE = (800, 1300); SPOTS = dict(front=(465, 771), right=(166, 1701), left=(1434, 899), behind=(1135, 1829), beneath=(800, 1301), farbehind=(1300, 2090))
def eye(fps=60):
    s = ['wait 2', 'SL.AutoFix 1', 'SL.Set Luck 0', 'SL.Eye 1', 'wait 1']
    for n, (x, y) in SPOTS.items(): s += [f'SL.Go {x} {y} 0', 'SL.Eye 1', 'wait 3.5', f'{MARK}at:{n}', 'SL.Eye']
    def trace(n, pts): return [f'SL.Go {pts[0][0]:.1f} {pts[0][1]:.1f} 0', 'SL.Eye 1', 'wait 3', f'{MARK}trace:{n}'] + [c for x, y in pts for c in (f'SL.Go {x:.1f} {y:.1f} 0', 'SL.Eye', 'wait .001')]
    k = lambda secs: range(int(secs * fps))      # one SL.Go and one SL.Eye every frame
    s += trace('circle', [(800 + 600 * math.cos(1.0833 * i / fps), 1300 + 600 * math.sin(1.0833 * i / fps)) for i in k(5.8)])     # once round, 6 m away, walking speed
    s += trace('under', [(-700 + 1040 * i / fps, 1305) for i in k(2.8)]) + trace('underback', [(800, 2700 - 650 * i / fps) for i in k(4)])   # sprinting and walking right through under it
    return s + [f'{MARK}trace:end', 'SL.Eye 0', 'wait 4', f'{MARK}at:shut', 'SL.Eye', 'wait .3', 'quit']
def shift(): return ['wait 3', 'SL.Click Start Game', 'wait .5', 'work 268', 'until report 60', 'wait .7', 'SL.Info report', 'SL.Audit report', 'wait .5', 'quit']
def fps():
    s = ['wait 2', 'SL.Warm 58', 'SL.AutoFix 1', 'SL.Set Luck 0', 'wait 10']      # SL.Warm switches AutoFix off again, so in this order
    for n, w in dict(spot='300 -200 90', eye='163 294 57', warehouse='4300 1880 330').items(): s += ['SL.Go ' + w, 'wait 3', 'fps start', 'wait 7', 'fps ' + n]
    return s + ['SL.Mini visual', 'until Play 5', 'wait 1', 'fps start', 'wait 6', 'fps visual', 'SL.Tap Escape', 'until Off 5', 'wait .3', 'quit']
SMALL = (1280, 720); FIX = lambda f: ('-UseFixedTimeStep', f'-FPS={f}', '-FixedSeed')
#            steps, picture, extra flags, start by itself, most seconds
RUNS = dict(shift=(shift, SMALL, FIX(60), False, 420), minis=(minis, SMALL, FIX(60), True, 300), visual=(visual, SMALL, FIX(60), True, 240), catch=(catch, SMALL, FIX(60), True, 240),
            fps=(fps, (2560, 1440), ('-novsync',), True, 200), eye=(lambda: eye(60), SMALL, FIX(60), True, 240), eye20=(lambda: eye(20), SMALL, FIX(20), True, 240), eyerules=(eyerules, SMALL, FIX(60), True, 200))
BOTH = ['shift', 'minis', 'visual', 'catch', 'fps']; NEWONLY = ['eye', 'eye20', 'eyerules']

# ================================================================ playing them
def editors():
    t = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return {int(r[1]): r[0] for r in csv.reader(t.splitlines()) if len(r) > 1 and r[0].lower().startswith('unrealeditor')}
def prints():
    o = {}
    for a, _, fs in os.walk(SAVED):
        for f in fs:
            p = os.path.join(a, f)
            try: o[os.path.relpath(p, SAVED)] = sha(p)
            except OSError: o[os.path.relpath(p, SAVED)] = 'locked'
    return o
def play(w, name):
    make, res, extra, auto, limit = RUNS[name]; e = editors()
    if e: print('NOT STARTED: an Unreal is open already (perhaps the owner is playing):', e); sys.exit(9)
    assert TEST.endswith('/Saved_Test')
    for _ in range(5):
        if os.path.exists(TEST): shutil.rmtree(TEST, ignore_errors=True); time.sleep(1)
    if os.path.exists(TEST): print('NOT STARTED: cannot clear', TEST); sys.exit(8)
    base = f'{LOGS}/{w}_{name}'; open(base + '.txt', 'w', newline='\n').write('\n'.join(make()) + '\n'); log = base + '.log'
    for f in (log, base + '.json'):
        if os.path.exists(f): os.remove(f)
    a = [UE, PRJ, '/Game/ShiftLead/Lvl_Plant', '-game', '-windowed', f'-ResX={res[0]}', f'-ResY={res[1]}', '-RenderOffscreen', '-nosound', '-unattended', '-saveddirsuffix=Test', *(['-SLAutoStart'] if auto else []), *extra]
    line = subprocess.list2cmdline(a) + f' -ExecCmds="t.MaxFPS 0, r.VSync 0, SL.Play {base}.txt" -abslog="{log}"'; assert '-saveddirsuffix=Test' in line
    before = prints(); t = time.time(); p = subprocess.Popen(line, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); why = 'finished'
    while p.poll() is None:
        time.sleep(1.5); others = {k: v for k, v in editors().items() if k != p.pid}
        if others: p.terminate(); why = f'STOPPED, somebody opened {others}'; break          # only ever our own process
        if time.time() - t > limit: p.terminate(); why = f'STOPPED after {limit} s'; break
    p.wait(); time.sleep(1); after = prints(); ch = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    j = dict(why=why, code=p.returncode, seconds=round(time.time() - t), saved_changed=ch, test_save=os.path.isdir(TEST), dll=sha(LIVE + DLL)); json.dump(j, open(base + '.json', 'w'), indent=1); print(w, name, j, flush=True)
    if ch and not why.startswith('STOPPED, some'): print('THE OWNER\'S Saved FOLDER CHANGED during this run. Nothing more is started. Tell the shift boss.'); sys.exit(7)
    if why != 'finished': sys.exit(6)
def run(w, names):
    os.makedirs(LOGS, exist_ok=True); old = sha(LIVE + DLL) == sha(BACK + DLL)
    if w == 'before' and not old: sys.exit('NOT STARTED: the game\'s DLL is not the one from before the fixes, so this would be no baseline')
    if w == 'after' and old: sys.exit('NOT STARTED: the game\'s DLL is still the old one: build first')
    for n in names or (BOTH if w == 'before' else BOTH + NEWONLY):
        if w == 'before' and n in NEWONLY: print(n, 'needs SL.Eye, which the old build does not have: skipped'); continue
        play(w, n)

# ================================================================ judging
OUT = []
def say(state, name, why): OUT.append(state); print(f'{state:11s} {name}: {why}')
def judge(name, bad, good): say('FAIL' if bad else 'PASS', name, ('; '.join(bad[:8]) + (f' ... and {len(bad) - 8} more' if len(bad) > 8 else '') + ' | ' if bad else '') + good)
def log(w, name):
    p = f'{LOGS}/{w}_{name}.log'
    if not os.path.exists(p): return None
    return [re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l) for l in read(p).splitlines()]
def SL(L): return [l.split('LogTemp: Display: SL ', 1)[1] for l in L if l.startswith('LogTemp: Display: SL ')]
def parts(L, rx):             # cuts the lines at the SL.State markers: [(name, stage, state line, lines after it)]
    o = []
    for l in SL(L):
        m = re.match(r'State (\S+) \|', l)
        if m: o.append((m[1], l, []))
        elif o: o[-1][2].append(l)
    return [x for x in o if re.match(rx, x[0])]
def need(w, n, check):        # a missing log is never a pass
    L = log(w, n)
    if L is None: say('NOT CHECKED', check, f'no log of "{w} {n}"')
    return L
num = lambda rx, s: (lambda m: float(m[1]) if m else None)(re.search(rx, s))

def c_runs():
    for w, ns in (('before', BOTH), ('after', BOTH + NEWONLY)):
        bad = []; sec = []
        for n in ns:
            p = f'{LOGS}/{w}_{n}.json'
            if not os.path.exists(p): bad.append(f'{n} not run'); continue
            j = json.load(open(p)); L = log(w, n) or []; sec.append(f"{n} {j['seconds']} s")
            if j['why'] != 'finished' or j['code']: bad.append(f"{n} {j['why']}, code {j['code']}")
            if j['saved_changed']: bad.append(f"{n}: OWNER'S Saved CHANGED {j['saved_changed'][:3]}")
            if not j['test_save']: bad.append(f'{n}: no Saved_Test folder was made')
            if 'play done' not in SL(L): bad.append(f'{n}: the steps did not reach their end')
            if (j['dll'] == sha(BACK + DLL)) != (w == 'before'): bad.append(f'{n}: played on the wrong build')
            odd = [l for l in SL(L) if re.search(r'NEVER CAME|TOOK TOO LONG|CANNOT BE CLICKED|No Button Says|No Such|STUCK|No File', l)]
            if odd: bad.append(f'{n}: {len(odd)} x step went wrong, first "{odd[0][:90]}"')
        judge(f'runs ended well, owner\'s Saved untouched ({w})', bad, ', '.join(sec))
def c_build():
    fs = sorted(glob.glob(R + '/build/logs/fixes1/build_after*.log'))
    if not fs: return say('NOT CHECKED', 'clean compile', 'no build/logs/fixes1/build_after*.log')
    T = '\n'.join(read(f) for f in fs); last = read(fs[-1]); bad = []; L = [l.strip() for l in T.splitlines()]
    if 'Result: Succeeded' not in last: bad.append('last build did not say "Result: Succeeded"')
    for f in ('SLShift.cpp', 'SLMini.cpp'):
        if not re.search(r'Compile \[x64\] ' + re.escape(f), T): bad.append(f + ' was not compiled in these logs')
    err = [l for l in L if re.search(r'\b(fatal )?error( [A-Z]+\d+)?:', l, re.I)]; war = [l for l in L if re.search(r'\bwarning( [A-Z]+\d+)?:', l, re.I) and "Plugin 'Fab' does not list plugin 'ToolsetRegistry'" not in l]
    judge('clean compile', bad + [l[:160] for l in err + war], f'{len(fs)} logs, {len(err)} errors, {len(war)} new warnings (the known Fab plugin one left out)')
def c_imports():
    for n, want, name in (('tags', r'PROBLEMS 0\b', 'barcode import'), ('free_eye_head', r'EYE DONE saved True', 'eye ring freed in the map')):
        p = f'{R}/build/logs/{n}.log'
        if not os.path.exists(p): say('NOT CHECKED', name, f'no build/logs/{n}.log'); continue
        L = [l.split('LogPython: ', 1)[1] for l in read(p).splitlines() if 'LogPython: ' in l]; bad = [l[:160] for l in L if re.search(r'Traceback|FAILED|^Error', l)]
        if not any(re.search(want, l) for l in L): bad.insert(0, f'no "{want}" in the log'.replace(r'\b', ''))
        judge(name, bad, next((l[:200] for l in L if re.search(want, l)), ''))
def info(L):
    l = next((x for x in SL(L) if x.startswith('Info report |')), ''); g = lambda k: num(rf'\b{k} (-?[\d.]+)', l)
    return dict(T=g('T'), racked=g('racked'), defects=g('defects'), rejected=g('rejected'), wrong=g('wrong'), quota=g('quota'), title=(re.search(r'title "([^"]*)"', l) or ['', ''])[1], grade=(re.search(r'grade (\S)', l) or ['', ''])[1], jobs=num(r'Work done: (\d+) jobs', '\n'.join(SL(L))), audit=next((x for x in SL(L) if x.startswith('Audit report:')), ''))
def c_shift():
    A = need('after', 'shift', 'full shift'); B = log('before', 'shift')
    if A is None: return
    a = info(A); bad = []
    if a['racked'] is None: return judge('full shift', ['no report line: the shift did not end'], '')
    if a['title'] != 'Shift Complete': bad.append(f"ended as \"{a['title']}\"")
    if a['T'] < 269.9: bad.append(f"ended at {a['T']} s")
    if a['racked'] < 240: bad.append(f"racked {a['racked']:.0f}, under 240")
    if a['defects'] > 5: bad.append(f"{a['defects']:.0f} defects")
    if a['wrong']: bad.append(f"{a['wrong']:.0f} good bottles pulled")
    if not a['jobs']: bad.append('no job was done by hand')
    if not a['audit'].endswith('all fine'): bad.append('report card: ' + a['audit'][:120])
    if B is None: return say('NOT CHECKED', 'full shift', f'no baseline; new build alone: {a}')
    b = info(B)
    if b['racked'] is None: return say('NOT CHECKED', 'full shift', 'the baseline shift has no report line')
    if abs(a['racked'] - b['racked']) > 55: bad.append(f"racked {a['racked'] - b['racked']:+.0f} against the baseline")      # nine earlier shifts by hand lay between 286 and 337
    f = lambda d: f"racked {d['racked']:.0f}/{d['quota']:.0f}, defects {d['defects']:.0f}, rejected {d['rejected']:.0f}, grade {d['grade']}, jobs {d['jobs']}"
    judge('full shift', bad, f'new {f(a)} | old {f(b)}')
def shifts(L):
    o = {}
    for n, _, ls in parts(L, r'run'):
        g = lambda k: next((num(r': \$?(-?\d+)', x) for x in ls if x.startswith(k + ':')), None); o[n[3:].split(':')[0]] = (g('Good Bottles Racked'), g('Defects Shipped'), g('Write-Ups'))
    return o
def c_auto():
    A = need('after', 'minis', 'three shifts run by the rules alone'); B = log('before', 'minis')
    if A is None: return
    if B is None: return say('NOT CHECKED', 'three shifts run by the rules alone', 'no baseline')
    a, b = shifts(A), shifts(B); bad = []
    for v in ('1', '1.3', '1.6'):
        x, y = a.get(v), b.get(v)
        if not x or not y or None in x + y: bad.append(f'speed {v}: numbers missing'); continue
        if abs(x[0] - y[0]) > 20 or x[1] > y[1] + 3 or x[2]: bad.append(f'speed {v} differs')
    judge('three shifts run by the rules alone', bad, f'(racked, defects, write-ups) by speed: new {a} | old {b}')
WIN = dict(unload='Unload Robot Restarted', decap='Caps Pulled', leak='Slots Clear', leaker='Leaker Pulled. Leak Tester Restarted', visual='Good Call! Line Released', fill='Slots Clear', reject='Reject Lane Cleared', load='Load Robot Restarted', dose='Washer Dosed', motor0='Motor Running Again', motor1='Motor Running Again', motor2='Motor Running Again')
def texts(L, name):
    ls = SL(L); k = next((i for i, l in enumerate(ls) if l.startswith(f'Audit {name}:')), None)
    return [x.strip() for x in ls[k + 1].split(' | ')[1:]] if k is not None and k + 1 < len(ls) and ls[k + 1].startswith('Texts') else None
def c_minis(w='after'):
    L = need(w, 'minis', f'every close-up opens, can be left, can be won ({w})')
    if L is None: return
    P = {n: ls for n, _, ls in parts(L, r'\w+:\w+$')}; first = lambda k: next((x for x in P.get(k, []) if x.startswith('Mini ') and not x.startswith(('Mini Clicked', 'Mini Enter'))), ''); bad = []; ok = 0
    for m in MINIS:
        was = len(bad)
        if not first(m + ':open').startswith('Mini Play'): bad.append(f'{m} did not open ("{first(m + ":open")[:50]}")')
        if first(m + ':left') != 'Mini Off': bad.append(f'{m} did not close with Esc')
        if not first(m + ':won').startswith('Mini Result "' + WIN[m]): bad.append(f'{m} not won ("{first(m + ":won")[:70]}")')
        if first(m + ':shut') != 'Mini Off': bad.append(f'{m} did not close after the result')
        ok += len(bad) == was
    judge(f'every close-up opens, can be left, can be won ({w})', bad, f'{ok} of {len(MINIS)} fine')
    if w == 'after':
        e = first('reject:early'); t = texts(L, 'reject_won') or []; c = next((x for x in t if 'Capped' in x and 'Pushed' in x.title()), ''); bad = []
        if not (e.startswith('Mini Play') and 'cap them all first' in e.lower()): bad.append(f'Enter before capping was not refused ("{e[:80]}")')
        if not first('reject:won').startswith('Mini Result "Reject Lane Cleared'): bad.append('not won')
        if not re.search(r'capped [1-9]\d* bottle', c, re.I): bad.append('no "Capped N Bottles" line')
        judge('kickout (reject lane) still works', bad, f'Enter too early refused: {"cap them all first" in e.lower()}; result line "{c}"')
def rounds(L):
    o = []
    for i, m in enumerate(ROUNDS):
        pre, post = texts(L, f'v{i:02d}pre'), texts(L, f'v{i:02d}post')
        o.append((i, m, pre, post, {int(q[1]): x for x in post or [] if (q := re.search(r'\bBottle (\d)( Was|:| Had)', x, re.I)) and x[0] in '+xX'}))
    return o
TRASH = r'It Had Trash Inside|Had Trash Inside|A Sticker On The Side'; SMELL = 'Vapor Coming Out The Top'
def c_visual(w='after'):
    L = need(w, 'visual', f'visual inspection judged right ({w})')
    if L is None: return
    bad = []; won = lost = clean3 = lines = 0; kinds = []; cases = set()
    for i, m, pre, post, B in rounds(L):            # SL.Mini visual: bottle 1 is always dirty, 2 always smells, 3 (if there) is always clean
        if not pre or not post or not {1, 2} <= set(B): bad.append(f'round {i}: no result to read'); continue
        right = True
        for b, x in B.items():
            pulled = bool(m >> (b - 1) & 1); is_bad = b < 3; ok = pulled == is_bad; right &= ok; lines += 1; clean3 += b == 3; cases.add((b, pulled))
            lab = f'Bottle {b}: ' + ('Pull' if pulled else 'Pass')
            if lab not in pre: bad.append(f'round {i}: button did not say "{lab}"')
            want = (rf'Bottle {b}: Pulled\. It Had ' if ok else rf'Bottle {b} Had .*It Went Down The Line') if is_bad else (rf'Bottle {b} Was Clean\. A Good Bottle Wasted' if pulled else rf'Bottle {b} Was Clean\. Passed')
            if is_bad and not ok: want = rf'Bottle {b} Had .*It Went Down The Line'
            if not re.search(want, x, re.I) or (x[0] == '+') != ok or (is_bad and not re.search(TRASH if b == 1 else SMELL, x, re.I)): bad.append(f'round {i}, marked {m:03b}: "{x[:80]}"')
            if b == 1: kinds.append((re.search(r'\((.*?)\)', x) or ['', 'Sticker'])[1] if 'Trash' in x.title() else 'Sticker')
        t = 'Good Call! Line Released.' if right else 'Line Released, With Mistakes'; won += right; lost += not right
        if t not in post: bad.append(f'round {i}, marked {m:03b}: title is not "{t}"')
    if not won: bad.append('never won')
    if not lost: bad.append('never lost')
    if len(cases) < 6: bad.append(f'only {len(cases)} of 6 cases seen (bad/smelly/clean bottle, marked or not)')
    judge(f'visual inspection judged right ({w})', bad, f'{len(ROUNDS)} rounds, {won} won, {lost} lost, {lines} bottles, clean third bottle in {clean3}; bottle 1 had: ' + ', '.join(f'{k} {kinds.count(k)}' for k in sorted(set(kinds))))
    return kinds
def c_catch(w):
    L = need(w, 'catch', f'eye catches hops only when open ({w})')
    if L is None: return
    S = {n: l for n, l, _ in parts(L, r'c\d\d[ab]$')}; hops = {}; cur = None
    for l in SL(L):
        m = re.match(r'State c(\d\d)a', l); cur = m[1] if m else cur
        if l.startswith('Hop:') and cur: hops[cur] = 'Yes' in l
    T = lambda s: num(r' T ([\d.]+) ', s); W = lambda s: num(r'write-ups (\d+)', s); bad = []; caught = missed = shut = grace = skip = 0; last = -99.; late = []
    for i in range(44):
        k = f'{i:02d}'; a, b = S.get(f'c{k}a'), S.get(f'c{k}b')
        if not a or not b or 'running 1' not in a: break
        ta, tb = texts(L, f'c{k}a') or [], texts(L, f'c{k}b') or []; o1, o2 = 'Watcher Eye Open' in ta, 'Watcher Eye Open' in tb; got = W(b) > W(a); fired = 'running 0' in b
        if fired: caught += 1; ok = o1 and T(a) - last > 28; bad += [] if ok else [f'hop {k}: fired with the eye {"open" if o1 else "shut"}']; break      # the report page hides the eye's text
        if not hops.get(k): skip += 1; continue
        gap = T(a) - last
        if o1 != o2 or 28 <= gap <= 31.5: skip += 1
        elif not o1: shut += 1; bad += [f'hop {k}: written up with the eye shut'] if got else []
        elif gap < 28: grace += 1; bad += [f'hop {k}: written up twice within 30 s'] if got else []
        elif got: caught += 1
        else: missed += 1; late.append(f'hop {k}: eye open, not written up')
        if got: last = T(a)
    if missed > 1: bad += late                  # one may be a blink (the eye does not see for .18 s every 2 to 6 s): allowed, and shown in the numbers
    if caught < 1: bad.append('not one hop was caught')
    if shut < 3: bad.append(f'only {shut} hops with the eye shut: too few to judge')
    judge(f'eye catches hops only when open ({w})', bad, f'eye open: {caught} caught, {missed} missed; within 30 s of a write-up: {grace} let go; eye shut: {shut} let go; {skip} not counted')
def c_eyerules():
    L = need('after', 'eyerules', 'eye held open or shut')
    if L is None: return
    S = {n: l for n, l, _ in parts(L, r'\w+:[ab]$')}; W = lambda k: num(r'write-ups (\d+)', S.get(k, '')); bad = []; got = {}
    for n, want in dict(hopshut=0, hopopen=1, downshut=0, downopen=1).items():
        a, b = W(n + ':a'), W(n + ':b'); got[n] = None if a is None or b is None else int(b - a)
        if got[n] != want: bad.append(f'{n}: {got[n]} write-ups, should be {want}')
    if sum(l == 'Hop: Yes' for l in SL(L)) != 2: bad.append('a hop did not happen')
    if not any(l.startswith('Machines down') and 'Decapper' in l for l in SL(L)): bad.append('the decapper was not down')
    judge('eye held open or shut (belt hop, machine down 60 s)', bad, f'write-ups {got}')
ERX = re.compile(r"Eye open (\d) lids ([\d.]+) ring (moves|FIXED IN THE MAP) \| eyeball off the lead ([\d.]+) deg, off the head's front ([\d.]+) \(most (\d+)\) \| head tipped (-?[\d.]+), hinge off level (-?[\d.]+)")
def c_eye(n, fps):
    L = need('after', n, f'eye follows, {fps} frames a second')
    if L is None: return
    bad = []; at = []
    P = parts(L, r'(at|trace):\w+$'); E = lambda ls: [(int(m[1]), float(m[2]), m[3], *(float(m[k]) for k in (4, 5, 7, 8))) for l in ls if (m := ERX.match(l))]; seen = {q[0].split(':')[1]: E(q[2]) for q in P}
    for s in SPOTS:
        e = (seen.get(s) or [None])[0]
        if not e: bad.append(f'{s}: no SL.Eye line'); continue
        at.append(f'{s} {e[3]}/{e[4]}/{e[5]}')
        if e[2] != 'moves': bad.append(f'{s}: ring {e[2]}')
        if not e[0] or e[1] < .9: bad.append(f'{s}: eye not open')
        if e[3] > .5 or e[4] > 28.6 or e[5] < 29.9 or abs(e[6]) > 1.5: bad.append(f'{s}: off lead {e[3]}, off head {e[4]}, tipped {e[5]}, hinge {e[6]}')
    f = 60 / fps; TIP, HINGE, OFF = 3.6 * f, 6 * f, 13 * f ** .8; jump = []
    for t in ('circle', 'under', 'underback'):
        want = int(dict(circle=5.8, under=2.8, underback=4)[t] * fps); q = (seen.get(t) or [])[:want]      # the lines after these belong to the walk to the next place
        if len(q) < want * .95: bad.append(f'{t}: {len(q)} frames read, {want:.0f} played'); continue
        d = lambda k: max(abs(x[k] - y[k]) for x, y in zip(q, q[1:])); a = [round(d(k), 1) for k in (3, 4, 5, 6)]; top = max(x[4] for x in q); low = min(x[5] for x in q); far = max(x[3] for x in q)
        jump.append(f'{t} {len(q)} frames, most in one frame: off lead {a[0]}, off head {a[1]}, tip {a[2]}, hinge {a[3]}; eyeball at most {top} off the head, {far} off the lead; least tip {low}')
        if a[0] > OFF or a[1] > OFF or a[2] > TIP or a[3] > HINGE: bad.append(f'{t}: a jump (allowed {OFF:.0f}/{OFF:.0f}/{TIP:.1f}/{HINGE:.0f})')
        if top > 38.1: bad.append(f'{t}: eyeball {top} off the head, over 38')
        if low < 29.9: bad.append(f'{t}: head tipped only {low}')
        if far > 35: bad.append(f'{t}: eyeball {far} behind the lead')
    e = (seen.get('shut') or [None])[0]
    if not e or e[0] or e[1] > .05: bad.append(f'the eye did not shut: {e}')
    judge(f'eye follows, {fps} frames a second', bad, 'standing (off lead/off head/tipped): ' + ', '.join(at) + ' | ' + ' | '.join(jump))
def tidy(l): return re.sub(r'0x[0-9a-fA-F]+|\d+', '#', re.sub(r'[A-Z]:[/\\][^\s\'"]*', '<path>', l)).strip()[:260]
def trouble(L):
    o = {}
    for l in L:
        if re.match(r'\w+: (Warning|Error|Fatal)\b(?! (test|with))', l) or re.search(r'Fatal error|Assertion failed|Ensure condition|Unhandled Exception', l): k = tidy(l); o[k] = o.get(k, 0) + 1
    return o
def c_log():
    B, A = {}, {}; miss = []
    for n in BOTH + NEWONLY:
        for w, D in (('before', B), ('after', A)):
            L = log(w, n)
            if L is None: miss += [] if w == 'before' and n in NEWONLY else [f'{w} {n}']; continue
            for k, c in trouble(L).items(): D[k] = max(D.get(k, 0), c)        # the most in any one run
    if not A or not B: return say('NOT CHECKED', 'no new errors or warnings in the game log', 'missing: ' + ', '.join(miss))
    old = set()                                       # warnings (never errors) the old build also gave in its earlier test runs, 22 to 24 Dec
    for p in glob.glob('C:/Users/justi/Desktop/Shift Lead Unreal/build/logs/window*.log'):
        if os.path.getmtime(p) < 1798131600: old |= {k for k in trouble([re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l) for l in read(p).splitlines()]) if re.match(r'\w+: Warning', k)}    # before 24 Dec 12:00
    new = [k for k in A if k not in B]; known = [k for k in new if k in old]; bad = [f'NEW x{A[k]}: {k[:170]}' for k in new if k not in old]
    bad += [f'far more often ({B[k]} -> {A[k]}): {k[:120]}' for k in A if k in B and A[k] > 5 * B[k] and A[k] > B[k] + 20]
    if miss: bad.append('logs missing: ' + ', '.join(miss))
    judge('no new errors or warnings in the game log', bad, f'{len(B)} kinds before, {len(A)} after; accepted because earlier test runs of the old build had them too: {[k[:90] for k in known] or "none"}')
def c_fps():
    A, B = need('after', 'fps', 'frame times'), log('before', 'fps')
    if A is None: return
    if B is None: return say('NOT CHECKED', 'frame times', 'no baseline')
    g = lambda L: {m[1]: (float(m[2]), float(m[3])) for l in SL(L) if (m := re.match(r'Frames (\w+): \d+, average ([\d.]+) ms, middle [\d.]+, slowest 1% ([\d.]+)', l))}; a, b = g(A), g(B); bad = []
    for s in ('spot', 'eye', 'warehouse', 'visual'):
        if s not in a or s not in b: bad.append(f'{s}: not measured'); continue
        if a[s][0] > b[s][0] + 1: bad.append(f'{s}: {a[s][0] - b[s][0]:+.2f} ms on average')
        if a[s][1] > b[s][1] + 3: bad.append(f'{s}: slowest 1% {a[s][1] - b[s][1]:+.2f} ms')
    q = [next((l for l in SL(L)[::-1] if l.startswith('Quality:')), 'Quality: ?') for L in (B, A)]
    if q[0] != q[1]: bad.append(f'picture quality differs: {q}')
    judge('frame times (2560x1440, ms: average, slowest 1%)', bad, ' | '.join(f'{s} {b.get(s)} -> {a.get(s)}' for s in a))

# ================================================================ the code itself
def block(T, head):           # from this text to the end of the { } after it
    i = T.index(head); assert T.count(head) == 1, head; k = T.index('{', i); d = 0
    for j in range(k, len(T)):
        d += (T[j] == '{') - (T[j] == '}')
        if not d: return T[i:j + 1]
RULES = ['static float EyeGap()', 'bool EyeSees() const', 'bool AddWriteUp(', 'void Watch(FSLState& S, float Dt)', 'void Fault(FSLState& S, ESLStation St, bool bHard)', 'virtual void Step(FSLState& S, float Dt) override', 'virtual void ResetShift(FSLState& S) override', 'void Notice(FSLState& S)', 'void EndShift(FSLState& S)',
         'void WriteSave()', 'virtual void Begin(UWorld& W) override', 'void AutoFix(FSLState& S)', 'bool DoChaos(', 'static void Money(FSLResults& R)', 'void SLShift::HoppedBelt(const UObject* W)', 'void SLShift::WriteUp(', 'void SLShift::SetSettings(']
def c_source(prepared=False):
    new = (lambda f: H + {'SLShift.cpp': '/3-eye/', 'SLMini.cpp': '/2-visual/'}[f] + f) if prepared else (lambda f: LIVE + SRC + f); get = lambda p: read(p).replace('\r\n', '\n')
    a, b = get(new('SLShift.cpp')), get(BACK + SRC + 'SLShift.cpp'); bad = []
    if a == b: bad.append('SLShift.cpp is still the old file')
    for h in RULES:
        try: same = block(a, h) == block(b, h)
        except (ValueError, AssertionError): same = False
        if not same: bad.append('changed: ' + h)
    judge('eye, write-up, fault and saving rules: code unchanged', bad, f'{len(RULES)} functions of SLShift.cpp compared with the backup')
    a, b = get(new('SLMini.cpp')), get(BACK + SRC + 'SLMini.cpp'); bad = []; x = a
    if a == b: bad.append('SLMini.cpp is still the old file')
    if a.count('int32 GVisualShow = -1;') != 1: bad.append('GVisualShow does not start at -1')
    if re.search(r'GVisualShow\s*(=(?!=)|\+\+|--)', a.replace('int32 GVisualShow = -1;', '')): bad.append('something sets GVisualShow')
    x = re.sub(r'GVisualShow >= 0 \? [^:;]+ : ', '', x)                    # what is left when it is -1
    x = re.sub(r"// The lit wall behind the bottles\..*?#endif\n\n", '', x, flags=re.S).replace(' FMat* Lit = nullptr; FString Wall;', '')
    x = x.replace('		if (Wall != GVisualWall) { Wall = GVisualWall; G.Glow(Lit, Hex(*Wall)); }\n', '').replace('FMat* Fr = G.Solid(TEXT("ffc21a"), .5f); Wall = GVisualWall; Lit = G.Lamp(*Wall);', 'FMat *Fr = G.Solid(TEXT("ffc21a"), .5f), *Lit = G.Lamp(TEXT("aab4be"));')
    if x != b and a != b:
        d = [(p, q) for p, q in zip(x.split('\n'), b.split('\n')) if p != q]; bad.append(f'other changes too, first: "{(d or [("?", "")])[0][0].strip()[:120]}"')
    judge('visual inspection: odds and judging unchanged with SL.VisualShow at its default', bad, 'SLMini.cpp without the wall colour and the test command is the backup, letter for letter' if not bad else '')
def evaluate():
    c_source(); c_build(); c_imports(); c_runs(); c_shift(); c_auto(); c_minis('before'); c_minis('after'); c_visual('before'); c_visual('after')
    c_catch('before'); c_catch('after'); c_eyerules(); c_eye('eye', 60); c_eye('eye20', 20); c_log(); c_fps()
    print(f'\n{OUT.count("PASS")} PASS, {OUT.count("FAIL")} FAIL, {OUT.count("NOT CHECKED")} NOT CHECKED'); return OUT.count('PASS') == len(OUT)
if __name__ == '__main__':
    what, *rest = sys.argv[1:] or ['help']
    if what == 'run' and rest and rest[0] in ('before', 'after') and not set(rest[1:]) - set(RUNS): run(rest[0], rest[1:])
    elif what == 'eval': sys.exit(not evaluate())
    elif what == 'source': c_source('prepared' in rest); sys.exit('FAIL' in OUT)
    else: print(__doc__); sys.exit(2)
