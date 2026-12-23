@echo off
rem Double-click to play Shift Lead in its own window (no need to open the Unreal editor).
set "UE=C:\Users\justi\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%UE%" (
  echo Unreal 5.9 was not found at:
  echo   %UE%
  pause
  exit /b 1
)
start "" "%UE%" "%~dp0ShiftLeadGame\ShiftLeadGame.uproject" -game -windowed -ResX=1600 -ResY=900
