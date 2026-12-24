# Fixes round 1: brief for all workers
Game: "Shift Lead", Unreal 5.9 C++. Root: C:\Users\justi\Desktop\Shift Lead Unreal\ (not git).
You report to the SHIFT BOSS only (your final report goes there). The shift boss verifies.

## What the owner said after playing (speech to text, some words misheard)
"In the warehouse, the barcodes look glitchy because they're almost like they're too bright. Forklifts and stuff, all that stuff looks good. ... The bottles are too light against the white of the visual inspection. That white wall in the back, it's too bright. ... kickout looks good for the no caps. ... for the eyeball. When I turn, like when I go way to the side, it tracks me with the eyeball, but it can't see me. So I want that whole bulb to move. I want the eye to move, but when it gets too far to one side and it starts to block it, or it can't see, the whole circle, the whole ball needs to move. ... It looks good though. ... I want to look into frame generation and see if we can do that, because I could easily do like a 2x or a 3x frame generation and get better frames."

## Hard rules
- Only worker 5 (Unreal worker) may open or run Unreal, its commandlets or its build tools. One Unreal at a time. Everyone else prepares files outside the editor. Blender in background mode is fine for others.
- The owner may be playing. The game process is UnrealEditor.exe ... -game, started by them. Never close or disturb it. Stop only processes you started, by id. Before each build/launch check for an UnrealEditor we did not start; wait; tell the shift boss if it stays open.
- No downloads, installs, plugins, driver, Windows or NVIDIA App changes. No GitHub commits/pushes, no git stash/reset/branch switching. No personal details in web requests.
- Do not touch the owner's saved games/settings (ShiftLeadGame/Saved, SaveGames/ShiftLead.sav); use the separate test save the existing tools use.
- Leave alone what they like: forklifts, faces, hair, people lighting, plant mood, floor gloss, the kickout close-up. Keep changes small.
- shift-lead\ is a READ-ONLY clone. Copy what you need to handoff/10-fixes/ and change it there.
- Before changing any real file, back it up in build/backup-before-fixes-1/ under the same relative path (no openable .uproject there).
- Workers 1-3 do NOT edit ShiftLeadGame/ directly. Put changed copies/patches/scripts in your own folder handoff/10-fixes/<n>-<name>/ plus a HANDOVER.txt with exact steps for worker 5: files, commands, what to look for.
- Checks in about a minute where possible; don't overload the PC; run waits over ~2 minutes in the background.
- Say what is measured, what is a guess, and what you did not check.

## Where things are
ShiftLeadGame/Source/ShiftLeadGame = game code. shift-lead/blender = original models. tools/ = build.sh, ue.sh, shoot.sh, look.sh, play.sh, fps.sh, window.sh, steps.sh, import_assets.py (materials). README.md, handoff/*/NOTES.md = how it was done. Existing pictures build/shots/. New pictures build/shots/fixes1/.
Unreal: C:\Users\justi\Epic Games\UE_5.9. Blender 5.3 installed (its python: "/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe").
"Play Shift Lead.bat" runs UnrealEditor.exe <project> -game. PC: RTX 5070, driver 621.47, main screen 2560x1440.
Starting points below are the coordinator's findings, to be confirmed, not facts.

## Added by the shift boss (overrides the save-game line above)
The existing tools do NOT use a separate test save. EVERY Unreal launch must carry -saveddirsuffix=Test (uses ShiftLeadGame/Saved_Test). Pass it as an extra flag to ue.sh/window.sh; look.sh, fps.sh, play.sh, steps.sh and shoot.sh take no extra flags, so do not use them unmodified: use a copy in your handoff folder. Never use window.sh with MUTED_SOUND set, build/g.sh or build/d.sh.
