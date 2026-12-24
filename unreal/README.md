# Shift Lead in Unreal Engine 5.9

The first playable version: the whole plant from `blender/`, with the line, robots, shift, menus, mini-games and sound effects running in C++.

## Play it
- Without Unreal, on any 64-bit Windows PC with a good graphics card: get `Shift-Lead-Windows.zip` from the `game-download` branch, unzip it, open `Shift Lead.exe`.
- On the PC it was made on: double-click `Play Shift Lead.bat`. It opens full screen. To quit, press Esc and click Quit Game. The game saves between shifts only.
- Or open `ShiftLeadGame/ShiftLeadGame.uproject` and press Play (there, a real Esc stops play instead of opening the pause menu).

## What is where
- `ShiftLeadGame/`: the Unreal project. Start map `/Game/ShiftLead/Lvl_Plant`. The code is in `Source/ShiftLeadGame/`:
  `SLShared` (what the parts share), `SLLine` (belts, machines, bottles), `SLRobots` (arms, racks, moving parts), `SLShift` and `SLPlayer` (shift rules and the character), `SLScreens` and `SLMini` (menus and mini-games), `SLSound`, `SLPeople` (how people move), `SLFloorPeople` (who stands on the floor), `SLPeopleLight` (soft light on people). The `SLTest` files hold test commands and are left out of shipping builds.
- `handoff/`: the rules the parts were written to, notes and test commands for each part, and checks that run outside Unreal. The code itself is only in `Source/`.
- `handoff/*/static_out.json` and `lanes-in.txt`: which still pieces the map leaves out because the code moves them.
- `tools/`: export from Blender, import, build the map, light it, compile (`build.sh`) and test. Paths inside are for the PC it was made on.
- `build/full/plant.json`: where every piece goes. `build/shots/final_*.png`: how it looks.

## The people
Four men, each with his own face: the shift lead (you), the coworker (green vest), the helper (blue vest) and the forklift driver. Their final models and pictures are in `handoff/9-people/faces3/`. `handoff/9-people/NOTES.md` has the light and hair settings, the calmer walk, the import steps and the test result.

## Go back to the game before the new faces
1. Close Unreal and the game.
2. In `ShiftLeadGame/`, delete `Content/ShiftLead/People`, `Source`, `Config` and `Binaries`.
3. Copy the same four folders back from `build/backup-before-faces-final/ShiftLeadGame/`.
4. Leave `ShiftLeadGame/Saved` alone: it holds the career and settings.

Nothing has to be compiled to play. The backup is only on the PC, not in a download. Before compiling again, see the notes in `handoff/9-people/NOTES.md`.

## After a fresh download (not tried on a clean copy yet)
1. Run `tools/restore_starter_files.sh`: Epic's starter files, such as the mannequin, are not on GitHub.
2. Compile with `tools/build.sh`. This needs Visual Studio Build Tools 2022 with C++.
3. Run `bash tools/ue.sh setup_walk.py walk`.

The exported `meshes.glb` and textures are not here either; `tools/export_plant.py` makes them again.

## Not in yet
Crew jobs (the coworker and the helper only stand on the floor), hiring, driving forklifts (one driver sits in a parked one), baler, smoke breaks, opening scene, tutorial, music and radio, minimap, role picker, layout editor.

## Known problems
- Racks appear and vanish at the conveyor ends, because the forklifts do not drive yet.
- The camera can sit behind thin posts.
- Flat trash in the bottom of a bottle is hard to see in the visual inspection.
- The Music slider only saves its value.
- Uses the lighter `.glb` models, so some sign letters are slightly rough.
- The standalone Windows game was tested on one PC only. `handoff/11-standalone/` has the scripts that built it.
- The Credits page inside the game names a car pack and Mixamo from the browser version. `CREDITS.txt` in the download is the correct list.
