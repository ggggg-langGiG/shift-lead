# run by build_level.py: test set only gets plain daylight; the real lighting is in light_plant.py
if SET == 'test':
    s = spawn(unreal.DirectionalLight, 'Sun', 'Light', (0, 0, 2000), (0, -45, 60)); s.light_component.set_intensity(6)
    k = spawn(unreal.SkyLight, 'Sky fill', 'Light', (0, 0, 2000)); k.light_component.set_editor_property('real_time_capture', True)
    spawn(unreal.SkyAtmosphere, 'Sky', 'Light')
else: exec(open(f'{R}/tools/light_plant.py').read())
