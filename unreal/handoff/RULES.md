# Shift Lead in Unreal: who does what

Root folder: `C:/Users/justi/Desktop/Shift Lead Unreal`. The owner is new to coding. Real rules: `shift-lead/blender/plan/HOW-THE-GAME-WORKS.md` ("the spec"); exact places: `shift-lead/blender/plan/layout-real-line.json`; when unclear, the browser code in `shift-lead/js/`. Section 26 of the spec must stay true.

## The one hard rule (the owner's words, in short)
Only lane 5 may open or run Unreal: UnrealEditor, UnrealEditor-Cmd, UnrealBuildTool, Build.bat, RunUAT, `tools/ue.sh`, `tools/shoot.sh`, `tools/play.sh`. Lanes 1-4 never run any of them, and never write in `ShiftLeadGame/`. They hand over files; lane 5 brings them in, one lane at a time.

## Lanes (write only in your own folder)
| Lane | Folder | Owns |
|---|---|---|
| 1 Line | `handoff/1-line` | belt path, bottles, decapper, sniffer, leak tester, visual, washer, filler, capper, reject lane; drawing the bottles; spec 4, 5, 6 |
| 2 Robots | `handoff/2-robots` | rack conveyor, racks, both robot arms, the 3 motors, and every visible moving part: claws, heads, pushers, chains, lamps, fans, cap feed; spec 7, parts of 6, 11.1, 12 |
| 3 Shift | `handoff/3-shift` | clock, quota, faults, morale, supplies and bins, chaos, watcher, pay, shop, save, and the player character with camera, E and belt hop; spec 3, 8, 9, 13, 14, 15, 20, 24 |
| 4 Screens | `handoff/4-screens` | on-screen info, start / pause / report / shop screens, Panels drawer, and the close-up mini-games; spec 10, 21 |
| 5 Unreal | `handoff/5-unreal`, `ShiftLeadGame`, `tools`, `build` | bringing it all in, compiling, testing |
Not now: crew, forklifts, intro, tutorial, radio, layout editor.

## Code
- C++ for Unreal 5.9, module `ShiftLeadGame` (macro `SHIFTLEADGAME_API`). Everything meets in `handoff/0-shared/SLShared.h`: read it first, never edit or copy it. Include it as `"SLShared.h"`.
- Each lane is an `ISLSystem`, registered with `SL_REGISTER`. It must work (do nothing harmful) when other lanes are missing, because they arrive one at a time. Write only the state your lane owns; the comments in the header say who.
- No Blueprint or asset files: build screens in C++ (Slate or UMG in code), load assets by path. File names start with your prefix: `SLLine`, `SLRobots`, `SLShift` / `SLPlayer`, `SLScreens` / `SLMini`. At most a handful of files. All in one flat folder: no two files share a name.
- No compiler is available to lanes 1-4. Check every engine call against the headers in `C:/Users/justi/Epic Games/UE_5.9/Engine/Source` before using it. Never say something compiles or works: say it is written and unbuilt.
- Every word on screen starts with a capital letter. No brand names.

## Pieces already in the map
- Meshes: `/Game/ShiftLead/Plant/SM_####_Name`. Every placed copy, with group, Unreal cm location, quaternion (x, y, z, w) and scale, is in `build/full/plant.json` under `places` = `[group, mesh, loc, quat, scale, tint]`. Game (x, y, z) m = Unreal (x*100, z*100, y*100) cm, yaw = -rotY degrees. Lane 5 is re-importing the new hopper and scrap bin, which can change the 4-digit numbers: refer to pieces by the name after the number.
- Copies stand as instances and cannot move. For any piece your lane moves, or draws itself, add it to `static_out.json` in your folder: a list of `{"group": , "name": , "why": , "mode": "actor" | "remove"}`. `actor`: lane 5 stands each copy as its own movable StaticMeshActor tagged `SLPart`, `<Name>`. `remove`: lane 5 leaves it out because your code draws it.

## Handing over
When done, your folder holds: the `.h` / `.cpp` files, `static_out.json` if needed, and `NOTES.md` (what it does, what is left out, wishes for the shared header, engine calls you were unsure of, and exact checks for lane 5 with the expected numbers). Finish with a short report. Do not commit, push, install or download anything.
