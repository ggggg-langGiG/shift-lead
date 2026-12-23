# 7 Gloss: written, checked with a stand-in for Unreal, never run in Unreal

- `gloss.json` new roughness for 169 materials in 5 groups, "soft" and "medium"; `gloss.py` applies or puts back; `materials.csv` all 379 materials with today's values, copies, square metres; `gloss_shots.txt` the same four spots as `gloss_before_1..4`.
- No material has a roughness picture. `Rough` is the whole roughness. If lane 8 adds one: Rough x picture, picture averaging 1.

## Run
1. `SL_GLOSS=soft bash tools/ue.sh ../handoff/7-gloss/gloss.py gloss` then expect `materials changed 169 of 169 | missing [] | did not take []`. The first run adds a `Spec` number to M_Solid (default .5 = engine default) and compiles it once.
2. `RES=2560x1440 bash tools/window.sh handoff/7-gloss/gloss_shots.txt`, compare with `gloss_before_*`. Then the same with `medium` (rename the pictures first: same names).
3. `SL_GLOSS=off` puts every old value back exactly (the unused `Spec` node stays, at .5).
4. Keep it: set `"use"` in gloss.json, and make the last line of `tools/import_assets.py`:
   `if SET == 'full': import runpy; runpy.run_path(R + '/handoff/7-gloss/gloss.py', run_name='__main__')`

## Why the floor shows no lamps today
Worked out from the engine's own highlight formula, for the camera at 2.2 m (an estimate, not a picture). Bright spot of the lamps against the floor's own brightness:

| Floor | Bright spot | Rays traced |
|---|---|---|
| .52 (now) | 10% | none |
| .32, Spec .7 (soft) | about 30% | 80% |
| .26, Spec .8 (medium) | about 50% | all |
| .20 | 64%, or 87% with Spec .8 | all; starts to look wet |

- The streaks come from the 36 spot lights' own highlight, which has no noise. Only one lamp in four has a light, so only one in four makes a streak.
- The lamp faces glow at 1.0, while the light under them equals a face of about 600. Reflected in the floor they add under 1%. No Lumen setting changes that; only a brighter face does.

## Lamp faces in Lumen reflections
- Already in place: Lumen reflections on; the lens is part of a mesh larger than `r.LumenScene.SurfaceCache.MeshCardsMinSize` (10); two-sided, so it is caught from below. Lamps on screen are also found by the screen rays.
- `GlowPower` on `MI_WarmLamp_002`: 1 now. Try 10: worked out as about 5% more light in the hall, a whiter face and more bloom, so it touches "brightness stays": ask first. Above 40 is cut off by `r.Lumen.Reflections.MaxRayIntensity` (40).
- `emissive_light_source` = True on the HighBayLight parts (default False): keeps lamps in Lumen's scene past about 60 m. Little gain in this hall, almost free.
- `r.Lumen.TraceMeshSDFs` 0 now: off-screen lamps come from a coarse 20 cm grid. 1 is sharper but dear with this many overlapping pieces. Not needed at these roughnesses.
- Ray tracing hardware: `r.RayTracing=True` in the ini (now 0, restart, shaders compile again), then the post-process `lumen_ray_lighting_mode` = HIT_LIGHTING_FOR_REFLECTIONS. Best reflections, highest cost. Last resort.

## Light size
Lens radius is 37 cm (`source_radius` 35 now). 37 is exact; the worked-out difference is nil. Do not go larger. `soft_source_radius` stays 0 on the lamps. The size only shows as a disc on bottles and glass; on floor and steel the roughness sets the streak's shape.

## Noise at roughness .2 to .45
Rays are traced fully below .30, fade out to .40, none above (`LumenMaxRoughnessToTraceReflections` .4, `r.Lumen.Reflections.RoughnessFadeLength` .1). Steel at .40 therefore has no ray noise. Costs are expectations, not measured. Try in this order:

| Setting | Now | Try | Cost |
|---|---|---|---|
| post-process `lumen_reflection_quality` | 1 | 2 (5 to 10 blend samples) | small |
| `r.Lumen.Reflections.Temporal.MaxFramesAccumulated` | 12 | 24 | none; reflections trail moving things more |
| `r.Lumen.Reflections.BilateralFilter.NumSamples` | 4 | 8 | small |
| `r.Lumen.Reflections.DenoiserTonemapRange` | 10 | 5 | none; dims bright glints in rays |
| post-process `lumen_max_roughness_to_trace_reflections` | .4 | .3 | saves time; soft floor then has no rays and no noise, keeps the lamp streaks, loses mirrored columns |
| `r.Lumen.Reflections.DownsampleFactor` | 1 (Epic) | 2 only if too slow | a quarter of the rays, more noise |

Leave `r.Lumen.Reflections.SmoothBias` (0) and `SpecularScale` (1). Put cvars in DefaultEngine.ini `[SystemSettings]`: that outranks the quality presets. Post-process ones go in the `dict(...)` in `light_plant.py`.
The main cost is that the floor, untraced today, starts tracing: measure with `tools/fps.sh` before and after.

## Look out for
- Painted floor lines are see-through materials: they get lamp streaks but no traced reflections, so they may look flatter than the floor.
- Bottles go from .06 up to .18 / .13 on purpose: a wider, softer glint in place of sparkling specks. If they look dull, use .10. `r.Lumen.TranslucencyReflections.FrontLayer.Enable` (0) =1 mirrors the hall in the front bottle layer, at a real cost.
- Left alone on purpose: robots' bare metal, rollers, chains, chrome (already .20 to .36 and very metallic), dark roof steel, windows, trailers.
- Seen in `gloss_before_1` and `_3`: "[VSM] Page Pool overflow", missing shadows. `r.Shadow.Virtual.MaxPhysicalPages` is 4096 at Epic; the next preset uses 8192 (more video memory). Not part of this job.

## "strong" (in use now)
The user asked for shinier. "strong" = floor .13/.15, lane coat .19, floor paint .18 (Spec 1), steel .29 to .36, paint .24 to .40, bottles as in medium. The smoother floor gathers the light, so the floor lights in `tools/light_plant.py` went down: SL_SHINE .1 (was .55), reach 40 m, cone 86. `medium` needs SL_SHINE .55, SL_SHINE_REACH 3000, SL_SHINE_CONE 80 again. Reflection rays stop at roughness .28 (`DefaultScalability.ini`, was .34): same look, .8 ms cheaper.
