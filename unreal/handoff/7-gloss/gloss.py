"""Glossier or back again: sets Rough (and Spec on the floor) on the plant's material copies from gloss.json.
SL_GLOSS = soft | medium | strong | off (off = every old value back). Not set: "use" in gloss.json.
Alone:   SL_GLOSS=medium bash tools/ue.sh ../handoff/7-gloss/gloss.py gloss
Import:  last line of tools/import_assets.py (every import writes its own Rough again, so this must come after it):
         if SET == 'full': import runpy; runpy.run_path(R + '/handoff/7-gloss/gloss.py', run_name='__main__')"""
import json, os
HERE = 'C:/Users/justi/Desktop/Shift Lead Unreal/handoff/7-gloss'
DST = '/Game/ShiftLead/Plant/Materials'; SPEC = 'Spec'      # new number on the base material; .5 is the engine's own default, so nothing else changes

def wanted(J, strength):
    """{material: {parameter: value}} for one strength"""
    if strength not in ('soft', 'medium', 'strong'): raise ValueError(f'SL_GLOSS must be soft, medium, strong or off, not {strength!r}')
    return {n: {'Rough': v[strength], **({SPEC: v['spec_' + strength]} if 'spec_' + strength in v else {})} for g in J['groups'].values() for n, v in g['materials'].items()}

def step(now, tag, new):
    """(value to write or None, tag to write or None). tag = 'old|set' as remembered on the material, '' if none; new None = put back.
    If the value is no longer what was set, an import has rewritten it: then what is there now is the old value."""
    old, put = (float(x) for x in tag.split('|')) if tag else (now, None)
    if put is not None and abs(now - put) > 1e-6: old = now
    if new is None: return (old if tag else None), ('' if tag else None)
    return new, f'{old!r}|{new!r}'

def main():
    import unreal
    ML = unreal.MaterialEditingLibrary; EA = unreal.EditorAssetLibrary; say = lambda *a: print('SL', *a)
    J = json.load(open(HERE + '/gloss.json', encoding='utf-8')); s = os.environ.get('SL_GLOSS') or J['use']; off = s == 'off'
    W = wanted(J, 'soft' if off else s); done = 0; missing = []; wrong = []
    for n, vals in W.items():
        p = f'{DST}/MI_{n}'; m = unreal.load_asset(p) if EA.does_asset_exist(p) else None
        if not m: missing.append(n); continue
        if SPEC in vals:
            b = m.get_base_material()
            if SPEC not in [str(x) for x in ML.get_scalar_parameter_names(b)]:
                if off: vals = {k: v for k, v in vals.items() if k != SPEC}
                else:
                    e = ML.create_material_expression(b, unreal.MaterialExpressionScalarParameter, -400, -200); e.set_editor_property('parameter_name', SPEC); e.set_editor_property('default_value', .5)
                    if not ML.connect_material_property(e, '', unreal.MaterialProperty.MP_SPECULAR): say('SPEC NOT CONNECTED', b.get_name())
                    ML.recompile_material(b); EA.save_loaded_asset(b); say('added', SPEC, 'to', b.get_name())
        touched = False
        for k, v in vals.items():
            v, tag = step(ML.get_material_instance_scalar_parameter_value(m, k), str(EA.get_metadata_tag(m, 'SLGloss' + k)), None if off else float(v))
            if v is None: continue
            ML.set_material_instance_scalar_parameter_value(m, k, v); touched = True
            EA.set_metadata_tag(m, 'SLGloss' + k, tag) if tag else EA.remove_metadata_tag(m, 'SLGloss' + k)
            if abs(ML.get_material_instance_scalar_parameter_value(m, k) - v) > 1e-5: wrong.append((n, k))
        if touched: ML.update_material_instance(m); EA.save_loaded_asset(m, False); done += 1
    say('gloss', s, 'materials changed', done, 'of', len(W), '| missing', missing, '| did not take', wrong)

if __name__ == '__main__': main()
