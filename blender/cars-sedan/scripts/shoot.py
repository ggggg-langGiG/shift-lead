"""shoot.py 640x410x16 front side ...   pictures of the detailed car (run under a render lock)"""
import sys, os; sys.path.insert(0, '.')
import scene as K, look
def stage():
    K.asphalt(); K.stall(); K.sky(); K.light((-3, 6.5, 3), (0, .7, 0), 260, 7, 2.2); K.light((7, 4.5, 1), (0, .7, 0), 130, 6, .7); K.light((6, 9, 6), (0, .4, 0), 900, 3, 3, (1, .93, .84))
K.CAM.update(front=((4.35, 1.38, 6.3), (.05, .60, .22), 64), side=((11.5, 1.05, .05), (0, .62, .0), 83), rear=((4.4, 1.5, -6.2), (.05, .62, -.22), 64), corner=((3.0, .92, 4.3), (.62, .52, 1.72), 100), cornerr=((2.8, 1.0, -4.6), (.56, .62, -1.95), 100), mirror=((3.2, 1.35, 2.8), (.75, .88, .45), 85), quarter=((4.4, 1.35, -2.9), (.55, 1.0, -1.1), 100), nose=((0, .8, 8), (0, .55, 1), 95), tail=((0, .9, -8), (0, .6, -1), 95), glass=((1.4, 1.9, 5), (0, .95, .7), 90), door=((4.5, 1.1, -.3), (.8, .60, -.3), 90))
if __name__ == '__main__':
    K.reset(); look.build(); stage(); w, h, spp = [int(a) for a in sys.argv[1].split('x')]
    for v in sys.argv[2:]: K.shot(os.path.abspath(f'p_{v}.jpg'), *K.CAM[v], w=w, h=h, spp=spp, exp=.45)
