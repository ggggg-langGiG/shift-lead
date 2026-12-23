# Lane 1: The Line

Written, not built. Only the Python check has been run.

## What Is Here
- `SLLine.h`: read-only struct `SLLineMotion()` for the moving parts, plus `SLBeltAt`, `SLDropSpot`, `SLPickSpot`.
- `SLLine.cpp`: one `ISLSystem`, order 30. Belt, decapper, sniffer, leak tester, visual window, washer, filler, capper, reject lane, and every bottle on or in them, in the bins and spilled on the floor.
- `static_out.json`: 480 still jugs of the map that this drawing replaces (group `jugs` only: 157 + 52 + 31 + 240). Jugs in racks stay. `JugWater_01` is lane 2's.
- `sl_line_check.py`: the same flow in Python, also joined to lane 2's own arm rules. Run with Blender's Python, about 50 s. It checks the flow, not the C++ text.

## Lane 5: To Bring In
1. Copy `SLLine.h` and `SLLine.cpp`. `Build.cs` needs `AssetRegistry` (already there).
2. Apply `static_out.json`.
3. Packaged game: cook the whole `/Game/ShiftLead/Plant` folder. Meshes are found by the end of their name (`_Jug_Body_mid`, `_Jug_Cap_mid`, `_Jug_Water_mid`), so the number may change.

## Numbers From The Python Check (270 s, not Unreal)
| Check | Result |
|---|---|
| Belt length | 113.58 m |
| Racked, 1x, no faults | 336 (the plan says about 320, measured there with breakdowns), 0 defects |
| Racked, 1x, no faults, with lane 2's arms | 336; a pick each 6.04 s, a set-down each 4.98 s, 0 out of turn |
| Racked, 1x, real chances, each trip fixed at once | 332, 332, 335 |
| Racked at 1.6x | 552 without faults; 548 with lane 2's arms and real chances |
| Filler | 9.02 s for 12 (9.02 to 9.43) |
| Washer | 8.10 s a row when it need not wait; middle 8.77, as it waits for the filler |
| Largest move in one step | .116 m at 1x (.139 m in the run with an empty hopper) |
| Deepest overlap | .035 m between two bottles at the washer door while a row goes in |
| Cap hopper empty for 30 s (150 s run) | 9 spilled, reject lane trips 4 times |

## Checks In Unreal
| Do | Expect |
|---|---|
| Open the map, before a shift | full washer (240), 24 in the leak tester, a queue between them; no jug twice in one place |
| `StepFor(270)`, all lanes in, faults off | `Racked` about 336, `Defects` 0; less with faults or a broken motor |
| Without lane 2 | after 8 s bottles appear, 8 every 4.6 s, and vanish at the load end; stops for good at the first `DropRequest` or `bPickTaken` |
| Set `bDirtyNext` | visual window trips, that bottle is `Held[0]`; a fix with its id adds 1 to `Tote` and `Rejected` |
| `CapHopper` 0 | reject lane fills, filler stops, then bottles spill once 6 are in the lane |
| Reject fix | belt stops .5 m before the kicker, capped bottles go back up the lane and merge, then all moves on |
| `ChemTank` 0 | washer trips when its next row has moved in; restarts by itself once both tanks are above 0 |
| Look at the filler | water rises by lane 2 while on the plate; full jugs of mine from the push on. The level should not jump (46 cm both) |

## Choices
- A motion is drawn between the last two rules steps, so up to 1/60 s late.
- 15% of the bottles come without an old cap, so at set-down their cap disappears (lane 2 shows one on all).
- After `bPickTaken` the zone stays empty for .32 s (divided by line speed).
- Every fix for Decap to Reject is taken out of `Fixes` on the first step it is seen and applied then, also while `bCloseUp` is true. A Reject fix is applied once the last half metre before the kicker is empty.
- A Reject fix caps the whole lane, also bottles that rolled in after the look (they would block the way back).
- `Held`: window up to 3, the tripping one first; leak tester and filler the 12 on the plate in slot order, only while tripped; these do not change while `bCloseUp` is true. Reject lane always, live.
- `Purge`, `CapMissLeft`, `BatchLeft`, `bDirtyNext` are counted down or cleared here, as lane 3 expects. A Sniff fix also starts a 3 s purge.
- No MachineDown, TankEmpty or Good sound from here (lane 3 rings them). Only `Bad` at the first spilled bottle.
- A bottle that lane 3 takes out of `S.Belt` between steps is dropped here too, without counting it again.
- The chemical defect (`ESLDefect::Chem`) is never given: the washer stops on an empty tank instead.

## Left Out
Crew, a hand reaching for bottles, bottles tipping over by themselves, moving water inside bottles.

## Wishes For The Shared Header
None.

## Engine Calls I Am Unsure Of
- `IAssetRegistry::ScanPathsSynchronous` / `GetAssetsByPath` at play start (may be slow once).
- `AddInstances` and `BatchUpdateInstancesTransforms` every frame on 7 components, some 500 to 900 copies. If slow, look here first.
- Spare copies wait at z -5000 cm, scale .001: if bounds or shadows go wrong, this is why.
- `CreateDynamicMaterialInstance(0)` with `Colour`, `Solid`, `Glow` of `M_Clear` on instanced meshes: `tools/import_assets.py` already asks for "Used With Instanced Static Meshes"; if bottles still show the grey default material, check that flag.
- Local names hiding others, if the build treats that as an error.
