"""quick look at the bare shape"""
import sys; sys.path.insert(0, '.')
import scene as K, offroad_shape as S, os
from surf import *
P, T = mesh(S.body, *S.BOX, .022); P, T, _ = cut(S.body, P, T, lambda P: S.RA - S.rho(P[:, 2], P[:, 1]), 'neg'); N = normals(S.body, P)
K.reset(); K.asphalt(); K.stall(); K.sky(); m = K.pmat('Paint', (.018, .060, .028), .5, 0, 1, spec=.15)
for s in (1, -1): K.add('b', P * [s, 1, 1], T[:, ::s], m, N * [s, 1, 1])
from kit import lathe, fnorm
V, Q = lathe([(.12, .0001), (.12, .21), (.13, .22), (.13, .36), (.11, .39), (-.11, .39), (-.13, .36)], 60)
for z in (S.ZF, S.ZR):
    for s in (1, -1): K.add('w', V * [s, 1, 1] + [.80 * s, .39, z], Q[:, ::s], K.pmat('Tyre', (.02, .02, .02), .8), fnorm(V, Q) * [s, 1, 1])
K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
for v in sys.argv[1:]: K.shot(os.path.abspath(f'../w/r_{v}.jpg'), *K.CAM[v], w=560, h=360, spp=12, exp=.6)
