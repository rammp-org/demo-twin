#!/usr/bin/env bash
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PATH="$HOME/.local/bin:$PATH"
export WS13_WORK="${WS13_WORK:-$HOME/ws13-sim-data-close}" UV_OFFLINE=1
exec 8>"$WS13_WORK/experiment.lock"
flock -n 8
case_dir=$WS13_WORK/cases/close3-nominal-0
sim=$here/../bin/sim
export WS13_BUILD_DIR=$case_dir WS13_START_STATE=$case_dir/start.json
trap '"$sim" down' EXIT
trap 'exit 143' TERM HUP INT
nice -n 10 taskset -c 16-23 "$sim" up --case open-102 --build "$WS13_WORK/builds/close3-calibration" --planner desktop 8>&-
read -r run <"$WS13_WORK/active/run"
printf '%s\n' "$run" >"$WS13_WORK/close3-cancel-$1-${3:-1}.run"
cp "$case_dir/door.json" "$run/data/door.json"
cp "$here/../close2/cancel.py" "$run/close3-cancel.py"
docker exec "ws13-stack-${run##*.}" bash -c '
    source /opt/ros/humble/setup.bash
    source /ws/install/setup.bash
    source /runtime/install/local_setup.bash
    source /runtime/colcon-install/local_setup.bash
    exec python3 /run-ws13/close3-cancel.py /run-ws13 "$@"
' close3-cancel "$@"
sleep 2
