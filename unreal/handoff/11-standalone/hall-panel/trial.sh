#!/bin/bash
# trial.sh <log name>   one Unreal at a time, Saved_Test, nothing saved
cd "/c/Users/justi/Desktop/Shift Lead Unreal"; tasklist | grep -qiE "UnrealEditor|ShiftLeadGame|^Shift Lead" && { echo "NOT STARTED: something is open"; exit 9; }
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*"; R="C:/Users/justi/Desktop/Shift Lead Unreal"
timeout 560 "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant "-ExecCmds=py $R/handoff/11-standalone/hall-panel/trial.py" -RenderOffscreen -ResX=1600 -ResY=900 -unattended -nosplash -nosound -saveddirsuffix=Test "-abslog=$R/build/logs/standalone/$1.log"
echo "exit $?"; grep -E "LogPython: (Error|SL)|Traceback|Fatal error|LogPython.*Error" "build/logs/standalone/$1.log" | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//' | cut -c1-1200
