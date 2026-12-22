"""Step 2: photographs each tree flat-lit for the far versions, one picture per kind, into the folder given.  blender-python capture.py <folder>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, json; bpy.ops.wm.read_factory_settings(use_empty=True)
from looks import *; from trees_geo import *
D = os.path.abspath(sys.argv[1]); os.makedirs(D, exist_ok=True); info = {}
fo = pmat('F', 'foliage.png', clip=True, emit=True); bk = pmat('B', 'bark.jpg', (.75, .62, .55), emit=True); bw = pmat('W', 'bark.jpg', (1, 1, 1), emit=True); sc = bpy.context.scene
for k in KINDS:
    g = build(k, 'near'); o = link(g.mesh(k, [fo, bw if k == 'birch' else bk])); W = 2*max(abs(v[0]) for v in g.v); H = max(v[2] for v in g.v)
    c = cam((0, -60, H/2), (0, 0, H/2), ortho=max(W, H)); y = 768; x = round(y*W/H)
    if x > y: y = round(768*H/W); x = 768
    shoot(f'{D}/{k}.png', x, y, 16, 0, True); bpy.data.objects.remove(o); info[k] = [W, H]
json.dump(info, open(D+'/size.json', 'w'))
