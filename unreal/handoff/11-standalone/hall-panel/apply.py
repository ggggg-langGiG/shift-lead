"""Dims the lit panel behind the bottles at the hall inspection station (owner, 24 Dec 2026). Saves one material, nothing else.
   bash tools/ue.sh ../handoff/11-standalone/hall-panel/apply.py hall_panel -saveddirsuffix=Test      Unreal closed; from the project's root folder
Must run again after tools/import_assets.py (it brings the white panel back; its last line does that). Undo: build/backup-before-hall-panel"""
import unreal
GLOW = 0.10; P = '/Game/ShiftLead/Plant/Materials/MI_BacklitPanel'; ML = unreal.MaterialEditingLibrary; m = unreal.load_asset(P); get = lambda: ML.get_material_instance_scalar_parameter_value(m, 'GlowPower')
was = get(); ML.set_material_instance_scalar_parameter_value(m, 'GlowPower', GLOW); ML.update_material_instance(m); ok = unreal.EditorAssetLibrary.save_loaded_asset(m, False)
print('SL hall panel: GlowPower was', round(was, 3), 'now', round(get(), 3), '| saved', ok, '| PROBLEMS', int(not ok or abs(get() - GLOW) > 1e-4)); print('SL DONE')
