# Lane 4: screens and close-ups. Written, not built.

Nothing here has been compiled or run. Checked only by reading: engine calls against the 5.9 headers, brackets, games against section 10.

## What is here
- `SLScreens.h/.cpp`: top bar, info boxes, alerts, "!" markers, prompt, crosshair, write-up card, start card, pause menu, settings, controls, saves, credits, Panels drawer, report card with shop. Slate in C++, no assets. Drawn for 1920 x 1080; the engine's interface scale does the rest (1280 x 720 = 0.667).
- `SLMini.h/.cpp`: the close-up framework and the eight games (unload and load share one). Stage at Z -20000 cm, lighting channel 1, own lights, fixed exposure like the hall.
- Both register at order 40. Lane 3's functions are read from `SLShift.h`. Without it: no menus or HUD, but the close-ups still open from the console.

## Lane 5: to bring in
1. Copy the 4 code files. Your Build.cs already lists everything needed ("AssetRegistry" is used to find plant meshes by name).
2. Project Settings, UI: leave the DPI curve as it is (shortest side, 720 = 0.667, 1080 = 1).
3. For a packaged game, always cook `/Game/ShiftLead` and `/Engine/BasicShapes`: they are loaded by path.
4. In the editor's play window Esc stops the game. Test Esc in a standalone window.

## Section 10 as a checklist (done = written)
| Section | Done | Left out or different |
|---|---|---|
| 10.1 common | 0.12 s fades; 38 degree view; shift keeps running; click, 1-9, Enter; result line 1.6 s, click or key skips; Esc / WASD leaves with nothing applied; random each time; count formula; harder from shift 3 | WASD cuts back at once, Esc fades. View widens up to 36 degrees half-angle when the panel would cover the game |
| 10.2 visual | 1 to 3 bottles, first in `Held` first; 8 kinds of trash, stickers, smell plume; mark / unmark; Enter; false trip; harmless water | A bad bottle in the first 3 of `Held` is always shown, so nothing is missed unseen. Bad bottles come only from the bottle data |
| 10.3 slots | 12 slots; short, between, tipped (max 5); 0.22 s; yellow Restart; tells you when one is wrong; filler proof 1.3 s; leak mode with red lamps, 0.45 s pull | - |
| 10.4 decapper | 3 bottles, cap on, crooked, tamper ring from shift 3; 0.55 s claw; restarts by itself | - |
| 10.5 reject | up to 9 from `Held`; no cap or crooked; 0.25 s; goes back by itself; more landed; hopper empty | Which cap is crooked is rolled here, not on the line. Empty lane: does not open |
| 10.6 robots | 4 x 2 head; crooked or dropped (max 4); drag, arrows, wheel; 1-8; arm swings back | No panel while playing, as in the browser |
| 10.7 dose | Y pipe; 1 / 2 / 3 and green button; 1.4 s + 0.35 s; lit under 35%; leaving mid-pour counts | Tubs show their own level; the real tanks jump to 100% when the fix is applied |
| 11.1 motor | 4 bolts, cover, belt or chain, coupling, debris, overload reset; 2 at once on later shifts; never the same as last time; cover and bolts back; runs 1.1 s | "Hard" flag: see wishes |

## Checks, with expected numbers
Console. `SL.Mini <game> solve` opens a close-up and does the right clicks itself, one every 0.3 s; it works between shifts too. Games: unload decap leak leaker visual fill reject load dose motor0 motor1 motor2.
| Do | Expect |
|---|---|
| start the game | start card, pointer showing, no shift running |
| `-SLAutoStart` on the command line, or `SL.Start` | clock 6:00 PM, quota 0 / 185, pointer gone |
| `SL.Screen start / pause / controls / settings / saves / new / credits / report / drawer / none` | each page; nothing cut off at 1280 x 720 and 1920 x 1080 |
| `SL.Mini decap solve` | 1 to 3 caps go left into the red bin, "Caps Pulled. Decapper Restarted.", back in the hall after about 4 s |
| `SL.Mini visual` | 3 bottles; 1 has trash or a sticker, 2 a yellow-green plume, 3 is clean |
| `SL.Mini visual solve` | "Good Call! Line Released.", 2 bottles pulled |
| `SL.Mini fill solve`, `leak solve`, `leaker solve` | "Slots Clear..." twice, then "Leaker Pulled. Leak Tester Restarted." |
| `SL.Mini reject solve` | 6 bottles capped and pushed back |
| `SL.Mini unload solve`, `load solve` | "Unload / Load Robot Restarted." |
| `SL.Mini dose solve` | both tubs 100% after 1.75 s, "Washer Dosed" |
| `SL.Mini motor1 solve` | "Motor Running Again!" in about 10 s |
| in a shift: `SL.Fault 1`, walk up, E, solve by hand | `Fixes` gets one entry (Station Decap, CapsPulled 1-3), machine Ok, "!" gone |
| same, but Esc | no fix, machine still down, log "Left The Decapper For Now..." |
| dose, press 1, then W at once | chemical wash 100%, rinse unchanged |
| look at any stage | bright, even, no haze, no hall light. Too dark or bright: the three candela numbers (150, 55, 42) in `FStage::Build` |
| hall after closing | fog and picture exactly as before |

## For the other lanes
- Lane 1 and 2: take a fix as soon as it is in `Fixes`. `bCloseUp` stays true for up to 1.9 s after that, while the result shows.
- Lane 1: put the bottle that tripped the window first in `Held`.
- Graphics: Low / Medium / High = engine quality 1 / 2 / 3. Auto starts at 3 and steps down under 45 FPS.

## Left out
Minimap, radio wheel and role picker (as asked). Also: layout editor in the drawer, start view from the air, red ring on the floor under a broken machine, "Outfeed Backed Up" and warehouse lines (nothing in the shared state says so), pausing by itself when the window loses focus. Mute works on the whole game; the music and effects sliders are saved but change nothing until there are sounds. New Game, Save and Load work only between shifts, because lane 3 refuses them during one.

## Wishes for the shared header
- `bool MotorHard[3]`: a motor broken by chat cannot be made harder now.
- A way to end or drop a running shift, so New Game works from the pause menu.
- A flag for "the outfeed is backed up", and a crooked-cap flag on `FSLBottle`.

## Engine calls to watch when compiling
- `FSlateRoundedBoxBrush(Colour, Radius)` with two arguments: several overloads.
- `SCanvas` slot `Position` / `Size` from lambdas, and `TAttribute<float>::CreateLambda` given a named lambda.
- `UInstancedStaticMeshComponent::AddInstances` before the first frame.
- Names that hide a class member are errors in this engine version (C4458). I looked for them by eye.
- After leaving with W held, walking should go on by key repeat. If not, press W again.
- `EngineShowFlags.SetFog / SetAtmosphere` on the game viewport while a stage shows.
