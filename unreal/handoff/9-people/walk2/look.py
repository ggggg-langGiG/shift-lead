import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strips import *
strip([(G, 650, c, 0) for c in (0, 90) for G in (OLD, NEW)], 'a'); strip([(NEW, 650, 180, 0), (NEW, 650, 35, 0), (NEW, 1040, 60, 0), (NEW, 650, 60, 90)], 'b'); strip([(G, 170, c, 0) for c in (0, 90) for G in (OLD, NEW)], 'c')
