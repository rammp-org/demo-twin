#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH" WS13_WORK="$HOME/ws13-sim-data-mw" WS13_ROS_DOMAIN_ID=47
export WS13_CAPABILITY_REPO="$WS13_WORK/capability" WS13_RUN_ROOT="$WS13_WORK"
export WS13_PLANNER_SOCKET="$WS13_WORK/peer.sock"
export WS13_MICROWAVE_CASE="$WS13_WORK/cases/$1" WS13_RUN_POINTER="$WS13_WORK/cases/$1/run.path"
station=fridge
export WS13_MICROWAVE_CONTROL=0
if [[ $6 == control* ]]; then
    station=microwave
    export WS13_MICROWAVE_CONTROL=1
fi
export WS13_ACTION_ENDPOINT="/$station/execute_action"
export WS13_KITCHEN="$WS13_MICROWAVE_CASE/kitchen.xml"
if [[ -r $WS13_MICROWAVE_CASE/start.json ]]; then
    export WS13_START_STATE="$WS13_MICROWAVE_CASE/start.json"
fi
build="$WS13_WORK/build"
if [[ ${9:-nominal} == today ]]; then build="$WS13_WORK/build-today"; fi
taskset -c 32-47 nice -n 15 ws13-sim/env/python.sh ws13-sim/mw1/prepare.py \
    "$build/kitchen.xml" "$WS13_MICROWAVE_CASE" --x "$2" --y "$3" --depth "$4" --target "$7" --lag "$8" --tilt "${10:-5}"
python3 - "$WS13_MICROWAVE_CASE/goal.json" "$station" "$5" "$6" <<'PY'
import json
from pathlib import Path
import sys

file, station, height, route = sys.argv[1:]
params = dict(execute=route != "hook-dry", speed=.3, push_open=route != "control-pull", base_moves=False)
if station == "fridge":
    params.update(profile="hook", hook_fallback=False, grasp_offset_m=float(height))
Path(file).write_text(json.dumps(dict(engine_id=station, action_id="open", params_json=params)))
PY
status=0
taskset -c 32-47 nice -n 15 ws13-sim/stack/run.sh planner-rpc "$WS13_MICROWAVE_CASE/goal.json" || status=$?
if [[ -r $WS13_RUN_POINTER ]]; then
    run=$(cat "$WS13_RUN_POINTER")
    taskset -c 32-47 nice -n 15 ws13-sim/env/python.sh ws13-sim/mw1/results.py "$run" \
        | tee "$WS13_MICROWAVE_CASE/result.json"
fi
exit "$status"
