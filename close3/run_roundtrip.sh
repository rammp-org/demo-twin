#!/usr/bin/env bash
# Open with the archived run-127 look, then use live depth for the parked close.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
root=$here/..
export PATH="$HOME/.local/bin:$PATH"
export WS13_WORK="${WS13_WORK:-$HOME/ws13-sim-data-close}" UV_OFFLINE=1
export ROS_DOMAIN_ID=46 ROS_LOCALHOST_ONLY=1
exec 8>"$WS13_WORK/experiment.lock"
flock -n 8
case_dir=$WS13_WORK/cases/${WS13_CLOSE3_ROUNDTRIP_CASE:-close3-roundtrip}
export WS13_KITCHEN=$case_dir/contact/kitchen.xml WS13_START_STATE=$case_dir/start.json
export WS13_REPLAY_CASE=$case_dir/dynamics.json WS13_FRIDGE_PARAMS_FILE=$case_dir/hook.yaml
export WS13_CABINET_BAY_FILE=$case_dir/cabinet-bay.yaml WS13_CABINET_INFLATION_M=.040
export WS13_CAPABILITY_REPO=$WS13_WORK/builds/close3-calibration WS13_STAGE_VIZ=1
export WS13_CHAIR_KIT=$WS13_WORK/chair-kit/prepare.py
export WS13_RECORDED_OBSERVATION=1 WS13_DETECTIONS=recorded
export WS13_PLANNER_SOCKET=$WS13_WORK/peer.sock
export WS13_ACTION_ENDPOINT=/fridge/execute_action WS13_PERSIST=1 WS13_RUN_ROOT=$WS13_WORK
export WS13_RUN_POINTER=$case_dir/roundtrip.run
rm -f "$WS13_RUN_POINTER"
nice -n 10 taskset -c 16-23 "$root/stack/run.sh" planner-rpc 8>&- >"$case_dir/stack.log" 2>&1 &
launcher=$!
graph=
cleanup() {
    if [[ -n $graph ]]; then docker stop -t 2 "$graph" >/dev/null 2>&1 || true; fi
    kill -TERM "$launcher" 2>/dev/null || true
    wait "$launcher" || true
    docker ps --format '{{.Names}}'
    pgrep -af '[c]alibrated_device.py.*ws13-sim-data-close|[r]ender_camera.py.*ws13-sim-data-close' || true
}
trap cleanup EXIT
trap 'exit 143' TERM HUP INT
for ((i=0; i<150; i++)); do
    kill -0 "$launcher" || { cat "$case_dir/stack.log"; exit 1; }
    if [[ -s $WS13_RUN_POINTER ]]; then
        read -r run <"$WS13_RUN_POINTER"
        graph=ws13-stack-${run##*.}
        if [[ -f $run/ready ]]; then break; fi
    fi
    sleep 1
done
[[ -f ${run:-/nonexistent}/ready ]] || { cat "$case_dir/stack.log"; exit 1; }
cp "$case_dir/open.json" "$run/goal.json"
status=0
timeout 120 docker exec "$graph" bash /stack/container.sh goal || status=$?
cp "$run/goal-result.json" "$run/open-result.json"
if [[ $status == 0 ]]; then
    cp "$here/../close2/close.json" "$run/goal.json"
    rm -f "$run/goal-result.json"
    timeout 160 docker exec "$graph" bash /stack/container.sh goal || status=$?
    cp "$run/goal-result.json" "$run/close-result.json"
fi
printf '%s\n' "$run"
exit "$status"
