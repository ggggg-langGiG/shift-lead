#!/bin/bash
# t3.sh dir grid out
cd "$(dirname "$0")"; export THREE_HOME=$(cd ../../../h/three; pwd); node ../check_three.js $1 ../work/$3.png ../work/grid_$2.json
