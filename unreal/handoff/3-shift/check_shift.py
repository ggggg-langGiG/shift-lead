"""Lane 3 check without Unreal: quota, fault rate, grades and pay. The numbers in the rules are read out of SLShift.cpp, so a typo there shows up here.
What it does not do: move bottles. 'Racked' below is an estimate: 320 less the share of the shift the line stood still (lane 1's check has the real line)."""
import re, random, os, math
SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'SLShift.cpp'), encoding='utf8').read()
f = lambda s: float(s.strip().rstrip('f'))
def one(p): m = re.search(p, SRC); assert m, 'not found in SLShift.cpp: ' + p; return m
q0, qup, qmax = map(int, one(r'Clamp\((\d+) \+ (\d+) \* \(FMath::Max\(1, Shift\) - 1\), 1, (\d+)\)').groups())
chance = [math.prod(f(x) for x in c.split('*')) for c in one(r'Chance\[NumSt\] = \{([^}]*)\}').group(1).split(',')]
assert len(chance) == 13
c0, c1, c2, cot = (f(x) for x in one(r'Max\(([\d.]+)f, ([\d.]+)f - (\d+) \* \(S\.Shift - 1\)\) \* \(S\.T >= Overtime \? (\.\d+)f').groups())
ot_at = f(one(r'Overtime = (\d+)').group(1)); ot_k = f(one(r'bOvertime \? (1\.\d+)f').group(1)); up_k = f(one(r'return 1 \+ (\.\d+)f \* N').group(1))
quota = lambda s: min(qmax, q0 + qup * (s - 1))
def shift(n, sp, fix, motors, rnd, luck=1):
    """fix: seconds each fault stays unfixed. Returns faults, line faults (not the sniffer, not the motor), seconds the line stood."""
    dt = 1 / 20; t = 0; calm = 20; down = 0; faults = stops = 0; still = 0; morale = 80; stopped = False
    ramp = 1 + up_k * min(8, n - 1)
    while t < 270:
        t += dt; ot = t >= ot_at
        morale = max(0, min(100, morale + (-(sp - 1) * 1.4 if sp > 1 else .12) * dt))
        if down > 0: down -= dt; still += dt * stopped; continue
        calm = max(0, calm - dt)
        if calm > 0: continue
        k = sp * sp * (1.7 if morale < 40 else 1) * ramp * (ot_k if ot else 1) * luck
        hit = None
        for i, c in enumerate(chance):
            if c and rnd.random() < c * k * dt: hit = i; break
        if hit is None and motors and rnd.random() < 1.6 / 270 * sp * ramp * (ot_k if ot else 1) * luck * dt: hit = 'motor'
        if hit is None: continue
        faults += 1; stopped = hit not in (2, 'motor'); stops += stopped; down = fix; calm = max(c0, c1 - c2 * (n - 1)) * (cot if ot else 1)
    return faults, stops, still
def money(racked, quota, defects=0, wrong=0, bonus=0):     # the same steps as FSLShiftPart::Money
    q = racked / quota; g = 0 if q >= 1.3 else 1 if q >= 1.1 else 2 if racked >= quota else 3 if q >= .8 else 4
    if defects > 5 and g < 4: g += 1
    base = racked - 2 * defects - 2 * wrong
    return 'SABCF'[g], max(0, base if racked >= quota else math.floor(base * .5 + .5)) + bonus
bad = 0
def want(name, got, exp):
    global bad; ok = got == exp; bad += not ok; print(('ok   ' if ok else 'MISS '), name, got, '' if ok else f'want {exp}')
want('quota on shifts 1 / 2 / 10 / 13 / 20', [quota(s) for s in (1, 2, 10, 13, 20)], [185, 207, 383, 435, 435])
want('quota on shifts 1 to 14', [quota(s) for s in range(1, 15)], [185, 207, 229, 251, 273, 295, 317, 339, 361, 383, 405, 427, 435, 435])
for a, w in [((320, 185), ('S', 320)), ((240, 185), ('A', 240)), ((204, 185), ('A', 204)), ((203, 185), ('B', 203)), ((185, 185), ('B', 185)), ((184, 185), ('C', 92)), ((148, 185), ('C', 74)), ((147, 185), ('F', 74)),
             ((241, 185, 6), ('A', 229)), ((190, 185, 6, 3, 25), ('C', 197)), ((3, 185, 9), ('F', 0))]: want(f'grade and pay {a}', money(*a), w)
rnd = random.Random(7); N = 1500
mean = lambda v: sum(v) / len(v)
print(f'\nrandom faults a shift, mean of {N} shifts (10th to 90th percentile)')
for n, sp, fix, mot in [(1, 1, 0, True), (1, 1, 0, False), (1, 1, 15, True), (5, 1, 15, True), (10, 1, 15, True), (10, 1.6, 15, True)]:
    r = [shift(n, sp, fix, mot, rnd) for _ in range(N)]; a = sorted(x[0] for x in r); st = mean([x[2] for x in r])
    print(f'  shift {n:2} at {sp}x, each fault {fix:2} s{"" if mot else ", no motors"}: {mean(a):.2f} ({a[N // 10]} to {a[N * 9 // 10]}), of which stop the line {mean([x[1] for x in r]):.2f}; line stands {st:.0f} s; racked about {320 * sp * (1 - st / 270):.0f} (estimate) against quota {quota(n)}')
print('\nall good' if not bad else f'\n{bad} MISSED')
