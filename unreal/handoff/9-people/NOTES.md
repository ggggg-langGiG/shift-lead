# The people

> **TEST RESULT (final faces, light and walk in the real game, 24 Dec 2026): PASSED.** 8 walks as before; full 270 s shift: 333 racked of 185, 0 defects, grade S; close-ups match the approved pictures; foot slip 1-2% ahead and back, up to 6% sideways. Known: shoes dip up to 4.4 cm for 2-3 frames when landing at a jog, and the feet snap into place when stopping. Not tested: a packaged game, or full screen with sound.

## Who is who
All four have the same 57 bones and share `SKEL_People`. Final models and pictures are in `faces3/<name>/`. The older heads in `src/`, `faces2/` and the `before-*` folders are not to be imported.

| Person | In the game | Final version | Own hair part | Walk and jog |
|---|---|---|---|---|
| Shift lead (the player) | `People/Lead` | `faces3/lead`, READY5 | LeadHair | new |
| Coworker, green vest | `People/Crew` | `faces3/crew`, READY4 | CrewHair | new |
| Helper, blue vest | `People/Helper` | `faces3/helper`, READY3 | none, painted on the head | new |
| Forklift driver (sits) | `People/Driver` | `faces3/driver`, READY4 | DriverHair (hair and beard) | old, not used while he sits |

- Each `<name>-hi.glb` holds the shape and clips. The `.png` files beside it are the full-size pictures; the ones inside the glb are smaller and are not used.
- Not every body picture is there, on purpose: the lead and the driver keep the body pictures already in the project, the coworker keeps his normal and roughness (`orm`) pictures, and the helper uses the coworker's.
- The lead's Jump comes from `next/A_Lead_Jump.glb` and is already in the project. The coworker and the helper have no Jump.
- There are no lighter models for far away. The old mid and lo files have the old heads.

## Bring one person in again
Unreal and the game closed. Use `faces.sh <name>` with `import_faces.py`, both first made in `build/faces-preview/tools`. Names: `lead`, `crew`, `driver`, `helper`. Expect `PROBLEMS 0`.
- `faces.sh` works on the project beside the `tools` folder it lies in. The copy in `build/faces-preview/tools` changes only the preview.
- **Do not use the older `tools/people.sh` for this.** It reads `src/` and would put the old heads and the old walk back.
- Normals are imported, not computed, or eyelids and hair get bright edges.

## Hair
- Head and hair use `M_PersonHead`: cut out at .42, seen from both sides, and small copies of the picture keep their hair (alpha coverage .42).
- `RoughAdd` makes a surface duller. It is .1 on the lead's hair only, which takes the grey shine off his crown, and 0 on everyone else.
- The coworker's hair (`CrewHair`) is one-sided. Its back faces only gave dark flecks.

## Light on people
`SLPeopleLight.cpp`: three soft lights from just below the horizon, like light coming back off the pale floor. They cast no shadows and add no shine.

| Setting | Value | What it does |
|---|---|---|
| `sl.PeopleFill` | .55 | coworker, helper and driver; 0 turns it off |
| `sl.PeopleFillLead` | .22 | the lead only, weaker because he looked washed out |
| `sl.PeopleFillBelow` | 12 | degrees below the horizon |

They can be tried in the console. To keep a value, change it at the top of `SLPeopleLight.cpp`. The lead's light goes off during a machine close-up.

## The calmer walk
From `walk2/` (its notes have the details): less twist in chest and hips, elbows at the sides, feet a little wider, head level. The clips and `SLPeople.cpp` belong together; never bring in one without the other.
- Clip speeds at the model's own size, walk / jog in cm/s: lead 140 / 520, coworker and helper 142.8 / 530.4, driver 110.6 / 277.9.
- Models are 1.25 times their own size in the game, so the lead's jog fits the normal 650 cm/s as it is. At the 1040 cm/s sprint, steps are about 1.21 times longer and 1.33 times quicker (worked out from the code, not measured).
- Walking turns into jogging between 220 and 420 cm/s.
- To tune: top of `SLPeople.cpp`, `StrideShare` (.4 of extra speed goes into longer steps), `MostStride`, `MostRate`, `RunFrom`, `RunFull`.

## Go back to the game before this
The backup is `build/backup-before-faces-final/`. Steps are in its `RESTORE.txt` and in the main `README.md`.
- To play, nothing has to be compiled: the old program files (`Binaries`) are in the backup.
- Before compiling after going back, also delete `ShiftLeadGame/Intermediate`. The restored code has older dates than the leftovers there, so the build may keep parts of the new code. Unreal makes that folder again.
- The map is not in the backup: this change is not meant to touch it.
- Files from before the first new people are in `build/backup-before-new-people`.

## How the body moves
Sideways: legs point where the lead goes, hips take 60%, chest 15%, head stays ahead. Past 100 degrees the clip runs backwards (returns under 80).
Box seen from behind: (46, 0, 20) in SLPlayer Tick, because the arms (69 cm) cannot reach the first-person place (62, 0, 12).
Jump clip: 0 to .70 s follows the real jump or hop (stretched to fit), .70 to 1.0 is the landing. On the move the landing fades in .15 s. Steps down shorter than .1 s do not count as a jump.

## What to look at after a change
| Do | Expect |
|---|---|
| Start, read the log | `People: Lead High ~180 Bottom ~0.4 Head ~157 Size 1.250 Yaw -90 Bones 57`, no `Keeping The Stand-In`. `No Clip` is normal only for the Jump of the coworker and the helper |
| Stand, picture from the side | shoes on the floor within 1 cm, as tall as the old one, faces away from the camera |
| W, then Shift | walk to run without a jump in the pose; no shaking knees |
| A, D, S, W+D, S+D | legs go the right way, chest and head stay ahead. If the legs go left on D: the sign of `LegYaw` |
| Space standing, Space running, sprint hop over the belt | knees come up, feet reach down before landing, knees give on landing, no slide or snap after |
| Walk down the stairs | no jump pose |
| Take a box, stand, run, load | hands on the two 60 cm-apart sides, box not in the chest, no jump of the hands when it is loaded |
| Rename SK_Lead for one start | grey stand-in, one error line, game plays as before |
| V, and camera against a wall | body hidden, box where it was in first person |
| `stat anim`, before and after | no dearer than the grey one; most of it on worker threads |

## Not sure
- The exact picture of the hands on the real box: the wrist turn comes from the Carry clip (hands 43 cm apart, 54 at game size); on our 60 cm box they are 66 apart.
- While taking, the box starts 60 cm lower than the arms reach, so for about .2 s the arms are straight and the hands are above it.
- Turning on the spot still turns the whole body with no steps, as before.
- Clip curves and notifies are not used.

## Clothes
The vest hem follows the thighs so the trousers do not show through. That work was measured on an older model; its numbers are in the old notes in `build/backup-before-faces-final/handoff/9-people/NOTES.md`, the tools in `blender/`.
