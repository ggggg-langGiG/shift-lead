# all preview pictures of the coworker and the helper
cd "$(dirname "$0")"; B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; W="$(cygpath -m "$PWD")"; H="$W/../helper"; O="$W/../../faces2/crew-hi.glb"
r(){ "$B" -b -P render.py -- "$@" 2>&1 | grep -A5 "Error\|Trace"; }; s(){ "$B" -b -P scene.py -- "$@" 2>&1 | grep -A5 "Error\|Trace"; }
for w in ${WHO:-crew helper}; do d="$W/../$w"; g="$d/$w-hi.glb"
r "$d/front.png" 1600x1440 "$g" 0,0,1.1,.6; r "$d/three-quarter.png" 1600x1440 "$g" 38,0,1.1,.6; r "$d/side.png" 1600x1440 "$g" 90,0,1.05,.6; r "$d/back.png" 1600x1440 "$g" 180,0,1.05,.6
SIDE=1 r "$d/old-new.png" 1000x900 "$O|$g" 0,0,1.1,.6 38,0,1.1,.6 90,0,1.05,.6
FRAME=${FRAME:-70} s talk "$d/talking.png" 1400x1200 "$g"; done
SIDE=1 r "$H/_a.png" 1200x1080 "$W/crew-hi.glb|$H/helper-hi.glb" 0,0,1.1,.6; s body "$H/_b.png" 1200x1400 "$W/crew-hi.glb|$H/helper-hi.glb"; s far "$H/from-5m.png" 1200x700 "$W/crew-hi.glb|$H/helper-hi.glb"
"$B" -b -P stack.py -- "$H/two-men.png" "$H/_a.png" "$H/_b.png" >/dev/null 2>&1; rm -f "$H/_a.png" "$H/_b.png"
