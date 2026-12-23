"""Where each piece of the car sits on the 1024 texture (pixels), shared by the bake and the game models."""
import numpy as np, wagon_shape as S
from surf import normals
A = 1024
uF = lambda P: np.abs(P[:, 0]) + .9 * (2.16 - P[:, 2]); uR = lambda P: np.abs(P[:, 0]) + .9 * (P[:, 2] + 2.25)
CH = dict(side=(4, 4, 221, lambda P: P[:, 2], -2.34, lambda P: P[:, 1], .15), top=(4, 300, 221, lambda P: P[:, 2], -2.20, lambda P: np.abs(P[:, 0]), 0.),
          front=(4, 486, 370, uF, -.07, lambda P: P[:, 1], .15), rear=(516, 486, 330, uR, -.07, lambda P: P[:, 1], .15))
def uv(ch, P): x, y, s, u, u0, v, v0 = CH[ch]; return np.stack([x + s * (u(P) - u0), y + s * (v(P) - v0)], 1) / A
WHEEL = (143, 875, 420)                       # centre and pixels per metre of the wheel face
def uvwheel(y, z): return np.stack([WHEEL[0] + WHEEL[2] * z, WHEEL[1] + WHEEL[2] * y], -1) / A
TREAD = (292, 737, 60, 110)                   # one fortieth of a turn, whole width
PLATE = (358, 737, 150, 75); STICK = (358, 822, 150, 33)
PATCH = {m: (292 + 22 * (i % 10), 864 + 22 * (i // 10)) for i, m in enumerate(['PaintP', 'SatinBlack', 'SatinSilver', 'CabinDark', 'Seat', 'Black', 'MirrorGlass', 'Cladding', 'RimSide', 'SatinDark', 'Tyre', 'Steel', 'LampRedInner'])}
def patch(m, n): x, y = PATCH[m]; return np.tile([(x + 10) / A, (y + 10) / A], (n, 1))
def chart(P, T):
    """which chart every triangle belongs to"""
    c = P[T].mean(1); n = normals(S.body, c); o = np.full(len(T), 'side', dtype='U5'); o[n[:, 1] > .68] = 'top'
    o[(n[:, 2] > .42) & (c[:, 2] > 1.4) & (n[:, 1] < .72)] = 'front'; o[(n[:, 2] < -.50) & (c[:, 2] < -1.7) & (n[:, 1] < .80)] = 'rear'; return o
