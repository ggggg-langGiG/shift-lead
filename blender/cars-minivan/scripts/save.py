print('all', round(time.time() - t0, 1), sum(len(p[3]) for p in PARTS)); np.save('parts.npy', np.array(PARTS, dtype=object), allow_pickle=True)
W = WH.wheel(); C = WH.caliper(); np.save('wheel.npy', np.array([(m, *x) for m, l in W.items() for x in l], dtype=object), allow_pickle=True); np.save('caliper.npy', np.array([C[0], C[1]], dtype=object), allow_pickle=True)
