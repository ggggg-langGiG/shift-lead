"""Builds the browser GLBs and the Unreal source file.  python make_vehicles.py            -> forklift-ai.glb, forklift-player.glb, pallet-jack.glb
                                                       python make_vehicles.py --hi       -> vehicles-source.blend"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib as L, forklift, pallet_jack
bpy.ops.wm.read_factory_settings(use_empty=True)
if '--hi' in sys.argv:
    L.set_hi(True); allo = []
    for n, f, x in (('Forklift', lambda: forklift.build(True), 0), ('PalletJack', pallet_jack.build, 2.5)): L.reset(); f(); allo += L.finish(n, (x, 0, 0))[1]
    L.unwrap(allo); u = bpy.context.scene.unit_settings; u.system = 'METRIC'; u.scale_length = 1
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(L.HERE, 'vehicles-source.blend'), compress=True)
else:
    for n, f, p in (('Forklift', lambda: forklift.build(False), 'forklift-ai'), ('Forklift', lambda: forklift.build(True), 'forklift-player'), ('PalletJack', pallet_jack.build, 'pallet-jack')):
        L.reset(); bpy.ops.wm.read_factory_settings(use_empty=True); L.MATS.clear(); f(); L.export(L.finish(n)[1], os.path.join(L.HERE, p + '.glb'))
