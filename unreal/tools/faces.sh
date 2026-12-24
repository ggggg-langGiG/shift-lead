#!/bin/bash
# faces.sh lead    (crew, driver, helper)   brings one person into the game from handoff/9-people/faces3: mesh, clips, pictures, materials. Can be run again. Unreal closed.
tasklist | grep -qi "UnrealEditor\|ShiftLeadGame" && { echo "Unreal is open: not started"; exit 9; }
cd "$(dirname "$0")/.." || exit 1
w=$1; case "$w" in lead|crew|driver|helper) ;; *) echo "say who: lead, crew, driver or helper"; exit 2;; esac
export -n W; W=${w^}; ROOT="$(pwd -W)"; H="$ROOT/handoff/9-people/faces3"; D="$ROOT/ShiftLeadGame/Content/ShiftLead/People"; mkdir -p "$ROOT/build/tex-faces"
"/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" "$ROOT/tools/plain_glb.py" "$H/$w/$w-hi.glb" "$ROOT/build/tex-faces/$w-hi-plain.glb" || exit 1
rm -f "$D/$W/SK_$W.uasset" "$D/$W"/A_"$W"_{Idle,Walk,Run,Drive,Push,Carry,Forklift}.uasset; rm -rf "$D/In$W"      # not Jump: the lead's comes from handoff/9-people/A_Lead_Jump.glb and stays
SL_ROOT="$ROOT" SL_WHO=$w bash "$ROOT/tools/ue.sh" import_faces.py faces_$w -saveddirsuffix=Test      # its own Saved folder: the player's is left alone
rm -rf "$ROOT/ShiftLeadGame/Saved_Test"
