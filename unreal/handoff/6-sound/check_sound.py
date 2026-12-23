"""Makes the sounds of SLSound.cpp again, writes them as WAV files and measures them. No Unreal needed.
Run: "C:/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" check_sound.py
The numbers are read from the <recipes> block of SLSound.cpp; the wave maths below is a copy of FBake there."""
import math, os, re, sys, wave
import array
HERE = os.path.dirname(os.path.abspath(__file__)); RATE = 48000; TAU = 2 * math.pi
src = open(os.path.join(HERE, "SLSound.cpp"), encoding="utf-8").read()
block = src.split("// <recipes>")[1].split("// </recipes>")[0]

seed = 2463534242
def rand():
    global seed
    seed ^= (seed << 13) & 0xffffffff; seed ^= seed >> 17; seed ^= (seed << 5) & 0xffffffff
    return seed / 4294967296 * 2 - 1
f32 = lambda x: array.array("f", [x])[0]
white = [f32(rand()) for _ in range(RATE * 2)]
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
rnd = lambda x: math.floor(x + .5)
fall = lambda a, b, n: (b / a) ** (1 / (n * RATE))

class Biquad:
    def __init__(s, kind, f, q):
        w = TAU * f / RATE; c, n = math.cos(w), math.sin(w); al = n / (2 * q) if kind == "Band" else n / (2 * 10 ** (q / 20)); a0 = 1 + al
        b = {"Low": ((1 - c) / 2, 1 - c, (1 - c) / 2), "High": ((1 + c) / 2, -(1 + c), (1 + c) / 2), "Band": (al, 0, -al)}[kind]
        s.b = [x / a0 for x in b]; s.a = (-2 * c / a0, (1 - al) / a0); s.x1 = s.x2 = s.y1 = s.y2 = 0
    def do(s, x):
        y = s.b[0] * x + s.b[1] * s.x1 + s.b[2] * s.x2 - s.a[0] * s.y1 - s.a[1] * s.y2; s.x2, s.x1, s.y2, s.y1 = s.x1, x, s.y1, y; return y
class Env:
    def __init__(s, p, rise, n): s.v = 0; s.up = p / (rise * RATE); s.down = fall(p, .001, n - rise); s.p = p; s.turn = rnd(rise * RATE); s.k = 0
    def next(s):
        r = s.v; s.k += 1
        if s.k < s.turn: s.v += s.up
        elif s.k == s.turn: s.v = s.p
        else: s.v *= s.down
        return r

clips = {}; hum = []; cur = None
def room(at, n):
    a, n = rnd(at * RATE), rnd(n * RATE); b = clips[cur]
    if len(b) < a + n: b.extend([0.0] * (a + n - len(b)))
    return b, a, n
def Clip(name):
    global cur
    cur = name; clips[name] = []
def Bell(at, midi, peak, ln):
    b, a, n = room(at, ln + .1); e = Env(peak, .008, ln); w = TAU * hz(midi) / RATE
    for k in range(n): b[a + k] += (math.sin(w * k) + .12 * math.sin(w * 2.76 * k)) * e.next()
def Beep(at, f, peak):
    b, a, n = room(at, .15); hs = [m for m in range(1, 99, 2) if m * f < 20000]
    for k in range(n):
        t = k / RATE; b[a + k] += sum(math.sin(TAU * m * f * t) / m for m in hs) * 1.08 * peak * (t / .01 if t < .01 else 1 if t < .11 else max(0, (.13 - t) / .02))
def Buzz(at, midi, peak, ln):
    b, a, n = room(at, ln + .05); f = hz(midi); hs = [m for m in range(1, 200) if m * f < 8000]; q = Biquad("Low", 900, 1); e = Env(peak, .01, ln)
    for k in range(n): b[a + k] += q.do(sum(math.sin(TAU * m * f * k / RATE) / (m if m % 2 else -m) for m in hs) * .54) * e.next()
def Hiss(at, kind, f, q, peak, ln, frm):
    b, a, n = room(at, ln + .05); bq = Biquad(kind, f, q); v = peak; d = fall(peak, .0005, ln); o = rnd(frm * RATE)
    for k in range(n):
        b[a + k] += bq.do(white[(o + k) % len(white)]) * v
        if v > .0005: v *= d
def Slide(at, h0, h1, peak, ln):
    b, a, n = room(at, ln + .05); v = peak; p = .75; f = h0; d = fall(peak, .0005, ln); g = fall(h0, h1, ln * .8); stop = rnd(ln * .8 * RATE)
    for k in range(n):
        b[a + k] += (4 * abs(p - .5) - 1) * v; p += f / RATE
        if p >= 1: p -= 1
        if k < stop: f *= g
        if v > .0005: v *= d
def Drone(ln, cut, noise, chug, chz, a60, a120, a180, a94):
    n = rnd(ln * RATE); warm = RATE // 2; w = [rand() for _ in range(n)]; q = Biquad("Low", cut, 1)
    for f in (60, 120, 180, 94, chz): assert abs(f * ln - round(f * ln)) < 1e-9, "%s Hz does not close in the loop" % f
    for k in range(-warm, n):
        s = lambda f: math.sin(TAU * f * k / RATE)
        v = q.do(w[k % n] * (noise + chug * s(chz)) + a60 * s(60) + a120 * s(120) + a180 * s(180) + a94 * s(94))
        if k >= 0: hum.append(v * .5)

env = dict(Clip=Clip, Bell=Bell, Beep=Beep, Buzz=Buzz, Hiss=Hiss, Slide=Slide, Drone=Drone, Low="Low", High="High", Band="Band")
calls = re.findall(r"(\w+\([^;]*\));", block); assert calls
for c in calls: eval(c, {"__builtins__": {}}, env)

def save(name, b):
    os.makedirs(os.path.join(HERE, "wav"), exist_ok=True)
    with wave.open(os.path.join(HERE, "wav", name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(array.array("h", [int(rnd(max(-1, min(1, x)) * 32767)) for x in b]).tobytes())
bad = 0
print("%-9s %7s %7s %8s %9s %9s  %s" % ("sound", "length", "peak", "clipped", "first", "last", "verdict"))
for name, b in clips.items():
    fade = min(len(b), RATE // 200)
    for k in range(fade): b[len(b) - 1 - k] *= k / fade
    peak = max(map(abs, b)); clip = sum(abs(x) > 1 for x in b); ok = clip == 0 and abs(b[0]) < .01 and abs(b[-1]) < .001 and peak > .01; bad += not ok
    print("%-9s %6.3fs %7.3f %8d %9.5f %9.5f  %s" % (name, len(b) / RATE, peak, clip, b[0], b[-1], "ok" if ok else "LOOK")); save(name, b)
steps = sorted(abs(hum[k] - hum[k - 1]) for k in range(1, len(hum))); seam = abs(hum[0] - hum[-1]); curve = abs(hum[1] - 2 * hum[0] + hum[-1]); curves = max(abs(hum[k + 1] - 2 * hum[k] + hum[k - 1]) for k in range(1, len(hum) - 1))
peak = max(map(abs, hum)); rms = math.sqrt(sum(x * x for x in hum) / len(hum)); ok = peak < 1 and seam <= steps[-1] and curve <= curves; bad += not ok
print("hum       %6.3fs %7.3f stored at half size, rms %.3f | loop seam %.5f, biggest step inside %.5f; bend at the seam %.5f, biggest inside %.5f  %s" % (len(hum) / RATE, peak, rms, seam, steps[-1], curve, curves, "ok" if ok else "LOOK")); save("hum", hum)
g = .55 * .7 ** 2
print("in the game at effects 70: gain %.4f, a chime peaks at %.3f, the hum at %.3f running and %.3f idle; at 100, eight of the loudest at once reach %.2f before the soft limit" % (g, g * max(map(abs, clips["unload"])), g * peak * 2 * .15, g * peak * 2 * .08, .55 * 8 * max(max(map(abs, b)) for b in clips.values())))
print("all ok" if not bad else "%d to look at" % bad); sys.exit(bool(bad))
