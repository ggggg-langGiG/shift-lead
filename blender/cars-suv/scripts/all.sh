#!/bin/bash
# all.sh "<levels>" "<source pictures>" "<game pictures>": builds, puts together and looks, in one slot turn
cd "$(dirname "$0")"; P=../v/bin/python; echo running > log/state
for q in $1; do $P suv.py q=$q > log/q$q.log 2>&1 & done; wait
$P assemble.py game > log/game.log 2>&1; [[ $1 == *0* ]] && $P assemble.py source > log/source.log 2>&1
[ -n "$2" ] && timeout 240 $P shoot2.py $2 > log/shot.log 2>&1
[ -n "$3" ] && timeout 240 $P shoot2.py $3 > log/shotg.log 2>&1
timeout 100 node three_check.js > log/three.log 2>&1
echo done > log/state
