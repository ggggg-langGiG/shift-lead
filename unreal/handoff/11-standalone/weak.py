"""Weaker PC, Development build: weak.py low medium high dx11 amd auto_heavy ..."""
import dev, sys, re, subprocess, threading, time; r = dev.r
V = [('hall', '300 -200 270 -7'), ('warehouse', '4000 1885 340 -2'), ('visual', '-1215 -800 270 -4')]
def views(n): return [x for v, at in V for x in ('SL.Go ' + at, 'wait 2.5', f'shot standalone/dev/weak_{n}_{v}', 'wait .5', 'fps start', 'wait 5', 'fps ' + v)]
def vram(n):                                              # Windows' own counter: graphics memory held by the game
    m = 0; time.sleep(12)
    for _ in range(4):
        pid = next(iter(r.editors()), None)
        if not pid: break
        o = subprocess.run(['powershell', '-NoProfile', '-Command', f"(Get-Counter '\\GPU Process Memory(pid_{pid}_*)\\Dedicated Usage' -ErrorAction SilentlyContinue).CounterSamples | ForEach-Object {{ $_.CookedValue }}; (Get-Process -Id {pid}).WorkingSet64"], capture_output=True, text=True).stdout.split()
        if len(o) > 1: m = max(m, max(float(x) for x in o[:-1])); w = float(o[-1])
        time.sleep(3)
    print(f'   {n}: graphics memory at most {m / 2**20:.0f} MB, main memory {w / 2**20 if m else 0:.0f} MB', flush=True)
def go(n, pick=None, extra=(), res=(1920, 1080), more=(), limit=300):
    s = ['wait 4'] + ([f'SL.Screen settings', 'wait .7', 'SL.Click ' + pick, 'wait .7', 'SL.Screen start', 'wait .5'] if pick else []) + ['SL.Click Start Game', 'wait 2', 'SL.AutoFix 1', 'SL.Info begun'] + (list(more) or views(n)) + ['SL.Info end', 'wait .3', 'quit']
    t = threading.Thread(target=vram, args=(n,)); t.start(); L = dev.run('weak_' + n, s, res=res, extra=extra, game_args=(), limit=limit); t.join()
    for l in L:
        if re.search(r'(Frames \w+:|SL (Quality|Info|Click|Screen))|will be used|Creating D3D|Chosen D3D|LogD3D11RHI.*(Adapter|Creating)|not support|Out of video|over.?budget', l, re.I): print('  ', l[:210])
for w in sys.argv[1:]:
    if w in ('low', 'medium', 'high'): go(w, w.capitalize())
    elif w == 'high1440': go(w, 'High', res=(2560, 1440))
    elif w == 'dx11': go(w, extra=('-d3d11',))
    elif w == 'sm5': go(w, extra=('-sm5',))
    elif w == 'dx11more':
        dev.run('weak_dx11more', ['wait 2', 'SL.Set Luck 0', 'SL.Warm 58', 'wait 1', 'SL.Until 0 0', 'SL.Eye 1', 'SL.Go 164 294 45 0', 'wait 2.5', 'SL.Look 468 776 470 800 1300 720 42', 'wait 1', 'shot standalone/dev/weak_dx11more_eye', 'SL.Look 5170 1625 168 5170 1535 164 60', 'wait 2', 'shot standalone/dev/weak_dx11more_barcode', 'SL.Until', 'SL.Mini visual', 'until Play 5', 'wait 1', 'shot standalone/dev/weak_dx11more_visual', 'SL.Tap Escape', 'until Off 5', 'SL.Mini dose', 'until Play 5', 'wait 1', 'shot standalone/dev/weak_dx11more_dose', 'quit'], res=(1920, 1080), extra=('-d3d11',))
    elif w == 'amd': go(w, extra=('-graphicsadapter=1',), more=['wait 100', *views('amd')], limit=420)      # the small graphics chip inside the processor: automatic quality has 7 x 13 s to step down
    elif w == 'amdlow': go(w, 'Low', extra=('-graphicsadapter=1',), limit=420)
    elif w == 'auto_heavy': go(w, res=(1920, 1080), more=['r.ScreenPercentage 250', 'wait 75', 'shot standalone/dev/weak_auto_heavy'])
print('TROUBLE:', r.TROUBLE or 'none')
