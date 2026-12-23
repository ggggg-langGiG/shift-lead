#!/bin/bash
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
R="C:/Users/justi/Desktop/Shift Lead Unreal"
SL_WALKS="$1" timeout 500 "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant "-ExecCmds=py $R/tools/play_test.py" -RenderOffscreen -unattended -nosplash -nosound "-abslog=$R/build/logs/play.log"
echo "exit $?"; grep -E "LogPython: (Error|SL)|Traceback|Fatal error|PIE: Error|Accessed None" build/logs/play.log | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//' | cut -c1-400 | head -60
