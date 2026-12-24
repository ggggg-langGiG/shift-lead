#!/bin/bash
# bash go.sh lead|driver ...    makes the man, gives the lead his new walk and run, checks, pictures. Uses faces2/render.py unchanged.
W="$(cd "$(dirname "$0")" && pwd -W 2>/dev/null || pwd)"; P="$W/../.."; B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; PY="${PYTHON:-/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe}"
for w in "$@"; do D="$W/../$w"; mkdir -p "$D"; G="$D/$w-hi.glb"; O="$P/faces2/$w-hi.glb"
"$B" -b -P "$W/make_faces.py" -- $w 2>&1 | grep -E "FACE|PIECE|DONE|Error|line"
if [ $w = lead ]; then "$PY" "$P/walk2/put_clips.py" "$G" "$P/walk2/lead-walkrun.json" "$G.new" && mv "$G.new" "$G"; fi
"$PY" "$W/check.py" $w
r() { "$B" -b -P "$P/faces2/render.py" -- "$@" 2>&1 | grep -E "Error|line"; }
r "$D/front.png" 1500x1600 "$G" 0,0,1.1,.6 & r "$D/three-quarter.png" 1500x1600 "$G" 38,0,1.1,.6 & r "$D/old-new.png" 1000x1050 "$O|$G" 0,0,1.1,.6 38,0,1.1,.6 90,0,1.0,.6 & wait
r "$D/talking-distance.png" 1400x1500 "$G" 12,0,.52,-9 & if [ $w = lead ]; then r "$D/back.png" 1500x1600 "$G" 180,0,1.0,.6 & r "$D/talking-distance-behind.png" 1400x1500 "$G" 165,14,.26,-22 & r "$D/above-behind.png" 1500x1600 "$G" 160,40,1.0,2 & fi; wait
done
