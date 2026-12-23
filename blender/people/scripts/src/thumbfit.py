"""Loose fist: finds the thumb that lies against the index finger. prints the bends for Pose.fingers"""
import sys; sys.path.append('../pylib')
from rigdef import *
from scipy.optimize import least_squares
CU, SPR = eval(sys.argv[1]), float(sys.argv[2]); RN = FG[:,:,3]
def pts(x):
    p = Pose(); p.fingers('Left', CU, spread=SPR, thumb=(x[:3], x[3], x[4])); G, T = p.fk(); o = []
    for n in ('Index','Middle','Ring','Pinky','Thumb'): b = f'LeftHand{n}3'; o.append([T[f'LeftHand{n}{j}'] for j in (1,2,3)]+[T[b]+G[b]@(TIP[b]-POS[b])])
    return (np.array(o)-T['LeftHand'])@HM.T
def gap(a, ra, b, rb, i, j):     # least gap of two tapered segments
    t = np.linspace(0,1,9); P = a[i][None]*(1-t[:,None])+a[i+1][None]*t[:,None]; Q = b[j][None]*(1-t[:,None])+b[j+1][None]*t[:,None]; d = np.linalg.norm(P[:,None]-Q[None],axis=2)-(ra[i]*(1-t)+ra[i+1]*t)[:,None]-(rb[j]*(1-t)+rb[j+1]*t)[None]; return d.min()
def res(x):
    F = pts(x); o = []
    for j in (1,2):
        for f in range(4):
            for k in range(3): g = gap(F[4], RN[4], F[f], RN[f], j, k); o.append(4*min(0, g))
    M = F[0,1]*.55+F[0,2]*.45; ax = nrm(F[0,2]-F[0,1]); e = F[4,3]*.7+F[4,2]*.3-M; o += [2*max(0, gap(F[4], RN[4], F[0], RN[0], 2, 1)), .8*(e@ax)]; o += list(.012*x[:3]); o += [.01*(x[3]-20), .01*(x[4]-25), .1*max(0,-x[3]), .1*max(0,-x[4]), .05*max(0,x[4]-55), .05*max(0,x[3]-50)]
    return np.array(o)
b = min((least_squares(res, np.r_[r*[25,25,25], 15, 20], x_scale=[10]*5) for r in np.random.default_rng(0).normal(size=(24,3))), key=lambda s: s.cost)
print(b.cost, b.x.round(1).tolist()); F = pts(b.x); print('nearest', [[round(gap(F[4],RN[4],F[f],RN[f],j,k),2) for k in range(3)] for j in (1,2) for f in (0,1)])
