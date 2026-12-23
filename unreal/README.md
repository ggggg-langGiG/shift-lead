# Shift Lead in Unreal Engine 5.9

The first playable version: the whole plant from `blender/`, with the line, robots, shift, menus, mini-games and sound effects running in C++.

## Play it
- On Justin's PC: double-click `Play Shift Lead.bat`. To quit, press Esc and close the window with the X. The game saves between shifts only.
- Or open `ShiftLeadGame/ShiftLeadGame.uproject` and press Play (there, a real Esc stops play instead of opening the pause menu).

## What is where
- `ShiftLeadGame/`: the Unreal project. Start map `/Game/ShiftLead/Lvl_Plant`. The code is in `Source/ShiftLeadGame/`:
  `SLShared` (what the parts share), `SLLine` (belts, machines, bottles), `SLRobots` (arms, racks, moving parts), `SLShift` and `SLPlayer` (shift rules and the character), `SLScreens` and `SLMini` (menus and mini-games), `SLSound`. The `SLTest` files hold test commands and are left out of shipping builds.
- `handoff/`: the rules the parts were written to, notes and test commands for each part, and checks that run outside Unreal. The code itself is only in `Source/`.
- `handoff/*/static_out.json` and `lanes-in.txt`: which still pieces the map leaves out because the code moves them.
- `tools/`: export from Blender, import, build the map, light it, compile (`build.sh`) and test. Paths inside are for Justin's PC.
- `build/full/plant.json`: where every piece goes. `build/shots/final_*.png`: how it looks.

## After a fresh download (not tried on a clean copy yet)
1. Run `tools/restore_starter_files.sh`: Epic's starter files, such as the mannequin, are not on GitHub.
2. Compile with `tools/build.sh`. This needs Visual Studio Build Tools 2022 with C++.
3. Run `bash tools/ue.sh setup_walk.py walk`.

The exported `meshes.glb` and textures are not here either; `tools/export_plant.py` makes them again.

## Not in yet
Crew and helper, forklifts, baler, smoke breaks, opening scene, tutorial, music and radio, minimap, role picker, layout editor.

## Known problems
- The lead is Epic's grey mannequin.
- Racks appear and vanish at the conveyor ends, because there are no forklifts yet.
- The camera can sit behind thin posts.
- Flat trash in the bottom of a bottle is hard to see in the visual inspection.
- The Music slider only saves its value. There is no Quit button.
- Uses the lighter `.glb` models, so some sign letters are slightly rough.
- Not checked: a packaged game.
