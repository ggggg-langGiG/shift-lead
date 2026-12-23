#!/bin/bash
# all.sh who grids... : bake, rig, export and check pictures. PY = python with bpy, SLOT = optional queue command, THREE_HOME = three r128 folder
cd "$(dirname "$0")"; W=$1; export WHO=$W; shift; : ${PY:=../../v/bin/python}; : ${SLOT=../../slot.sh}; : ${DEST:=../work/$W/glb}
[ -z "$NOBAKE" ] && { $SLOT $PY game.py $W 2048 || exit 1; }
$SLOT $PY rig.py $W $DEST || exit 1
$PY grids.py $W; for g in $*; do $SLOT ./t3.sh $DEST $g t$g; cp ../work/t$g.png ../work/$W/; done
