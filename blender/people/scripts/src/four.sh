#!/bin/bash
# rebuild every shape in one slot hold
cd "$(dirname "$0")"; P=../../v/bin/python
$P sim.py jeans > ../work/jeans.log 2>&1 & (for g in shirt vest; do $P sim.py $g > ../work/$g.log 2>&1; done) &
$P build_head.py .08; $P build_body.py hand boot; wait; tail -qn1 ../work/{jeans,shirt,vest}.log
