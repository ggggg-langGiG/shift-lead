# ---- dark lining inside the skin, wheel wells
Pi, Ti, li = BASE
for g in (neg(DLO), neg(WS), neg(RW), lambda P: HOLE(P) - .012 + .024, neg(OR(LF, LR, GR, IN, FOG, SLOT))): Pi, Ti, li = cut(f, Pi, Ti, lambda P, g=g: g(P) - .010, 'neg', lock=li); Pi, Ti, li = compact(Pi, Ti, li)
Ni = normals(f, Pi); put('body', 'CabinDark', Pi - Ni * .024, Ti, Ni); put('body', 'CabinDark', Pi - Ni * .026, Ti[:, ::-1], -Ni)
for zc in (S.ZF, S.ZR):
    a = np.linspace(-.42, np.pi + .42, 40); pr = []
    for x in (.52, .62, .76, .880): yy, zz = S.YW + .378 * np.sin(a), zc + .378 * np.cos(a); pr.append(np.stack([np.minimum(x, S.side(zz, np.maximum(yy, S.BT(zz) + .03)) - .02 - .10 * np.clip(.30 - yy, 0, 1)), yy, zz], 1))
    V = np.concatenate(pr); TT = quads(4, 40); nn = fnorm(V, TT); c = np.array([0, S.YW, zc]); TT = TT if ((c - V) * nn * [0, 1, 1]).sum() > 0 else TT[:, ::-1]; put('body', 'Black', V, TT)
    V = np.concatenate([[[.52, S.YW, zc]], pr[0]]); TT = np.array([(0, i, i + 1) for i in range(1, 40)]); nn = fnorm(V, TT); put('body', 'Black', V, TT if nn[:, 0].mean() > 0 else TT[:, ::-1])
