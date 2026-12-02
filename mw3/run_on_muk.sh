#!/usr/bin/env bash
set -euo pipefail
: "${MW3_WORK:?Set the private Muk scratch directory}"
: "${MW3_MW2_WORK:?Set the MW2 data directory}"
: "${MW3_PYTHON:?Set a Python interpreter with the WS13 simulation dependencies}"
export WS13_WORK=$MW3_WORK WS13_PYTHON=$MW3_PYTHON WS13_STACK_STAGE="$MW3_MW2_WORK/stack"
export WS13_RUN_ROOT=$MW3_WORK WS13_CAPABILITY_REPO="$MW3_WORK/capability"
export WS13_PLANNER_SOCKET="$MW3_WORK/peer.sock" WS13_ROS_DOMAIN_ID=47
export WS13_ACTION_ENDPOINT=/fridge/execute_action
export PYTHONDONTWRITEBYTECODE=1 UV_CACHE_DIR=/mnt/data/ws11-fridge-monday/uv-cache
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 LP_NUM_THREADS=2
export XDG_CACHE_HOME="$MW3_WORK/cache" TMPDIR="$MW3_WORK/tmp" ROS_LOG_DIR="$MW3_WORK/tmp"
export WS13_MICROWAVE_CASE="$MW3_WORK/cases/$1" WS13_RUN_POINTER="$MW3_WORK/cases/$1/run.path"
here=$(cd "$(dirname "$0")" && pwd)
build="$MW3_MW2_WORK/build"
if [[ $7 == today ]]; then build="$MW3_MW2_WORK/build-today"; fi
extra=()
if [[ $8 == trial ]]; then extra+=(--contact-trial); fi
mkdir -p "$MW3_WORK"/{cases,cache,tmp}
rm -f -- "$WS13_RUN_POINTER" "$WS13_MICROWAVE_CASE"/{result,mesh,checked}.json
"$MW3_PYTHON" "$here/prepare.py" "$build/kitchen.xml" "$WS13_MICROWAVE_CASE" \
    --x "$2" --y "$3" --depth "$4" --target "$5" "${extra[@]}"
export WS13_KITCHEN="$WS13_MICROWAVE_CASE/kitchen.xml"
if [[ $8 == trial ]]; then WS13_KITCHEN="$WS13_MICROWAVE_CASE/contact/kitchen.xml"; fi
"$MW3_PYTHON" - "$WS13_MICROWAVE_CASE/goal.json" "$6" <<'PY'
import json
from pathlib import Path
import sys

params = dict(execute=sys.argv[2] == "powered", speed=.3, push_open=True, base_moves=False,
              profile="hook", hook_fallback=False, grasp_offset_m=.035)
Path(sys.argv[1]).write_text(json.dumps(dict(engine_id="fridge", action_id="open", params_json=params)))
PY
status=0
"$here/../stack/run.sh" planner-rpc "$WS13_MICROWAVE_CASE/goal.json" || status=$?
if [[ -s $WS13_RUN_POINTER ]]; then
    run=$(cat "$WS13_RUN_POINTER")
    "$MW3_PYTHON" "$here/../mw1/results.py" "$run" >"$WS13_MICROWAVE_CASE/result.json"
    if [[ -s $run/checked-hook.json ]]; then
        "$MW3_PYTHON" "$here/../mw2/replay.py" "$run" >"$WS13_MICROWAVE_CASE/checked.json"
    fi
    if [[ $6 == powered && -s $run/trace.npz ]]; then
        "$MW3_PYTHON" "$here/../mw2/replay.py" "$run" --powered >"$WS13_MICROWAVE_CASE/mesh.json"
    fi
fi
exit "$status"
