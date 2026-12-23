#!/bin/bash
# After a fresh download from GitHub: copies Epic's starter files back from Unreal 5.9, then rebuilds the walking character.
# Run in Git Bash. Set UE if Unreal lives somewhere else.
set -e
UE="${UE:-/c/Users/justi/Epic Games/UE_5.9}"; T="$UE/Templates"; C="$(cd "$(dirname "$0")/.." && pwd)/ShiftLeadGame/Content"
cp -rn "$T/TP_ThirdPersonBP/Content/." "$C/"
for p in Characters Input LevelPrototyping; do mkdir -p "$C/$p"; cp -rn "$T/TemplateResources/High/$p/Content/." "$C/$p/"; done
echo "Starter files are back. Now run: bash tools/ue.sh setup_walk.py walk"
