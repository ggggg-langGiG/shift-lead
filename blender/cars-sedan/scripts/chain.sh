#!/bin/bash
# several steps in ONE slot hold: chain.sh logname "script args" "script args" ...
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1; n=$1; shift; rm -f $n.log
for s in "$@"; do echo "== $s" >> $n.log; if [[ $s == pack.py* ]]; then python3 $s >> $n.log 2>&1; else timeout 280 ../../v/bin/python $s 2>&1 | grep -v "Fra:\|^$" >> $n.log; fi; done; echo ALLDONE >> $n.log
