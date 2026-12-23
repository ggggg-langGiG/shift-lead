#!/bin/bash
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# shoot.sh <map> <json shots>
R="C:/Users/justi/Desktop/Shift Lead Unreal"; mkdir -p build/shots
SL_MAP="$1" SL_SHOTS="$2" timeout 560 "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" "$1" "-ExecCmds=py $R/tools/shots.py" -RenderOffscreen -unattended -nosplash -nosound "-abslog=$R/build/logs/shots.log"
echo "exit $?"; grep -E "LogPython: (Error|SL)|LogPython.*Error|Traceback|Fatal error|SL shots|material.*(fail|error)" build/logs/shots.log | cut -c1-400 | sort -u | head -20; ls -la build/shots
