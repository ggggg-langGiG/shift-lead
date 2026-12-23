"""where everything sits in the one 1024 picture (pixels, y up from the bottom)"""
import numpy as np; import coupe_shape as S
from surf import normals
A = 1024; KS, KF = 236., 470.
# charts: name -> function(P)->(px,py)
CH = dict(side=lambda P: (512 + P[:, 2] * KS, 8 + (P[:, 1] - .10) * KS * 1.12), top=lambda P: (512 + P[:, 2] * KS, 308 + np.abs(P[:, 0]) * KS), front=lambda P: (8 + np.abs(P[:, 0]) * KF, 535 + (P[:, 1] - .12) * KF * .92), rear=lambda P: (424 + np.abs(P[:, 0]) * 395., 535 + (P[:, 1] - .12) * 300.))
WC, WK = (878., 878.), 141. / .3035      # wheel picture: middle, pixels per metre
PLF, PLR = (10, 890, 230, 108), (10, 1000 - 0, 0, 0)
TREAD = (250, 890, 64, 100)
SW = ['Paint', 'Black', 'CabinDark', 'Seat', 'Disc', 'RimDark', 'SatinBlack', 'GlossBlack', 'Chrome', 'GlassOpaque', 'Caliper', 'MirrorGlass', 'SatinDark', 'Tyre']
swc = lambda m: (340 + 24 * (SW.index(m) % 12) + 10, 990 - 26 * (SW.index(m) // 12))
def chart(N):
    """0 side 1 top 2 front 3 rear from the way a face looks"""
    s = np.stack([np.abs(N[:, 0]) * 1.0, np.abs(N[:, 1]) * 1.02, N[:, 2] * 1.10, -N[:, 2] * 1.10], 1); return s.argmax(1)
NAMES = ['side', 'top', 'front', 'rear']
