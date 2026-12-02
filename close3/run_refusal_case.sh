#!/usr/bin/env bash
# Exercise a pre-motion survey refusal on the isolated CPU twin.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PATH="$HOME/.local/bin:$PATH"
export WS13_WORK="${WS13_WORK:-$HOME/ws13-sim-data-close}" UV_OFFLINE=1
exec 8>"$WS13_WORK/experiment.lock"
flock -n 8
case_dir=$WS13_WORK/cases/$1
goal=$2
build=$3
sim=$here/../bin/sim
export WS13_BUILD_DIR=$case_dir WS13_START_STATE=$case_dir/start.json
if [[ ! -f $case_dir/kitchen.xml ]]; then
    read -r config <"$case_dir/kitchen.config"
    nice -n 10 taskset -c 16-23 "$here/../env/python.sh" "$here/../env/generate.py" \
        --arm-assets "$HOME/atdev/ramms-sim-src/mujoco" --config "$config" \
        --out "$case_dir" --look "$case_dir/look.json"
fi
run=
shutdown() {
    "$sim" down
}
trap 'exit 143' TERM HUP INT
trap shutdown EXIT
nice -n 10 taskset -c 16-23 "$sim" up --case open-102 --build "$build" 8>&-
read -r run <"$WS13_WORK/active/run"
printf '%s\n' "$run" >"$case_dir/run.path"
cp "$case_dir/door.json" "$run/data/door.json"
cp "$goal" "$run/goal.json"
start=$(date +%s.%N)
status=0
docker exec "ws13-stack-${run##*.}" bash /stack/container.sh goal || status=$?
finish=$(date +%s.%N)
python3 -c 'import sys; print(float(sys.argv[2]) - float(sys.argv[1]))' "$start" "$finish" >"$run/wall-s"
shutdown
trap - EXIT
# The common measurement reader counts planner requests. A CPU-only
# refusal has none and the stack does not create this optional log.
touch "$run/planner.log"
nice -n 10 taskset -c 16-23 "$here/../env/python.sh" "$here/../close1/measure.py" "$run" >"$case_dir/metrics.tmp"
mv "$case_dir/metrics.tmp" "$case_dir/metrics.json"
exit "$status"
