# Lane 3: shift and player. Written, not built.

## What is here
- `SLShift.h/.cpp`: the shift (order 10). Clock, overtime, quota, random faults, DownFor, morale, pep talk, cap boxes, chaos, watcher and write-ups, end of shift, pay, shop, save. Lane 4 uses only `struct SLShift` in the header.
- `SLPlayer.h/.cpp`: `SLLead` (character), `SLController`, `SLGameMode`. Keys are read straight from the controller, so no input assets and no Enhanced Input mapping.
- `static_out.json`: the eye's ball and two lids, and CapBox, as `actor`. Without them the game still runs, the eye and boxes just stand still.
- `check_shift.py`: quota, faults, grades, pay (about 35 s).

## Lane 5: to bring in
1. Copy the 4 code files. Modules needed: Core, CoreUObject, Engine, InputCore (all in your Build.cs).
2. World Settings of Lvl_Plant: game mode `/Script/ShiftLeadGame.SLGameMode`. In DefaultEngine.ini also `GlobalDefaultGameMode=/Script/ShiftLeadGame.SLGameMode`.
3. Nothing to assign: mesh SKM_Quinn_Simple and ABP_Unarmed (the ones the starter character uses) load by path. Keep the PlayerStart at (300, -200).
4. Alone (no lane 4): the shift starts by itself after 1 s, yellow text shows the numbers, E on a broken machine fixes it without a close-up.

## Checks, with expected numbers
| Do | Expect |
|---|---|
| `SL.RunShift` (console, lanes 1 and 2 in) | prints the report: Racked about 320 / 185, about 5 to 6 breakdowns plus window trips, Write-Ups 0. Career is put back after. A fault costs no time, supplies stay full, chance events off |
| `SL.RunShift 1.6` | more than 1x, quota still that of the saved shift |
| feet on the floor, walking | speed 650; sprint 1040 cm/s |
| jump | feet about 122 cm high (7 m/s, 20 m/s2) |
| stand at (-1200, 300) cm, look along yaw -90 at the belt (its middle is y 150), `SL.Hop` | "SL Hop: Yes", peak 145 cm, 0.62 s, lands beyond y 65 off the belt; from (-1200, 400) "No". Beside the stairs it is always "No" |
| stairs at (1500, -15) and (-850, 150) | walks up to 213 cm and down |
| `SL.Fault 1`, stand at (-1405, 525), `SL.Use` | text "E Pull The Leftover Caps Out Of The Decapper" |
| `SL.Chaos break` / rush / batch / inspect / pizza / motor | "Chaos Done" |
| `SL.Speed 1.6`, `SL.Start`, `SL.AutoFix 1` | as named |

## Choices where spec and code differ
- Cap pallet reach: the spec says 1 m, the code 2 m + 1 m. Used 3 m (the code wins).
- E order: broken first, then full bins, then the nearest, as in the spec. The browser only gives a broken machine a small head start.
- Calm time falls and random faults are rolled only while machines AND motors all run.
- Under quota at the bell is dropped as a write-up when another landed in the last 30 s, as in the browser.
- The inspector takes 3 per bad bottle off `Racked`.
- A bottle grabbed with a left click goes in the tote (spec), and is taken out of `S.Belt` by this lane between two steps.

## Who does what with shared state
- `CapMissLeft`, `BatchLeft`, `bDirtyNext`: this lane sets them, the lane that uses one up counts it down.
- E on a drifted sniffer sets `Purge = 3`. Lane 1 counts it down and sets Ok. If nobody does within 0.5 s this lane does.
- A fix that nobody takes for 1 s is applied by this lane (so a missing lane never blocks the game).
- Lane 2 rolls the random motor faults; this lane only breaks one on chaos "motor", and counts and judges them Each says and rings its own.
- `Spilled` = bottles lying there now. Picking up moves them to `Tote`.
- Sounds: this lane rings MachineDown / TankEmpty for every machine going down, and Good when one is back. Others should not ring those again.

## For lane 4
- Call `SLShift::ScreensReady` in Begin. While screens are there and no shift runs, or in a close-up, the lead does not move. Mouse look stops while the pointer shows.
- `SetSettings` writes the save file each call: with a slider, call it when the slider is let go.
- `Graphics`, volumes and mute are only stored here; applying them is yours.

## Left out
Smoke break, crew, helper (the shop shows "Coming Later" and does not sell it), baler, tutorial, forklift role, touch. New cap pallet simply appears 45 s after the last box: no hand jack yet, so it breaks "nothing teleports" until the crew comes. No bend-and-reach animation: he stands still 0.5 s and the box rises to his hands or up to the hopper. No reach-and-tap before a close-up. The lead is hidden, not faded, when the camera is under 90 cm. The 3 m/s ease-out when stuck is left to Unreal's own push-out.

## Wishes for the shared header
A place for "the player is in motor k's close-up" (now `SLShift::SetCloseUp`), and a note on who counts down `CapMissLeft` / `BatchLeft`.

## Engine calls to watch when compiling
`UPlayerInput::GetRawKeyValue(MouseX / MouseY)` as raw pixels (if looking is far too fast or slow, this is why) · turning off the movement component's tick during a hop while in MOVE_Falling, so the jump animation plays · `FMinimalViewInfo::AspectRatioAxisConstraint` in `CalcCamera` · camera sweeps against per-triangle meshes on the Camera channel · `Me->SetAnimInstanceClass` in the constructor.
