# Dim warm hall, dusk outside. Run by build_level.py, or alone through relight.py. Uses spawn(), D, unreal.
LAMP = float(os.environ.get('SL_LAMP', '260')); FILL = float(os.environ.get('SL_FILL', '45')); SUN = float(os.environ.get('SL_SUN', '14')); BIAS = float(os.environ.get('SL_BIAS', '0'))
warm = unreal.Color(r=255, g=226, b=178, a=255); n = 0
xs = {}; low = {}
for g, m, l, q, s, c in D['places']:
    if 'HighBayLight' in m: xs.setdefault(g, set()).add((round(l[0]), round(l[1]))); low[g] = l[2] + D['meshes'][m]['min'][2] - 12
for g, pts in xs.items():
    X = sorted({p[0] for p in pts})[::2]; Y = sorted({p[1] for p in pts})[::2]; z = low[g]
    for x in X:
        for y in Y:
            a = spawn(unreal.SpotLight, f'Lamp {n}', 'Light', (x, y, z), (0, -90, 0)); c = a.light_component; n += 1
            c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_intensity_units(unreal.LightUnits.CANDELAS); c.set_intensity(LAMP)
            c.set_light_color(unreal.LinearColor(1, .86, .64, 1)); c.set_outer_cone_angle(78); c.set_inner_cone_angle(35)
            c.set_attenuation_radius(2600); c.set_source_radius(35); c.set_cast_shadows(True)
for i, (x, y) in enumerate([(x, y) for x in (-2400, -800, 800, 2400) for y in (-1300, 200, 1700)] + [(x, y) for x in (4300, 5700, 7100) for y in (-1700, 100, 1900)]):
    a = spawn(unreal.PointLight, f'Soft fill {i}', 'Light', (x, y, 780)); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity_units(unreal.LightUnits.CANDELAS); c.set_intensity(FILL); c.set_light_color(unreal.LinearColor(1, .9, .76, 1)); c.set_attenuation_radius(2400); c.set_source_radius(0); c.set_soft_source_radius(500); c.set_specular_scale(.35); c.set_cast_shadows(False)
lot = 0
for g, m, l, q, sc, c0 in D['places']:
    if g == 'outside' and m.split('_', 2)[2] in ('Lamp_Lens', 'Lamp_Lens_001'):
        a = spawn(unreal.SpotLight, f'Lot lamp {lot}', 'Light', (l[0], l[1], l[2] - 8), (0, -90, 0)); c = a.light_component; lot += 1
        c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_intensity_units(unreal.LightUnits.CANDELAS); c.set_intensity(110); c.set_outer_cone_angle(75); c.set_attenuation_radius(1800); c.set_light_color(unreal.LinearColor(1, .84, .6, 1)); c.set_cast_shadows(False)
say('lot lamps', lot)
s = spawn(unreal.DirectionalLight, 'Low sun', 'Light', (0, 0, 3000), (0, -5, 200)); c = s.light_component
c.set_mobility(unreal.ComponentMobility.MOVABLE); c.set_intensity(SUN); c.set_light_color(unreal.LinearColor(1, .62, .36, 1)); c.set_editor_property('atmosphere_sun_light', True)
spawn(unreal.SkyAtmosphere, 'Sky', 'Light')
k = spawn(unreal.SkyLight, 'Sky fill', 'Light', (0, 0, 3000)); k.light_component.set_mobility(unreal.ComponentMobility.MOVABLE); k.light_component.set_editor_property('real_time_capture', True); k.light_component.set_intensity(1)
f = spawn(unreal.ExponentialHeightFog, 'Evening haze', 'Light', (0, 0, -100)); f.component.set_fog_density(.004)
p = spawn(unreal.PostProcessVolume, 'Look', 'Light'); p.set_editor_property('unbound', True); t = p.get_editor_property('settings')
for a, v in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_apply_physical_camera_exposure=False, auto_exposure_bias=BIAS, bloom_intensity=.25, vignette_intensity=.2, motion_blur_amount=0.0).items():
    t.set_editor_property('override_' + a, True); t.set_editor_property(a, v)
p.set_editor_property('settings', t); say('lamps', n)
