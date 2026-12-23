#!/bin/bash
for i in $(seq 1 200); do tasklist 2>/dev/null | grep -qi "UnrealEditor" || break; [ $i = 200 ] && { echo "another Unreal is still open: not started"; exit 9; }; sleep 1; done   # ONE AT A TIME
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# steps.sh <json file, see steps.py>   plays a list of steps in the real game
R="C:/Users/justi/Desktop/Shift Lead Unreal"
SL_STEPS="$1" timeout ${T:-170} "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant "-ExecCmds=py $R/tools/steps.py" -RenderOffscreen -unattended -nosplash -nosound "-abslog=$R/build/logs/steps.log"
echo "exit $?"; grep -E "LogPython: (Error|SL)|LogTemp: Display: SL|SLRobots: No|Traceback|Fatal error|Assertion|Ensure|PIE: Error|Log[A-Za-z]*: Error" build/logs/steps.log | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//; s/LogTemp: Display: //; s/LogPython: //' | cut -c1-520 | head -${N:-120}
