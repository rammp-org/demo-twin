#!/usr/bin/env bash
# muk: bring up the STUNE1 moving-base twin (cpu-smoke, no planner). usage: up.sh CASE [base|hold]
set -euo pipefail
here=$HOME/ws13-sim-stune1/ws13-sim
export PATH="$HOME/.local/bin:$PATH" WS13_WORK=$HOME/ws13-sim-data-stune1 UV_OFFLINE=1
case_dir=$WS13_WORK/cases/$1
export WS13_DRIVER_BIN=/drv-binaries/${2:-base}/ros/kinova_gen3_node
export WS13_BUILD_DIR=$case_dir WS13_START_STATE=$case_dir/start.json
nice -n 10 taskset -c 16-23 "$here/bin/sim" up --case open-102 --build "$WS13_WORK/builds/7d80d92"
read -r run <"$WS13_WORK/active/run"
echo "RUN $run"
