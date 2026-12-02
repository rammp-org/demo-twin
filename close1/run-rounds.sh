#!/usr/bin/env bash
# Three physical open-close cycles on one plant. Stop at the first failed goal or endpoint.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PATH="$HOME/.local/bin:$PATH"
export WS13_WORK="${WS13_WORK:-$HOME/ws13-sim-data-close}" UV_OFFLINE=1
exec 8>"$WS13_WORK/experiment.lock"
flock -n 8
export WS13_BUILD_DIR=$1 WS13_START_STATE=$2 WS13_CABINET_BAY_FILE=$3
build=$4
goal_dir=$5
export WS13_CABINET_INFLATION_M=0.040
export WS13_FRIDGE_PARAMS_FILE=$here/hook.yaml
sim=$here/../bin/sim
trap 'exit 143' INT TERM HUP
nice -n 10 taskset -c 16-23 "$sim" up --case open-102 --build "$build" --planner desktop 8>&-
trap '"$sim" down' EXIT
read -r run <"$WS13_WORK/active/run"
printf '%s\n' "$run" >"$WS13_WORK/rounds.run"
graph=ws13-stack-${run##*.}

angle() {
    python3 - "$run/state.bin" "$1" "$2" <<'PY'
import struct
import sys
with open(sys.argv[1], 'rb') as state:
    for _ in range(30):
        state.seek(0)
        first = state.read(32)
        seq, _, sim, angle = struct.unpack("<QQdd", first)
        state.seek(0)
        if not seq & 1 and first == state.read(32):
            print(f"twin angle {angle:.3f} deg at {sim:.2f} sim s")
            if float(sys.argv[2]) <= angle <= float(sys.argv[3]):
                sys.exit(0)
            sys.exit(1)
sys.exit("no coherent MuJoCo sample")
PY
}

send() {
    local action=$1 record=$2 status=0
    cp "$goal_dir/$action.json" "$run/goal.json"
    rm -f "$run/goal-result.json"
    docker exec "$graph" bash /stack/container.sh goal || status=$?
    if [[ -r $run/goal-result.json ]]; then cp "$run/goal-result.json" "$run/$record.json"; fi
    return "$status"
}
angle -.25 .25
for cycle in 1 2 3; do
    echo "Cycle $cycle"
    if [[ $cycle != 1 ]]; then send look "$cycle-look"; fi
    send open "$cycle-open"
    angle 80 100
    send close "$cycle-close"
    sleep 2
    angle -.25 .25
done
