#!/bin/bash
for i in $(seq 1 200); do tasklist 2>/dev/null | grep -qi "UnrealEditor" || break; [ $i = 200 ] && { echo "another Unreal is still open: not started"; exit 9; }; sleep 1; done   # ONE AT A TIME
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# window.sh <steps text file, see SLTestUi.cpp> [extra flags]   plays the steps in the game's own window (not the editor); RES=1280x720 for a small one
R="C:/Users/justi/Desktop/Shift Lead Unreal"; f="$1"; shift; RES=${RES:-1920x1080}; NS=-nosound; [ -n "$MUTED_SOUND" ] && { cp build/muted.sav ShiftLeadGame/Saved/SaveGames/ShiftLead.sav || exit 8; NS="-ini:Engine:[Audio]:UnfocusedVolumeMultiplier=0"; }
timeout ${T:-170} "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant -game -windowed -ResX=${RES%x*} -ResY=${RES#*x} -RenderOffscreen $NS -unattended -novsync "-ExecCmds=t.MaxFPS 0, r.VSync 0, SL.Play $R/$f" "-abslog=$R/build/logs/window.log" "$@"
echo "exit $?"; grep -E "LogTemp: Display: SL|Fatal error|Assertion|Ensure|Log[A-Za-z]*: Error" build/logs/window.log | grep -v "UnifiedErrorTest" | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//; s/LogTemp: Display: //' | cut -c1-${W:-700} | head -${N:-150}
