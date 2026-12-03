#!/usr/bin/env bash
set -u
S=$HOME/ws13-sim-stune1; P=$S/plans; W=$HOME/ws13-sim-data-stune1
trial() { echo "== $*"; bash $S/trial.sh "$@" | grep -v "^RUN\|MIB state now\|^\s\|Traceback\|^capability_engine\|^During\|^$"; }
for i in 1 2 3; do trial back0.20 $P/line_back0.20.json 0.05 12 0.20 0.12; done
for i in 1 2 3; do PRE_WAIT=15 trial back0.20 $P/line_back0.20.json 0.05 12 0.20 0.12; done
WS13_WORK=$W $S/ws13-sim/bin/sim down >/dev/null 2>&1; echo MATRIX DONE
