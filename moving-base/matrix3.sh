#!/usr/bin/env bash
# muk: round 3: settle-then-anchor; repeat the fast case and the turned cases; base-needed planner. Log: matrix3.log
set -u
S=$HOME/ws13-sim-stune1; P=$S/plans; W=$HOME/ws13-sim-data-stune1
trial() { echo "== $*"; bash $S/trial.sh "$@" | grep -v "^RUN\|MIB state now"; f=$(ls -t $W/run.*/stune1/base_close.csv 2>/dev/null | head -1); [[ -z $f ]] || cp $f $P/trace-$1-$(date +%H%M%S).csv; }
for i in 1 2 3; do trial back0.20 $P/line_back0.20.json 0.05 12 0.20 0.12; done
trial b20y10 $P/line_b20y10.json 0.05 12 0.20 0.12
cp $S/scripts/line_182111.py.json $(cat $W/active/run)/line_orig.json
for b in 0 0.10 0.20; do bash $S/tx.sh plan_back.py /run-ws13/line_orig.json $b 0.12 /run-ws13/nb$b.json 2>&1 | grep -v pybullet; done
WS13_WORK=$W $S/ws13-sim/bin/sim down >/dev/null 2>&1; echo MATRIX DONE
