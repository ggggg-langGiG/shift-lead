cd "/c/Users/justi/Desktop/Shift Lead Unreal"; PY="/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe"; F=handoff/10-fixes/5-unreal/run.py; w=$1
"$PY" $F shots $w station; "$PY" $F bat $w; "$PY" $F fps $w; "$PY" handoff/10-fixes/6-checks/checks.py run $w fps
tasklist | grep -qi UnrealEditor && { echo "an Unreal is open: MEASURE 1 not run"; exit 9; }
RES=2560x1440 T=450 bash tools/window.sh build/w_shiftlead.txt -saveddirsuffix=Test | grep -E "exit|SL (Frames|Quality)"; cp build/logs/window.log build/logs/fixes1/${w}_shiftlead.log; echo RESTDONE
