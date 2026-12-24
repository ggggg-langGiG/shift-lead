"""The same worked shift as "checks.py run after shift", flags unchanged, with a second step list beside it that writes down the state about every 5 s of play.
shifts.py <first number> <how many> [motor] [all]    stops after a shift under 280 racked (not with "all"). motor: a rack motor is broken on purpose at about T 120.
SL_CHECK_ROOT=<folder with another ShiftLeadGame>: plays that one. Logs: build/logs/fixes1/shifts/"""
import sys, os, re, subprocess; sys.path.insert(0, 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/10-fixes/6-checks')
import checks as c
c.LOGS = c.LOGS.replace('/checks', '/shifts'); os.makedirs(c.LOGS, exist_ok=True); B = c.LOGS + '/watch.txt'
open(B, 'w', newline='\n').write('\n'.join(['wait 4.5'] + [x for i in range(135) for x in (*(['SL.Chaos motor'] if 'motor' in sys.argv and i == 54 else []), f'SL.Machines w{i:03d}', f'SL.State w{i:03d}', f'SL.Info w{i:03d}', f'SL.Lamps w{i:03d}', f'SL.Audit w{i:03d} all', 'wait 2.2')]) + '\n')
real = subprocess.Popen
def two(line, *a, **k):
    if isinstance(line, str) and '.txt" -abslog' in line: line = line.replace('.txt" -abslog', f'.txt, SL.Play {B}" -abslog')
    return real(line, *a, **k)
subprocess.Popen = two
def read(n):
    L = [re.sub(r'^\[[^\]]*\]\[ *\d+\]', '', l.rstrip()) for l in open(f'{c.LOGS}/s{n}_shift.log', encoding='utf-8-sig', errors='replace')]; prev = None
    e = next((l for l in L if 'SL Info report' in l), ''); racked = int(re.search(r'racked (\d+)', e)[1]) if e else -1
    print(f'=== shift {n}: racked {racked}', re.search(r'grade .', e)[0] if e else '', '| jobs', sum('SL Work: ' in l for l in L), '| stuck', sum('STUCK' in l for l in L), '|', re.search(r'defects \d+ rejected \d+', e)[0] if e else 'NO REPORT', flush=True)
    m = g = lm = ''
    for l in L:
        if 'SL Work: ' in l: print('      ', l.split('SL ')[1])
        if 'SL Machines' in l: m = l
        if 'SL Info w' in l: g = re.search(r'\| log "(.*)"', l)[1]; mini = re.search(r'mini (.*?) pointer', l)[1]
        if 'SL Lamps' in l: lm = ' '.join(x for x in l.split('others:')[1].split(';') if 'otor' in x)
        if 'SL Texts' in l and m:
            w = [x for x in l.split(' | ') if re.search('Stopped|Tripped|Jammed|Backed|Empty|Leaker|Missed|Low', x)]; T, R, down = re.search(r'T ([\d.]+) racked (\d+)', m)[1], re.search(r'racked (\d+)', m)[1], m.split('down: ')[1]
            now = (down, lm, tuple(w), mini)
            if now != prev or racked < 280: print(f'   T {float(T):5.0f} racked {R:>3} | down: {down} | lamps:{lm} | screen: {w} | close-up {mini} | log "{g}"')
            prev = now; m = ''
    rep = next((l for l in reversed(L) if 'SL Texts' in l and 'Breakdowns' in l), ''); print('   REPORT PAGE:', re.findall(r'(?:Breakdowns|Machines Fixed|Motors Fixed) \| \d+', rep))
    return racked
if __name__ == '__main__':
    a, n = int(sys.argv[1]), int(sys.argv[2])
    for i in range(a, a + n):
        c.play(f's{i}', 'shift')
        if read(i) < 280 and 'all' not in sys.argv: break
