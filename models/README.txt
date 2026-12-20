SHIFT LEAD: PUTTING IN A REAL 3D WORKER MODEL (optional)
=========================================================

The game already has a new built-in worker (t-shirt, hi-vis vest, jeans, work boots,
hard hat, normal proportions, walk / run / idle / reach / lean). If you want a fully
realistic, skinned human instead, drop ONE rigged .glb file in here and run a tool.
The lead, the coworker and the helper all use it; the game fits each one with a hard hat
and a hi-vis vest in their own colour (lead orange, coworker green, helper blue).

WHAT THE FILE NEEDS
- A rigged human (a skeleton with normal bone names: Mixamo, Unreal-style, or Blender
  Rigify all work), in .glb format.
- Best: animations inside it named with "Idle", "Walk" and "Run" (or "Jog"). Without
  them the game animates the bones itself.

OPTION A: MIXAMO (realistic people in work clothes; free, you need a free Adobe login)
1. Go to https://www.mixamo.com and sign in.
2. Characters tab: pick a person in everyday / work clothes (t-shirt or jacket, jeans,
   boots). Look through them and choose the one you like.
3. Animations tab, with that character selected, download these one at a time
   (Format: FBX Binary, Skin: With Skin for the first one, Without Skin for the rest,
   and tick "In Place" where it shows):
     "Idle" (any standing idle), "Walking", "Running".
4. Mixamo only gives FBX files, so they have to be put together into one .glb:
   - Install Blender (free, blender.org).
   - File > Import > FBX: the idle one (with skin). Then import the walking and running
     ones too.
   - In the Action Editor (Dope Sheet > Action Editor) rename the three actions to
     Idle, Walk and Run, and make sure the character's armature has all three (press
     the shield "fake user" button on each).
   - Delete the extra armatures from the 2nd and 3rd import (keep the one with the mesh).
   - File > Export > glTF 2.0: Format "glTF Binary (.glb)", tick Animation, untick
     "Always sample animations" if it's slow. Save it as:
       Documents\shift-lead\models\worker.glb
   (Mixamo's licence lets you use their characters and animations in your own game,
   including commercially; you just can't re-sell the raw files.)

OPTION B: QUATERNIUS (no login, CC0 = free for anything, but stylized, not realistic)
1. https://quaternius.itch.io/universal-animation-library : Download Now > "No thanks,
   just take me to the downloads" > "Universal Animation Library[Standard].zip".
2. Unzip it, find the .glb (it has a mannequin with all the animations in it) and copy
   it here as:   Documents\shift-lead\models\worker.glb
   (It's a grey mannequin; the game adds the hard hat and vest.)

THEN (either option)
1. Double-click   Documents\shift-lead\tools\make-model.bat
   It turns worker.glb into worker.glb.js (Chrome won't let a double-clicked page read a
   .glb directly; it can read a .js). Run it again any time you change the .glb.
2. Refresh the game in Chrome (F5).

If the model doesn't show up, the built-in worker stays and the reason is in Chrome's
console (F12 > Console, a line starting "Shift Lead:"). If it faces backwards, open
index.html in Notepad and add this line just above <script src="models/worker.glb.js">:
   <script>window.WORKER_FACE=Math.PI</script>
If its clips have odd names, add (with the real names):
   <script>window.WORKER_CLIPS={idle:'Idle',walk:'Walk',run:'Run'}</script>
To go back to the built-in worker, delete worker.glb and run make-model.bat again
(or just delete worker.glb.js).
Optional: a second file anims.glb (same skeleton) with extra animation clips is read too.
