import sys, os; sys.path.insert(0, '.'); import scene as K; K.reset(); import build as BU
BU.studio(); BU.load(); w, h, spp = [int(a) for a in sys.argv[1].split('x')]
for v in sys.argv[2:]: K.shot(os.path.abspath(f'p_{v}.jpg'), *BU.CAM[v], w=w, h=h, spp=spp, exp=.32)
import resource,sys; print("peak MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
