# wallsheets.sh <round>
r=$1; S="powershell -NoProfile -File handoff/10-fixes/5-unreal/sheet.ps1"; mkdir -p build/shots/fixes1/sheets/wall
n(){ for c in old A mid B; do printf "wall/$1_r${r}_$c,"; done; }
for f in candy butt cap leaf bug straw coin tape candy_side butt_side cap_side leaf_side bug_side straw_side coin_side tape_side; do x=$(n $f); $S -Out wall/${f}_r$r -Cols 4 -W 900 -X 320 -Y 60 -CW 1920 -CH 1000 -Names ${x%,}; done
x=$(for t in "" 1 2 3; do n sticker$t; done); $S -Out wall/sticker_r$r -Cols 4 -W 900 -X 320 -Y 60 -CW 1920 -CH 1000 -Names ${x%,}
i=0; for g in "candy butt cap leaf" "bug straw coin tape" "candy_side butt_side cap_side leaf_side" "bug_side straw_side coin_side tape_side"; do i=$((i+1)); x=$(for f in $g; do n $f; done); $S -Out wall/all${i}_r$r -Cols 4 -W 640 -X 320 -Y 60 -CW 1920 -CH 1000 -Names ${x%,}; done
