# Lane 6: sound. Written, not built.

`SLSound.h/.cpp`, order 50. The recipes were rendered and measured with `check_sound.py`; the Unreal part has only been read against the 5.9 headers.
No other lane's file is needed or changed. Modules: all in your Build.cs already. Without `SLShift.h` the effects volume is 70.

## How it works
One endless 2D stream (`USLSoundStream`, a `USoundWaveProcedural`) mixes everything itself: at most 8 sounds at once (a ninth fades out the oldest in 5 ms), the hum loop, and the effects volume. The same sound never starts twice within 0.12 s.

## Where each sound comes from
| Sound | From the browser | Chosen here |
|---|---|---|
| MachineDown | `chime()`: two bells, second a fifth up, first note per machine | The signal does not name the machine: the first one down that has not rung yet is used |
| MotorDown | the same chime, note 55 | - |
| TankEmpty | `alarm()`: three 1320 Hz beeps | - |
| WriteUp | `wuSound()`: low two-note buzz | not the rumble and voice (left for later) |
| Click | noise and tone of `doorLatch()` in intro.js | the browser has no click sound |
| Good | bell sound of `chime()` | three quick quiet notes going up (C, E, G); the browser has none |
| Bad | wave type of `doorLatch()` | two short low notes going down (A, F); the browser has none |
| Hum | `humStart()`, intro only there: 0.15 at the open door, 0.08 outside | plays all the time: 0.15 in a shift, 0.08 between shifts, off while paused |
| Footsteps | `stepSound()` indoors, intro only there | step 1.21 m at a walk as there; longer at speed, else it would be 5 to 9 steps a second. About 3.0 a second at 6.5 m/s, 3.6 at 10.4 |

## Checks, with expected results
All your `tools/*.sh` start with `-nosound`: that gives "Device No" and the Play lines only. the "Mixed" and "Loudest" numbers need a run with sound on.
| Do | Expect |
|---|---|
| start | log "SL Sound: 20 Sounds And The Hum Made In .. Ms, Device Yes"; under 100 |
| `SL.Sound list`, twice, 5 s apart | 20 names; "Mixed" about 5 s more; "Loudest" above 0 (hum only, shift not started: about 0.018 at most, at effects 70) |
| `SL.SoundLog 1`, `SL.Sound all` | 20 "Play" lines, 1.6 s apart; then `list`: loudest about 0.13 to 0.18 |
| `SL.Sound hum` | "Hum To 0.15", 4 s later back |
| `SL.Start` | "Hum To 0.15" |
| `SL.Fault 1` | "Play decap", once; fix it: "Play good" |
| `SL.Chaos motor` | "Play motor" |
| walk 5 s, sprint 5 s, jump | step1-4 lines: about 15, about 18, none in the air |
| pause, then resume | "Hum To 0.00", no steps; then 0.15 |
| let the shift end | "Hum To 0.08", `list`: Voices 0 after 2 s |
| effects slider to 100, let go | "Gain" 0.550; at 70 0.270; at 0 0.000 |
| M | "Gain" unchanged (the mute is on the whole game) |

## Known limits
- The slider: volume follows the saved setting within one frame, but `SLScreens.cpp` saves only when the handle is let go, so it does not change during the drag. To make it live: in `SliderRow`, also store the value on `OnValueChanged` (that writes the save file each time), or let `SLShift` take a value without saving.
- The engine silences a game window that is not in front, by its own setting.
- The browser also rings a chime when a wash tank gets low and when the scrap bin fills. No lane signals those, and they were not on the list: not played.

## Engine calls to watch when compiling
`Duration = 10000` is the value of the engine's `INDEFINITELY_LOOPING_DURATION`, written out so no header of another module is needed · `bCanProcessAsync` set in the constructor · `Player->IsPlaying()` for an endless procedural sound (if it says no while playing, it is started again every 2 s, heard as a small gap).
