#!/bin/bash
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# ue.sh <script.py> <log name> [extra flags...]   runs one Python file inside Unreal, no window
R="C:/Users/justi/Desktop/Shift Lead Unreal"
s="$1"; l="$2"; shift 2
"/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" "-ExecutePythonScript=$R/tools/$s" -RenderOffscreen -nosound -unattended -nosplash "-abslog=$R/build/logs/$l.log" "$@" >/dev/null 2>&1
echo "unreal exit $?"
grep -E "LogPython: |Traceback|Fatal|Critical" "build/logs/$l.log" | grep -vE "LogInit|start-up|loading|registering|Registered|externally|Toolset|toolset|Python enabled|Using Python|No pip|startup permissions" | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]LogPython: //' | cut -c1-${W:-2500}
