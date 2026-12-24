"""Does checks.py eval really fail? Makes a set of logs that should pass, then spoils one thing at a time and looks whether the right check says FAIL.
The shift log is the real baseline (build/logs/fixes1/checks/before_shift.log). The rest is written here in the game's own log format, the eye's angles by worker 3's copy of the C++ (watcher_aim.py). No Unreal."""
import os, sys, re, json, math, shutil, subprocess, tempfile, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = tempfile.mkdtemp(prefix='slchecks_').replace('\\', '/'); os.environ['SL_CHECK_ROOT'] = ROOT; sys.dont_write_bytecode = True
sys.path[:0] = [HERE, HERE + '/../3-eye']; import checks as C, watcher_aim as W
REAL = 'C:/Users/justi/Desktop/Shift Lead Unreal'; os.makedirs(C.LOGS); os.makedirs(ROOT + '/ShiftLeadGame' + C.SRC); os.makedirs(os.path.dirname(C.LIVE + C.DLL))
for f, d in (('SLShift.cpp', '3-eye'), ('SLMini.cpp', '2-visual')): shutil.copy(f'{C.H}/{d}/{f}', C.LIVE + C.SRC + f)
open(C.LIVE + C.DLL, 'wb').write(b'new build'); NEW, OLD = C.sha(C.LIVE + C.DLL), C.sha(C.BACK + C.DLL)
pre = lambda l: f'[2026.12.24-17.00.00:000][  1]LogTemp: Display: SL {l}'; BASE = ['[2026.12.24-17.00.00:000][  0]LogShiftLead: Warning: People: No Clip A_Crew_Jump']
state = lambda n, run=1, T=60., wu=0: f'State {n} | SLLead at 1 2 feet 0.0 speed 0 yaw 0.0 pitch 0.0 hop 0 | camera 0 0 0, 300 away, fov 90.0, first 0 | running {run} T {T:.2f} 8:00 PM racked 9/185 morale 80 write-ups {wu} boxes 4 carrying 0 hopper 90 decapper 0 | ""'
def g_minis():
    o = []
    for m in C.MINIS:
        o += [state(m + ':open'), 'Mini Play "x" "" 0 0.37,0.42 (194)', state(m + ':left'), 'Mini Off']
        if m == 'reject': o += [state('reject:early'), 'Mini Play "Reject Lane" "Cap Them All First." 0! 0.25,0.42 (132)']
        o += ['Mini Clicked 0 at 0.34 0.49, 329 spots | Play "x" ""', state(m + ':won'), f'Mini Result "{C.WIN[m]}." ""', f'Audit {m}_won: 9 texts (0 behind a page), all fine', 'Texts | Quota | 9 / 185 | +  Capped 6 Bottles And Pushed Them Back Onto The Line.', state(m + ':shut'), 'Mini Off']
    for v, k in (('1', 320), ('1.3', 390), ('1.6', 460)): o += [state(f'run{v}:x'), f'Good Bottles Racked: {k} / 185', 'Defects Shipped: 0', 'Rejected: 12', 'Write-Ups: 0 / 3']
    return o + [state('end:x'), 'play done']
def g_visual():
    o = []
    for i, m in enumerate(C.ROUNDS):
        n = 2 + i // 8 % 2; p = [m >> b & 1 for b in range(n)]; what = 'Trash Inside (A Coin)' if i % 3 else 'A Sticker On The Side'; T = []
        for b in range(n):
            w = what if b == 0 else 'Vapor Coming Out The Top (Bad Smell)'; N = f'Bottle {b + 1}'
            T.append((f'+  {N}: Pulled. It Had {w}.' if p[b] else f'X  {N} Had {w}. It Went Down The Line.') if b < 2 else f'X  {N} Was Clean. A Good Bottle Wasted (-$2).' if p[b] else f'+  {N} Was Clean. Passed.')
        o += [f'Audit v{i:02d}pre: 9 texts (0 behind a page), all fine', 'Texts | Visual Inspection | ' + ' | '.join(f'Bottle {b + 1}: {"Pull" if p[b] else "Pass"}' for b in range(n)), f'Audit v{i:02d}post: 9 texts (0 behind a page), all fine',
              'Texts | Quota | ' + ('Line Released, With Mistakes' if any(t[0] == 'X' for t in T) else 'Good Call! Line Released.') + ' | ' + ' | '.join(T)]
    return o + ['play done']
def g_catch():
    o = []; wu = 0; last = -99; run = 1
    for i in range(44):
        T = 8 + 5.2 * i; e = 40 < T < 90 or 120 < T < 160; a = ' | Watcher Eye Open' if e else ''; o += [state(f'c{i:02d}a', run, T, wu), f'Audit c{i:02d}a: 9 texts (0 behind a page), all fine', 'Texts | Quota' + a, 'Hop: Yes']
        if run and e and T - last >= 30: wu += 1; last = T; run = int(wu < 3)
        o += [state(f'c{i:02d}b', run, T + .75, wu), f'Audit c{i:02d}b: 9 texts (0 behind a page), all fine', 'Texts | Quota' + (a if run else '')]
    return o + ['play done']
def g_rules(): 
    o = []; wu = 0
    for n, k in (('hopshut', 0), ('hopopen', 1), ('downshut', 0), ('downopen', 1)): o += [state(n + ':a', 1, 60, wu)] + (['Hop: Yes'] if n[0] == 'h' else ['Machines down | T 90.0 racked 1 | down: Decapper 1 (held 3) '] if n == 'downshut' else []); wu += k; o += [state(n + ':b', 1, 61, wu)]
    return o + ['play done']
def g_eye(fps):
    A = W.Aim(); dt = 1 / fps; o = []; on = 1; pos = [0, 0]; wait = 0; D = 180 / math.pi
    for c in C.eye(fps):
        k = c.split()
        if k[0] == 'SL.Go': pos = [float(k[1]), float(k[2])]
        elif k[0] == 'SL.State': o.append(state(k[1]))
        elif k[0] == 'SL.Eye':
            if len(k) > 1: on = int(k[1])
            to = W.unit((pos[0] - 800, pos[1] - 1300, 165 - 720)); f, b, x = W.qr(A.head, W.Y), W.qr(A.ball(), W.Y), W.qr(A.head, W.X)
            o.append(f"Eye open {on} lids {1.05 * on:.2f} ring moves | eyeball off the lead {W.between(b, to) * D:.1f} deg, off the head's front {W.between(f, b) * D:.1f} (most 38) | head tipped {math.asin(-f[2]) * D:.1f}, hinge off level {math.asin(x[2]) * D:.1f}")
        elif k[0] == 'wait':
            for _ in range(max(1, round(float(k[1]) * fps))): A.tick(W.unit((pos[0] - 800, pos[1] - 1300, 165 - 720)) if on else A.rest, bool(on), dt)
    return o + ['play done']
def g_fps(k): return ['Quality: Level 3, Size 100%'] + [f'Frames {s}: 500, average {k + i:.2f} ms, middle {k + i:.2f}, slowest 1% {k + i + 3:.2f}, slowest 30.0' for i, s in enumerate(('spot', 'eye', 'warehouse', 'visual'))] + ['play done']
real = C.read(REAL + '/build/logs/fixes1/checks/before_shift.log').splitlines(); assert any('SL Info report | running 0' in l for l in real), 'no finished shift in before_shift.log: play "run before shift" first'
def put(w, n, lines): open(f'{C.LOGS}/{w}_{n}.log', 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
def meta(w, n, **k): json.dump(dict(dict(why='finished', code=0, seconds=60, saved_changed=[], test_save=True, dll=OLD if w == 'before' else NEW), **k), open(f'{C.LOGS}/{w}_{n}.json', 'w'))
GOOD = {}
for w in ('before', 'after'):
    G = dict(minis=g_minis(), visual=g_visual(), catch=g_catch(), fps=g_fps(13.9 if w == 'after' else 14))
    if w == 'after': G.update(eye=g_eye(60), eye20=g_eye(20), eyerules=g_rules())
    GOOD.update({(w, n): BASE + [pre(l) for l in ls] for n, ls in G.items()}); GOOD[w, 'shift'] = BASE + real
BUILD = 'Using bundled DotNet SDK\nWarning: Plugin \'Fab\' does not list plugin \'ToolsetRegistry\' as a dependency\n[1/5] Compile [x64] SLShift.cpp\n[2/5] Compile [x64] SLMini.cpp\n[5/5] WriteMetadata\nResult: Succeeded\n'; BL = ROOT + '/build/logs/fixes1/build_after.log'; TG, EH = ROOT + '/build/logs/tags.log', ROOT + '/build/logs/free_eye_head.log'
def reset():
    for (w, n), ls in GOOD.items(): put(w, n, ls); meta(w, n)
    open(BL, 'w').write(BUILD); open(TG, 'w').write('[x][ 1]LogPython: lane tag: triangles 154 was 767 | PROBLEMS 0 []\n'); open(EH, 'w').write('[x][ 1]LogPython: EYE DONE saved True\n')
def ev():
    t = subprocess.run([sys.executable, '-B', HERE + '/checks.py', 'eval'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, PYTHONIOENCODING='utf-8')); return t.returncode, t.stdout, t.stderr
reset(); code, good, err = ev(); print(good, err[-1500:]); assert code == 0, 'the good logs do not pass'
def sub(w, n, rx, to, count=1):
    def f():
        t = '\n'.join(GOOD[w, n]); u, k = re.subn(rx, to, t, count=count); assert k, ('nothing to spoil', rx); put(w, n, u.split('\n'))
    return f
def app(w, n, l): return lambda: put(w, n, GOOD[w, n] + ['[2026.12.24-17.00.00:000][  9]' + l])
def drop(w, n): return lambda: os.remove(f'{C.LOGS}/{w}_{n}.log')
def bl(a, b): return lambda: open(BL, 'w').write(BUILD.replace(a, b))
def code_(f, a, b):
    def g(): p = C.LIVE + C.SRC + f; t = open(p, newline='').read(); assert a in t; open(p, 'w', newline='').write(t.replace(a, b, 1))
    return g
def yaw():                     # the eyeball jumps 40 degrees away for one frame
    ls = GOOD['after', 'eye'][:]; k = next(i for i, l in enumerate(ls) if 'trace:circle' in l) + 200; ls[k] = re.sub(r'off the lead [\d.]+', 'off the lead 45.0', ls[k]); put('after', 'eye', ls)
S = {'error in the build': (bl('[5/5]', 'SLShift.cpp(60): error C4458: declaration hides member\n[5/5]'), 'clean compile'), 'warning in the build': (bl('[5/5]', 'SLMini.cpp(9): warning C4996: old\n[5/5]'), 'clean compile'), 'build failed': (bl('Succeeded', 'Failed'), 'clean compile'), 'file not compiled': (bl('Compile [x64] SLMini.cpp', 'Link'), 'clean compile'),
     'owner\'s save touched': (lambda: meta('after', 'minis', saved_changed=['SaveGames/ShiftLead.sav']), 'runs ended well'), 'crash': (lambda: meta('after', 'catch', code=3), 'runs ended well'), 'step never came': (app('after', 'minis', 'LogTemp: Display: SL Until Play NEVER CAME'), 'runs ended well'), 'played on the old build': (lambda: meta('after', 'fps', dll=OLD), 'runs ended well'),
     'fired in the shift': (sub('after', 'shift', r'title "Shift Complete" grade \S', 'title "You\'re Fired" grade X'), 'full shift'), 'fewer racked': (sub('after', 'shift', r'(Info report .*?racked )(\d+)', lambda m: m[1] + str(int(m[2]) - 71)), 'full shift'), 'bad bottles shipped': (sub('after', 'shift', r'(Info report .*?defects )\d+', r'\g<1>9'), 'full shift'), 'line slower by the rules': (sub('after', 'minis', 'Racked: 390', 'Racked: 350'), 'three shifts'),
     'close-up does not open': (sub('after', 'minis', r'(motor1:open.*\n.*)Mini Play "x"', r'\1Mini FadeIn'), 'every close-up'), 'close-up stays open': (sub('after', 'minis', r'(load:shut.*\n.*)Mini Off', r'\1Mini Result "x"'), 'every close-up'), 'close-up not won': (sub('after', 'minis', r'Mini Result "Washer Dosed', 'Mini Play "Washer'), 'every close-up'),
     'kickout lets go too early': (sub('after', 'minis', 'Play "Reject Lane" "Cap Them All First."', 'Result "Reject Lane Cleared" "'), 'kickout'), 'kickout caps nothing': (lambda: put('after', 'minis', [l.replace('Capped 6', 'Capped 0') for l in GOOD['after', 'minis']]), 'kickout'),
     'bad bottle called clean': (sub('after', 'visual', r'X  Bottle 1 Had [^|]*?It Went Down The Line\.', '+  Bottle 1 Was Clean. Passed.'), 'visual inspection judged right (after)'), 'clean bottle called bad': (sub('after', 'visual', r'\+  Bottle 3 Was Clean\. Passed\.', 'X  Bottle 3 Had Trash Inside (A Leaf). It Went Down The Line.'), 'visual inspection judged right (after)'), 'wrong title': (sub('after', 'visual', 'Good Call! Line Released.', 'Line Released, With Mistakes'), 'visual inspection judged right (after)'), 'mark not taken': (sub('after', 'visual', 'Bottle 1: Pull ', 'Bottle 1: Pass '), 'visual inspection judged right (after)'),
     'caught by a shut eye': (sub('after', 'catch', r'(State c03b.*?write-ups )0', r'\g<1>1'), 'eye catches hops only when open (after)'), 'eye blind': (lambda: put('after', 'catch', [re.sub('write-ups [123]', 'write-ups 0', l).replace('running 0', 'running 1') for l in GOOD['after', 'catch']]), 'eye catches hops only when open (after)'), 'held shut, still caught': (sub('after', 'eyerules', r'(hopshut:b.*write-ups )0', r'\g<1>1'), 'eye held open'), 'machine down not seen': (sub('after', 'eyerules', r'(downopen:b.*write-ups )2', r'\g<1>1'), 'eye held open'),
     'ring still in the scenery': (sub('after', 'eye', 'ring moves', 'ring FIXED IN THE MAP', 0), 'eye follows, 60'), 'eye stuck from behind': (sub('after', 'eye', r'(at:behind.*\n.*off the lead )[\d.]+', r'\g<1>61.0'), 'eye follows, 60'), 'eyeball jumps for one frame': (yaw, 'eye follows, 60'), 'jump at 20 frames a second': (sub('after', 'eye20', r'(trace:under \|.*\n(?:.*\n){30}.*head tipped )[\d.]+', r'\g<1>89.0'), 'eye follows, 20'),
     'new warning': (app('after', 'eye', 'LogShiftLead: Warning: Something New 5'), 'no new errors'), 'ensure': (app('after', 'visual', 'LogOutputDevice: Error: Ensure condition failed: Lit'), 'no new errors'), 'known warning every frame': (lambda: put('after', 'minis', GOOD['after', 'minis'] + BASE * 300), 'no new errors'), 'slower': (sub('after', 'fps', 'Frames eye: 500, average 14.90', 'Frames eye: 500, average 16.90'), 'frame times'), 'hitches': (sub('after', 'fps', r'(Frames visual.*slowest 1% )[\d.]+', r'\g<1>31.0'), 'frame times'),
     'barcode import had problems': (lambda: open(TG, 'w').write('LogPython: lane tag | PROBLEMS 2 [size]\n'), 'barcode import'), 'map step not saved': (lambda: open(EH, 'w').write('LogPython: FAILED: ring in the scenery 0\n'), 'eye ring freed'), 'import never done': (lambda: os.remove(TG), 'barcode import'),
     'log missing': (drop('after', 'visual'), 'visual inspection judged right (after)'), 'baseline missing': (drop('before', 'fps'), 'frame times'),
     'rule changed in the code': (code_('SLShift.cpp', 'EyeO > .6f', 'EyeO > .1f'), 'eye, write-up'), 'odds changed in the code': (code_('SLMini.cpp', '< .667f', '< .5f'), 'visual inspection: odds'), 'test command left on': (code_('SLMini.cpp', 'GVisualShow = -1', 'GVisualShow = 4'), 'visual inspection: odds')}
wrong = 0
for n, (f, want) in S.items():
    reset()
    for g, d in (('SLShift.cpp', '3-eye'), ('SLMini.cpp', '2-visual')): shutil.copy(f'{C.H}/{d}/{g}', C.LIVE + C.SRC + g)
    f(); code, t, err = ev(); hit = [l for l in t.splitlines() if l.startswith(('FAIL', 'NOT CHECKED')) and want in l]; ok = code != 0 and bool(hit) and not err; wrong += not ok
    print(f'{"caught" if ok else "MISSED"}  {n}: {hit[0][:170] if hit else t[-300:] + err[-600:]}')
print(f'\n{len(S) - wrong} of {len(S)} spoiled sets caught'); shutil.rmtree(ROOT); sys.exit(bool(wrong))
