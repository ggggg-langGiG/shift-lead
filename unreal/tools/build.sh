#!/bin/bash
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# build.sh   compiles the game's C++ for the editor. Unreal must be closed.
R="C:/Users/justi/Desktop/Shift Lead Unreal"
powershell -NoProfile -Command "& 'C:/Users/justi/Epic Games/UE_5.9/Engine/Build/BatchFiles/Build.bat' ShiftLeadGameEditor Win64 Development '-Project=$R/ShiftLeadGame/ShiftLeadGame.uproject' -WaitMutex -UBADisableRemote; exit \$LASTEXITCODE" > build/logs/build.log 2>&1
echo "build exit $?"; grep -E "error|warning|Using |Result|Total|banned|not " build/logs/build.log | cut -c1-400 | sort -u | head -${N:-60}
