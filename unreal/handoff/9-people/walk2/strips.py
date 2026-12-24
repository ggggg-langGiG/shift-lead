import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ingame import *
out = sys.argv[sys.argv.index('--')+1]; os.makedirs(out, exist_ok=True); stage(380, 560); rig9.sc.world = bpy.data.worlds.new('W'); rig9.sc.world.use_nodes = False; rig9.sc.world.color = (.35, .37, .4); rig9.sc.display.shading.shadow_intensity = .25; rig9.sc.view_settings.exposure = 1; rig9.sc.camera.data.ortho_scale = 2.15
def strip(rows, name):                               # rows: (G, v, camera, yaw)
    fs = []
    for r, (G, v, c, yaw) in enumerate(rows):
        cam(c, .95, 5)
        for i in range(6): posed(G, v, yaw, i/6+.02).show(); f = f'{out}/{name}_{r}_{i}.png'; shoot(f); fs.append(f)
    sheet(fs, 6, f'{out}/{name}.png')
