#!/usr/bin/env bash
# muk: fresh twin on CASE, then run base_close.py with ARGS; prints the plant door and base at the end. usage: trial.sh CASE PLAN_JSON ARGS...
set -uo pipefail
export PATH=$HOME/.local/bin:$PATH WS13_WORK=$HOME/ws13-sim-data-stune1
c=$1; plan=$2; shift 2
$HOME/ws13-sim-stune1/ws13-sim/bin/sim down >/dev/null 2>&1
timeout 200 bash $HOME/ws13-sim-stune1/up.sh "$c" base 2>&1 | tail -1
run=$(cat $WS13_WORK/active/run); cp $plan $run/line.json
sleep ${PRE_WAIT:-0}; timeout 180 bash $HOME/ws13-sim-stune1/tx.sh base_close.py /run-ws13/line.json "$@" 2>&1 | grep -v pybullet
sleep 2; python3 $HOME/ws13-sim-stune1/door.py $run/state.bin
