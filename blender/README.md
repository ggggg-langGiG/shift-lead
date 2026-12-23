# Blender models

New versions of everything in the game, made in Blender. They are **not in the browser game yet**. They're here so the game can be built in Unreal Engine later, with every part ready.

The ten cars are new too. So are the people: the shift lead, the crew character (blue or green vest) and the forklift driver.

## Where things are
| folder | what's in it |
|---|---|
| [`jug`](jug) · [`rack`](rack) · [`washer`](washer) | the water jug, the bottle rack, the bottle washer (pictures in [`photos`](photos)) |
| [`robots`](robots) | the robot, its belts, the rack conveyor, the robot-head close-up |
| [`caps`](caps) | decapper, sniffer, capper, cap hopper, cap conveyor, cap boxes and pallet |
| [`cabinets`](cabinets) | leak tester, filler, visual window, reject lane, and their close-ups |
| [`conveyors`](conveyors) | bottle belts, fences, crossover stairs, safety rail, floor markings |
| [`smallparts`](smallparts) | motors, sensors, control panels, lights, the motor close-up |
| [`vehicles`](vehicles) | forklifts (with the driver's cab) and the powered pallet jack |
| [`cars-suv`](cars-suv) (the lead's) · [`coupe`](cars-coupe) · [`sport`](cars-sport) · [`offroad`](cars-offroad) · [`pickup`](cars-pickup) · [`sedan`](cars-sedan) · [`wagon`](cars-wagon) · [`minivan`](cars-minivan) · [`hatchback`](cars-hatchback) · [`compact`](cars-compact) | the ten cars, our own designs ([all on one picture](plan/photos/all-ten-cars.jpg)); where they park: [`plan/cars-in-the-lot.json`](plan/cars-in-the-lot.json) |
| [`people`](people) | shift lead, crew character, forklift driver, each with a skeleton and motions: standing, walking, running, driving, pushing a button, carrying ([line-up](people/photos/all-people-line-up.jpg)) |
| [`dock`](dock) | truck, trailer, dock doors, levelers, pallets |
| [`baler`](baler) | baler and its close-up, bales, bins, cart |
| [`plantprops`](plantprops) | extinguisher, step stand, hand jack, signs, posters, time clock, small things |
| [`building`](building) | the production hall as a kit, and the hall put together |
| [`warehouse`](warehouse) | the warehouse: racking, openings, walls, signs, storage spots |
| [`outside`](outside) | entrance, smoke area, parking lot, lights |
| [`landscape`](landscape) | pine woods, rocks, grass, ground, hills, clouds (the rocks and grass tufts are extra: the browser game has none) |
| [`plan`](plan) | **no models: how to put it all together** (see below) |

Except for the first row (whose notes are below), every folder has `photos/` (old next to new), `parts.json` (what each part is, its size, what moves and how), `.glb` files (light, for a browser) and one `...-source.blend` (detailed, for Unreal).

## Building it in Unreal: start here
1. Read [`plan/HOW-THE-GAME-WORKS.md`](plan/HOW-THE-GAME-WORKS.md): every rule, timing, breakdown, close-up, control and design rule.
2. [`plan/layout-real-line.json`](plan/layout-real-line.json): where every machine, belt, door, lane and prop stands. `building`, `warehouse`, `outside` and `landscape` have their own `layout.json`, and `robots` has `placement.json`. [`plan/whole-plant.blend`](plan/whole-plant.blend) is the plant already put together from these parts (pictures in [`plan/photos`](plan/photos)), made by `plan/scripts/assemble.py`.
3. [`plan/MODEL-LIST.md`](plan/MODEL-LIST.md): every object and which folder it's in.
4. Export from the `.blend` files (they hold the detailed versions), 1 unit = 1 m. Location: X = x·100, Y = z·100, Z = y·100 cm; yaw = −rotY in degrees. **Bring in one machine and one sign first and check the sign reads the right way round** before placing the rest. None of this has been tried in Unreal yet.
5. Parts named `LIVE_...` mark where the game itself draws something (jugs, text, lights); `PLACE_...` marks where a part from another folder goes.

## Notes for whoever uses these
- Colours: the browser game reads its hex colours as linear numbers, so the models' base colours are hex/255 directly. Pictures the game draws itself are normal sRGB.
- **Jug:** `jug-hi` holds body, cap, water and dirt as separate objects: show only the ones a state needs. Caps are always white; the tab tears up at 45 degrees, then on round under the rim (`caps/cap.glb`, `cap-pulled.glb`). Mid and lo are up to 6 mm wider at their corners, about 3 mm too much for a rack hole at .85 scale: trim before use in racks. Lo is always drawn with its cap.
- **Rack:** posts have a 20 mm stacking pad. In the browser game leave `RACK_H` at 1.92.
- **Washer:** one 20 m piece. In the browser game it goes on the first washer section at x +7.5. Moving or changing parts: `ChainBed`, `LevelFill_*`, `LevelRings_*`, `WindowGlass`.
- **Forklift:** the forks now go into the rack's pockets. In the browser game use `FK_PKLO` .094 and `FK_PKHI` -.056.
- Files called `make_*.py` rebuild the models; no hand work is needed.
