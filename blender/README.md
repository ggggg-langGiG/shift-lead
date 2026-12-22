# Blender models

New versions of the game's objects, made in Blender. They are **not in the game yet**. The browser game uses the light `.glb` files; the detailed `.blend` files are the originals, for the Unreal Engine version later.

## Photos
**Jug** (old left, new right)
![Jug, old and new](photos/jug-old-vs-new.png)
**Rack** (old left, new right)
![Rack, old and new](photos/rack-old-vs-new.png)
**Washer** (old on top, new below)
![Washer, old and new](photos/washer-old-vs-new.png)
![Washer window](photos/washer-window.png)

More pictures are in [`photos/`](photos).

## Files
| object | browser game | original (Unreal) | script that makes it |
|---|---|---|---|
| Jug | `jug-hi` (close up), `jug-mid` (on the belt), `jug-lo` (stored racks) | `jug-source.blend` | `make_jug_set.py` |
| Rack | `rack-hi` (near), `rack-lo` (far) | `rack-source.blend` | `make_rack.py` (shape in `rack_geo.py`) |
| Washer | `washer.glb` | `washer-source.blend` | `make_washer.py` (`--hi` for the original) |

Sizes are real metres, same size and place as the game's own version.

## Notes for whoever puts them in the game
- three.js r128 reads the game's hex colours as linear numbers, so the browser colours are hex/255 directly. Unreal may want darker values.
- **Jug:** `jug-hi` holds body, cap, water and dirt as separate objects: show only the ones a state needs. The game's see-through edge effect (`jugEdge()`) goes on the body. Mid and lo are up to 6 mm wider at their corners, which at .85 scale is about 3 mm more than a rack hole: trim before use in racks. Mid has a closed top, lo is always drawn with its cap.
- **Rack:** use the GLB's own material; drop the two painted pocket boxes. Posts have a 20 mm stacking pad; leave `RACK_H` at 1.92. Forks ride 5 to 55 mm under the rack today, which open pockets show: lower the rack on the forks (`FK_PKLO`/`FK_PKHI`).
- **Washer:** one 20 m piece, goes on the first washer section at x +7.5. Bottles, spray, lamps, screen and signs stay the game's own (`LIVE_` empties mark their places). `ChainBed`, `LevelFill_*`, `LevelRings_*` and `WindowGlass` are the parts that move or change. Not seen mirrored yet.
