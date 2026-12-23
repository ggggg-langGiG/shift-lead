"""python shoot.py detail|game|both WxHxSamples view..."""
import sys, os; sys.path.insert(0, '.')
import bpy, numpy as np, scene as K, car
from cam import CAM
what, res, *views = sys.argv[1:]; w, h, spp = [int(a) for a in res.split('x')]
def lot(lines=(-1.55, 1.55)):
    K.asphalt(); K.sky(); m = K.pmat('PicLine', (.62, .62, .58), .8)
    for x in lines: K.add('PicLine', [(x-.05, .002, -2.5), (x+.05, .002, -2.5), (x+.05, .002, 2.5), (x-.05, .002, 2.5)], [(0, 2, 1), (0, 3, 2)], m, [(0, 1, 0)] * 4)
    K.light((-3, 6.5, 3), (0, .8, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .8, 0), 130, 6, .7); K.light((6, 9, 6), (0, .5, 0), 900, 3, 3, (1, .93, .84))
if __name__ == '__main__':
    K.reset(); lot((-1.55, 1.55) if what != 'both' else (-2.64, 0, 2.64))
    if what == 'detail': car.detail()
    elif what == 'game': import game; game.show(0)
    else: import game; car.detail((1.32, 0, 0)); game.show(0, (-1.32, 0, 0))
    if 'rgb' in os.environ: K.PASSES = 'RGB'
    for v in views: K.shot(os.path.abspath(f'p_{what}_{v}.jpg'), *CAM[v], w=w, h=h, spp=spp, exp=.35)
