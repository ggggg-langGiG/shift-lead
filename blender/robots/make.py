"""Builds the browser GLBs and robots-source.blend.   python make.py [name ...]    (no name = everything)"""
import bpy, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, parts_robot
ASSETS = {'robot': parts_robot.robot}
try: import parts_line; ASSETS.update(parts_line.ASSETS)
except ImportError: pass
ASSETS['closeup-robot'] = parts_robot.closeup
def web(name):
    bpy.ops.wm.read_factory_settings(use_empty=True); kit.MATS.clear(); kit.set_hi(False); ASSETS[name](); root, info = kit.finish(name)
    bpy.ops.object.select_all(action='SELECT'); f = os.path.join(kit.HERE, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', export_yup=True, export_vertex_color='MATERIAL', export_image_format='JPEG', export_jpeg_quality=80)
    info['kB'] = round(os.path.getsize(f) / 1024); return info
if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if not a.startswith('-')] or list(ASSETS); J = {}
    for n in A: J[n] = web(n); print(n, json.dumps({k: v for k, v in J[n].items() if k not in ('empties',)}))
