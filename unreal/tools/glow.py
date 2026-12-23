"""Trial only: SL_GLOW=10 sets how strongly the hall lamps' faces glow (1 = as built). Changes nothing else."""
import unreal, os
ML = unreal.MaterialEditingLibrary; m = unreal.load_asset('/Game/ShiftLead/Plant/Materials/MI_WarmLamp_002'); v = float(os.environ.get('SL_GLOW', '1'))
print('SL glow was', ML.get_material_instance_scalar_parameter_value(m, 'GlowPower')); ML.set_material_instance_scalar_parameter_value(m, 'GlowPower', v); ML.update_material_instance(m); unreal.EditorAssetLibrary.save_loaded_asset(m, False)
print('SL glow now', ML.get_material_instance_scalar_parameter_value(m, 'GlowPower'))
