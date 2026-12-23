#!/bin/bash
# four.sh who : rebuild every shape of one person in one slot hold
cd "$(dirname "$0")"; P=${PY:-../../v/bin/python}; export WHO=${1:-lead}; L=../work/$WHO; mkdir -p $L/shape
$P sim.py jeans > $L/jeans.log 2>&1 & (for g in shirt vest; do $P sim.py $g > $L/$g.log 2>&1; done) &
$P build_head.py .08; $P build_body.py hand boot; wait; tail -qn1 $L/{jeans,shirt,vest}.log
