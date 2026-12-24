"""The packaged Development build through the same step lists as handoff/10-fixes/5-unreal/run.py.   dev.py <general|barcode|station|visual|eye|fps|menu|minis|shift|sound> ..."""
import sys, os, re; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/5-unreal')
import run as r, subprocess, csv
B = r.R + '/build'; r.UE = B + '/standalone/dev/Windows/ShiftLeadGame/Binaries/Win64/ShiftLeadGame.exe'; r.PRJ = 'ShiftLeadGame'
r.TEST = B + '/standalone/dev/Windows/ShiftLeadGame/Saved_Test'; r.LOGS = B + '/logs/standalone/dev'; r.OUT = B + '/shots/standalone/dev'; r.STEPS = r.LOGS + '/steps'
for d in (r.LOGS, r.OUT, r.STEPS): os.makedirs(d, exist_ok=True)
def editors():
    t = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace').stdout
    return {int(x[1]): x[0] for x in csv.reader(t.splitlines()) if len(x) > 1 and x[0].lower().startswith(('unrealeditor', 'shiftleadgame', 'shift lead'))}
r.editors = editors; real = r.run
def run(name, steps, *a, **k): return real(name, [s.replace('fixes1/', 'standalone/dev/') for s in steps], *a, **k)
r.run = run; OLD = B + '/logs/fixes1/checks/after_'
if __name__ == '__main__':
    for w in sys.argv[1:]:
        if w in ('general', 'barcode', 'station'): run('dev_' + w, getattr(r, w)('dev'), extra=r.FIX)
        elif w == 'visual': run('dev_visual', r.visual('dev', 8), extra=r.FIX, limit=300)
        elif w == 'eye':
            s = r.eye('dev', 3); i = s.index(r.STOP); s[i:i] = ['SL.Eye 1', 'wait 2.5']; run('dev_eye', s, extra=r.FIX, limit=400)
        elif w == 'fps': r.fps('dev')
        elif w == 'menu': run('dev_menu', ['wait 4', r.shot('dev_menu'), 'SL.Click Start Game', 'wait 3', 'SL.State started', r.shot('dev_started'), 'SL.Tap W 1', 'wait 1.5', r.shot('dev_walk_a'), 'wait .4', r.shot('dev_walk_b'), 'SL.Tap W 0', 'SL.State walked', 'wait 4', r.shot('dev_people_a'), 'wait 3', r.shot('dev_people_b'), 'SL.Info end', 'wait .5', 'quit'], game_args=())
        elif w in ('minis', 'shift'):
            L = run('dev_' + w, open(OLD + w + '.txt').read().splitlines(), res=(1280, 720), extra=r.FIX, limit=400, game_args=() if w == 'shift' else ('-SLAutoStart',))
            for l in L:
                if re.search(r'SL (Info report|Work: |Work done|Mini|Solve)|STUCK|NEVER', l): print('  ', l[:330])
        elif w == 'sound':                                # first saves "muted", then the real sound device runs, silent
            run('dev_mute', ['wait 3', 'SL.Tap M', 'wait 1', 'SL.Info muted', 'wait .5', 'quit'], game_args=()); keep = r.clean; r.clean = lambda: None; real0 = subprocess.list2cmdline
            subprocess.list2cmdline = lambda a: real0([x for x in a if x != '-nosound'])
            L = run('dev_sound', ['wait 4', 'SL.Info muted', 'SL.Sound list', 'SL.Sound all', 'wait 6', 'SL.Sound list', 'wait .5', 'quit']); r.clean = keep; subprocess.list2cmdline = real0
            for l in L:
                if 'SL Sound: Device' in l or 'SL Info' in l: print('  ', l[:330])
            print('   clips', len({l.split('SL Sound: ')[1].split(',')[0] for l in L if 'Peak' in l}))
    print('TROUBLE:', r.TROUBLE or 'none')
