#!/bin/bash
for i in $(seq 1 200); do tasklist 2>/dev/null | grep -qi "UnrealEditor" || break; [ $i = 200 ] && { echo "another Unreal is still open: not started"; exit 9; }; sleep 1; done   # ONE AT A TIME
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL="*" MSYS2_ENV_CONV_EXCL="*"
# fps.sh   (SL_DO="SL.Go 800 300 60, SL.AutoFix 1" runs console commands first)   frame time of the real game at the start spot, 1920x1080, no frame limit (last 2000 of 4000 frames)
R="C:/Users/justi/Desktop/Shift Lead Unreal"; 
timeout 100 "/c/Users/justi/Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor.exe" "$R/ShiftLeadGame/ShiftLeadGame.uproject" /Game/ShiftLead/Lvl_Plant -game -SLAutoStart -windowed -ResX=1920 -ResY=1080 -RenderOffscreen -nosound -unattended -novsync "-ExecCmds=t.MaxFPS 0, r.VSync 0${SL_DO:+, $SL_DO}" -csvCaptureFrames=4000 "-abslog=$R/build/logs/fps.log"
echo "stopped after the measurement ($?)"
"/c/Program Files/Blender Foundation/Blender 5.3/5.3/python/bin/python.exe" - <<'P'
import csv, glob, os; csv.field_size_limit(10**9)
for f in sorted(glob.glob(os.path.expandvars('$LOCALAPPDATA/UnrealEngine/5.9/Saved/Profiling/CSV/*.csv')))[-3:]:
    print('SL', os.path.basename(f))
    r = list(csv.reader(open(f, encoding='utf-8-sig'))); h = r[0]
    for k in ('FrameTime', 'GameThreadTime', 'RenderThreadTime', 'GPUTime'):
        if k in h:
            v = []
            for x in r[1:]:
                try: v.append(float(x[h.index(k)]))
                except (ValueError, IndexError): pass
            v = sorted(v[2000:]) or [0]; print('SL', k, 'frames', len(v), 'average', round(sum(v) / len(v), 2), 'middle', round(v[len(v) // 2], 2), 'slowest 1%', round(v[int(len(v) * .99)], 2))
P
