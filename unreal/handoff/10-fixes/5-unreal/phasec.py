"""Phase C pictures and the .bat start.  phasec.py visual | bat"""
import sys, subprocess, time, re; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/5-unreal')
import run as r
if 'visual' in sys.argv:
    L = r.run('after_visual', r.visual('after', 16), extra=r.FIX, limit=300)
if 'bat' in sys.argv:
    # exactly "Play Shift Lead.bat": "%UE%" "...\\ShiftLeadGame.uproject" -game, plus the test save, no window, no sound out of the speakers, own log
    prj = r.R.replace('/', '\\') + '\\ShiftLeadGame\\ShiftLeadGame.uproject'; steps = r.STEPS + '/after_bat_menu.txt'
    open(steps, 'w').write('\n'.join(['wait 8', 'SL.Audit menu all', r.shot('after_bat_menu'), 'SL.Click Start Game', 'wait 6', 'SL.Audit started all', 'SL.State started', r.shot('after_bat_started'), 'SL.Tap W 1', 'wait 1.5', 'SL.Tap W 0', 'wait 10', 'SL.State later', r.shot('after_bat_later'), 'wait .5', 'quit']) + '\n')
    for n, more in (('after_bat_exact', ''), ('after_bat_shift', f' -ExecCmds="SL.Play {steps}"')):
        if r.editors(): sys.exit('open already')
        r.clean(); a = r.prints(); log = f'{r.LOGS}/{n}.log'; line = f'"{r.UE}" "{prj}" -game -saveddirsuffix=Test -RenderOffscreen -nosound -abslog="{log}"{more}'
        p = subprocess.Popen(line); t = time.time()
        while p.poll() is None and time.time() - t < (45 if not more else 120): time.sleep(1)
        how = f'ended by itself, code {p.returncode}' if p.poll() is not None else 'still running well after 45 s, closed by me'
        if p.poll() is None: p.terminate(); p.wait()
        time.sleep(1); L = [re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l.rstrip()) for l in open(log, encoding='utf-8-sig', errors='replace')]
        print(n, how, '| own Saved changed:', [k for k in a if r.prints().get(k) != a[k]] or 'nothing', '| lines in the log', len(L))
        print('\n'.join('   ' + l[:420] for l in L if re.search(r'Error:|Fatal|Ensure|Assertion|SL (Texts|State|Click)|LoadMap|Bringing up level|play done', l)))
if r.TROUBLE: print('TROUBLE', r.TROUBLE); sys.exit(1)
