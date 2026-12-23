#!/bin/bash
for i in $(seq 1 200); do tasklist 2>/dev/null | grep -qi "UnrealEditor" || break; [ $i = 200 ] && { echo "another Unreal is still open: not started"; exit 9; }; sleep 1; done   # ONE AT A TIME
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# look.sh <json, see look.py>   pictures from the running game, as the screen shows them
R="C:/Users/justi/Desktop/Shift Lead Unreal"; mkdir -p build/shots
SL_LOOK="$1" timeout 580 "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant "-ExecCmds=py $R/tools/look.py" -RenderOffscreen -ResX=1600 -ResY=900 -unattended -nosplash -nosound "-abslog=$R/build/logs/look.log"
echo "exit $?"; grep -E "LogPython: (Error|SL)|Traceback|Fatal error|LogPython.*Error" build/logs/look.log | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//' | cut -c1-300 | head -60
