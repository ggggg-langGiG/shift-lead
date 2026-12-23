#!/bin/bash
# textures, parts, game file: run as one job
cd "$(dirname "$0")"; export OMP_NUM_THREADS=1; PY=../../v/bin/python
python3 look.py 1024 && python3 look.py 2048 && python3 wheel.py && python3 compact.py q=0 && python3 compact.py q=1 && python3 far.py && $PY game.py
