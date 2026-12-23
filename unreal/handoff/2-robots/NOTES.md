# Lane 2: robots and moving parts. First version built by lane 5; the second version (below) is written, not built.

## Second version: clear air, and a wall round the rack conveyor
Only `SLRobots.cpp` changed in the game code. Copy everything in `next/` over the files in `handoff/2-robots`.
- **Bottles through necks:** turning the 8 bottles upright in front of the rack swung their bases into the necks. The arm now stands 5 cm further back with level bottles (`ArmLift` .75) and pulls back up to 12 cm more only while it turns them (steps 2 and 10). Step order and times are the same.
- **Rack frame:** the front frame of a rack hole is 3 mm narrower than a bottle. Carried bottles are 8% thinner (not shorter) until they are through it, then back to full width inside the hole.
- **Wall:** 3 unseen boxes, 5 m high, `RackConveyorWall1..3`, along the whole track, as the browser's 39 boxes. They block Pawn and Camera only. They do not move, so racks cannot push or trap the lead.
- `check_robots.py` now measures the air (about 2 minutes); `check_robots.py --before` measures the old path. `clearance.py` belongs to it.

| Least air, cm | Before | After |
|---|---|---|
| Unload: carried bottles to bottles in racks | -7.0 | 4.5 |
| Load: the same | 6.8 | 6.8 |
| Both: carried bottles to rack frame | -0.3 | 0.8 |
| Lane 5's neck measure (inside a carried bottle) | 5.0 | 6.3 outside |
| Robot head to its own arm (nearest points) | 3.7 | 3.0 |

## What is here
- `SLRobots.h/.cpp`: the rack conveyor (6 unload slots, 6 load slots, 2 turns), racks of 40, both arms (16 steps, two-bone reach), the 3 conveyor motors. Racks, their bottles and the 223 rollers are drawn in code.
- `SLRobotsMoving.h/.cpp`: drawing only. Decapper claws, sniffer head and kicker, leak tester, filler, reject kicker, belt pictures, lamps, tank levels, ceiling fans, hopper caps, caps on the overhead conveyor. Reads lane 1's phases from `SLLine.h` when it is there.
- `static_out.json`: 79 names. 249 copies become movable actors, 953 are left out because the code draws them.
- `check_robots.py`, `clearance.py`: the check without Unreal.

Watcher eye and pallet cap boxes: lane 3 moves them (ball, two lids, CapBox). Nothing of them is here, and no name is in both lists. `WatcherEye_Lamp` is moved or lit by nobody; lane 3 adds a red light there but the lens itself stays dark.

## Lane 5: to bring in
1. Copy the 4 code files. Add `"AssetRegistry"` to Build.cs (used to find meshes by the name after the number, anywhere under `/Game/ShiftLead/Plant`). For a packaged game, that folder must be in "Additional Asset Directories to Cook": nothing in the map may refer to some of the meshes.
2. Apply `static_out.json`.
3. Material wish, `M_Solid`: a scalar `ScrollU`, default 0, added to U of the coordinates of both `Picture` and `NormalPicture`. Without it everything works but the belts look still.
4. `ChainBelt_002` (washer chain bed) has no picture, so its movement cannot be seen. Give it the picture of `ChainBelt`.
5. Lane 1's `SLLine.h` is found by itself. Without it the unload arm waits over the belt holding 8, and the load arm waits empty.

## Stand-ins and choices
- **No forklifts yet.** A new rack of 40 empties appears at the start of the infeed leg (-470, 2050) and rolls in. A finished rack rolls to the end of the outfeed leg (1880, 2050) and is taken away; `RacksShipped` goes up there. Both wait until the camera looks elsewhere, at most 8 s.
- A load rack may leave part-full if empty racks are stuck behind it and the load arm has nothing to do (as in the browser). In the check: 1 or 2 a shift.
- Set-down bottles are plain; lane 1 makes them smelly, leaking and so on. All empties in racks show a cap, so one without an old cap loses it on being set down.
- A motor breaks by itself at 1.6 / 270 a second x line speed x (1 + .25 n) x overtime 1.4 x maintenance x luck, n = shift - 1, at most 8. Only while all machines and motors run and `Calm` is 0. The calm time is lane 3's, so without lane 3 (Calm stays 20) none breaks.
- `MotorDown[k]` may be set by lane 3 (chat); words and sound come from whoever breaks it.
- The belt picture runs at 1 m/s x line speed; at the real speed it would flicker.
- An arm carries what is left of a rules step into its next move, so the trip is 4.6 s; the browser loses it and is about 3% slower.

## Left out
Smoke over a broken motor, spilled caps on the floor round a full scrap bin, chains under the turn tables, the capper wheel and the washer pusher (not separate meshes), screens on machines, the forklifts.

## Pivots (Unreal cm)
| Piece | Place | Moves |
|---|---|---|
| Robot_Turntable | (100 or 1500, 1095, 105) | turns about Z |
| Robot_LowerArm | z 187 | 125 long, turns about X |
| Robot_UpperArm | end of the lower arm | 145 long, turns about X |
| Robot_Wrist, HeadTurn, Head | end of the upper arm; head 55 under the wrist | HeadTurn about Z, Head tips about X |
| RackPusher_Row_1..5 | (100, 1361), z 67.7 + 35 per row | toward the robot |
| Decapper Carriage, Claw1..3 | (-1640, 525, 220); y 485 / 525 / 565, z 198 | +62 x, claws -28 z, fingers lean .45 rad |
| SamplingHead / KickerPlate | (-492.5, -140, 215) / (-516.5, -210, 120) | -35 z / +42 x |
| Leak tester Pusher / HeadCarriage | (-1830.5, -850) / (-1767.5, -850) | 42 across / -24 z |
| Filler Pusher_001 / HeadCarriage_001 | (1563, -800) / (1500, -800) | same |
| Reject Kicker | (1530, 300, 128) | 50 along its own y |
| PickZone_SplitterPaddle / StopPin | (1517.5, 780.5) / (1500, 763.5, 145) | .5 rad / -25 z |
| CeilingFan_Rotor | its own middle | .9 rad/s about Z |

## Numbers from check_robots.py
- Shoulder to wrist .750 to 2.123 m; the bones allow .200 to 2.700. The upper arm always ends at the wrist.
- Plain trip 4.62 s for 8 at 1x (wanted 4.6). Trips for the top row take longer, up to 5.90 s (unload), and a rack change up to 8.40 s (load). Average 4.88 / 4.92 s = 98 / 97 bottles a minute.
- Every rack 8 8 8 8 4 4 = 5 trips.
- 270 s, robots alone: 440 out, 440 in, 10 racks shipped. At 1.6x: 704 out, 688 in, 16 shipped. Never two racks in one place.
- The check is a copy of the C++ rules in Python with a made-up line. It does not prove the C++ builds, nor the look.

## Checks for lane 5
| Do | Expect |
|---|---|
| `SL.Pieces` in the console after play starts | "Found 224 Of 224 Moving Pieces" |
| Log | no "SLRobots: No Mesh Called" |
| Before a shift | 7 racks: 6 with 40 empties, 1 empty at the load robot (1500, 1300). Unload arm over the belt |
| Lane 2 alone, `StepFor(60)` | `SLRobotMotion().Step[0]` = 14, `Held[0]` = 8, `Step[1]` = 14, `Held[1]` = 0 |
| With lane 1, 1x | one set-down each 4.6 s or longer, `Held` never over 8 |
| Set `MotorDown[1]` true | straight section stops, lamp at (711, 1184) blinks red, motor shakes; a fix with Motor = 1 starts it |
| Arms seen from the side | no gap at elbow or wrist, bottles hang under the head and lie level in the rack |
| `FSLRobotEyes`, 100 s | necks inside a carried bottle: 0 times, deepest about -6 cm. Let it skip components named `RackConveyorWall...`: the arms reach through those on purpose |
| Walk or sprint at the racks from (900, 1000) toward +Y | the lead stops with its middle at y 1160 (radius 45), also between racks and when jumping |
| Walk along x -320 in the U, or round the lane ends | never pushed, never stuck; middle no nearer than x -330 |
| Belts, once `ScrollU` is in | chains run the way the bottles go, also in both bends at (-492, 5) and (-637, -430), which are laid backwards |

## Wishes
- Shared header: nothing needed. `SLShift::SetCloseUp` already covers a motor close-up.
- Lane 1: keep the next bottles out of the pick zone about .3 s after `bPickTaken`, until the head has lifted clear. `SLRobotMotion().bPickHold` says when.
- Lane 1: `bOldCap` false bottles make a cap vanish at set-down (see above).

## Engine calls to watch when compiling
`IAssetRegistry::ScanPathsSynchronous` and `GetAssetsByPath` right at play start · `UInstancedStaticMeshComponent::AddInstances` / `BatchUpdateInstancesTransforms` each time racks move (up to about 400 copies; if slow, this is why) · `CreateDynamicMaterialInstance` on about 130 lamps · `SetMobility` on actors that are not Movable yet · local names that hide others, if the build treats that as an error.
