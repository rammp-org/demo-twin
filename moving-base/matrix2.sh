#!/usr/bin/env bash
# muk: STUNE1 base-close twin matrix, round 2. Log: ~/ws13-sim-stune1/matrix2.log
set -u
S=$HOME/ws13-sim-stune1; P=$S/plans; W=$HOME/ws13-sim-data-stune1; py() { (cd $S/ws13-sim; PATH=$HOME/.local/bin:$PATH UV_OFFLINE=1 env/python.sh "$@"); }
trial() { echo "== $*"; bash $S/trial.sh "$@" | grep -v "^RUN\|MIB state now"; f=$(ls -t $W/run.*/stune1/base_close.csv 2>/dev/null | head -1); [[ -z $f ]] || cp $f $P/trace-$1-$(date +%H%M%S).csv; }
trial back0.20 $P/line_back0.20.json 0.03 12 0.20 0.12
cp $S/scripts/line_182111.py.json $(cat $W/active/run)/line_orig.json
for y in 10 -10; do  # a chair turned +-10 deg, 20 cm back
  bash $S/tx.sh plan_back.py /run-ws13/line_orig.json 0.20 0.12 /run-ws13/line_b20y$y.json $y 2>&1 | grep -v pybullet
  cp $(cat $W/active/run)/line_b20y$y.json $P/
  py ../scripts/make_case.py $W/cases/base-94 $W/cases/b20y$y $W/prepush_181945.json $P/line_b20y$y.json 0.20 $y | tail -1
done
trial back0.15 $P/line_back0.15.json 0.03 12 0.15 0.12
trial b20y10 $P/line_b20y10.json 0.03 12 0.20 0.12
trial b20y-10 $P/line_b20y-10.json 0.03 12 0.20 0.12
trial back0.20 $P/line_back0.20.json 0.05 12 0.20 0.12
WS13_WORK=$W $S/ws13-sim/bin/sim down >/dev/null 2>&1; echo MATRIX DONE
