# New walk and work jog
Tried in Blender only, with the posing of SLPeople.cpp rebuilt there. SLPeople.cpp here is the one in the project (in since 24 Dec 2026).

## Why the old one looked odd
650 cm/s at size 1.25 is 5.2 m/s for a 1.80 m man: a run, no walk can cover it. The old Run clip was made for 2.85 m/s and was stretched 1.35 times in length and in tempo.
Old: chest against hips +-18 degrees, hips turn +-8, ankles 14 cm apart, elbows and hands flung 10 cm out and back in.
New: chest against hips +-8, hips turn +-4 and tip +-1, ankles 19 cm apart, elbows at the sides, fists half closed, lean 8 degrees, head level.

## To put it in (both together, never one without the other)
1. `bash tools/faces.sh lead` (and crew, helper, driver): the glbs in faces3/ carry these same Walk and Run clips. Not tools/people.sh: that one brings back the old heads and walk, and now stops by itself. The lead's Jump stays as it is in the project.
2. SLPeople.cpp is the project's own file now. Since then in it: landing on the move without the knee dip, the light channels, the helper's speeds.
A new face or mesh with the same 57 bones: `python put_clips.py new-hi.glb lead-walkrun.json out.glb`.

## What changed in SLPeople.cpp
Speeds of the clips (lead 140 / 520, crew 142.8 / 530.4 cm/s), walk turns to jog between 220 and 420 (was 160 to 300), extra speed goes 40% into longer steps (was 50%), and between walk and jog the shoes are blended by place, so they stay on the floor.

## Files
gaits.py (the two clips and all their numbers: WALK and RUN at the top), ingame.py (the game's posing, old and new), measure.py (numbers), bake.py -> <who>-walkrun.json, put_clips.py, preview.py and movie.py (pictures), strips.py and look.py (quick looks). WHO=crew for the crew. They use ../blender/rig9.py, jump_hem.py and hemtest.py.
