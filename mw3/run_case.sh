#!/usr/bin/env bash
# Run one isolated case from the GPU desktop and check both hosts on exit.
set -euo pipefail
(( $# == 9 )) || { echo "usage: $0 DESKTOP_CONFIG LABEL X Y DEPTH TARGET dry|powered today|nominal stock|trial" >&2; exit 2; }
config=$(realpath "$1")
shift
[[ $1 =~ ^mw3-[a-z0-9-]+$ && $6 =~ ^(dry|powered)$ && $7 =~ ^(today|nominal)$ && $8 =~ ^(stock|trial)$ ]] || exit 2
for value in "$2" "$3" "$4" "$5"; do [[ $value =~ ^-?[0-9]*\.?[0-9]+$ ]] || exit 2; done
source "$config"
: "${MW3_REMOTE_WORK:?Set the Muk scratch directory}"
: "${MW3_REMOTE_MW2:?Set the Muk MW2 data directory}"
: "${MW3_REMOTE_PYTHON:?Set the Muk Python interpreter}"
: "${MW3_SERVE_PLANNER:?Set the path to the planner launcher with container name mw3-planner}"
export WS13_ROS_DOMAIN_ID=47
unset SSH_AUTH_SOCK
mkdir -p "$WS13_PLANNER_WORK"
exec 9>"$WS13_PLANNER_WORK/campaign.lock"
flock -n 9 || exit 75
priority_planner() {
    docker ps --format '{{.Names}}' | awk '$0 != "mw3-planner" && /(^|-)planner(-|$)/ {found=1} END {exit !found}'
}
available() {
    local used
    used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
    (( used < 14336 )) && ! priority_planner &&
        [[ -z $(docker ps --filter 'name=^/mw3-planner$' --format '{{.Names}}') ]]
}
for ((sample=0; sample<4; sample++)); do
    available || exit 75
    sleep 1
done
label=$1
case_log="$WS13_PLANNER_WORK/$label.log"
peer=
watch=
preempt="$WS13_PLANNER_WORK/$label.preempted"
rm -f -- "$preempt"
cleanup() {
    [[ -z $watch ]] || { kill -TERM "$watch" 2>/dev/null || true; wait "$watch" || true; }
    [[ -z $peer ]] || { kill -TERM "$peer" 2>/dev/null || true; wait "$peer" || true; }
    docker stop -t 2 mw3-planner >/dev/null 2>&1 || true
    docker ps --filter 'name=^/mw3-planner$' --format '{{.Names}}'
    pgrep -af '^[^ ]*python[^ ]* .*/work/run.py .*mw3-planner.sock|^[^ ]*ssh[^ ]* .*ws11-fridge-mw3/peer.sock' || true
    ssh -nT "$WS13_PLANNER_FORWARD_HOST" 'docker ps --filter name=mw3-stack --format "{{.Names}}"; pgrep -af "^[^ ]*python[^ ]* .*/ws11-fridge-mw3/" || true'
    local folder
    folder=$(sed -n 's/^Planner scratch: //p' "$case_log" | head -1)
    if [[ $folder == "$WS13_PLANNER_WORK"/planner.* && -d $folder ]]; then
        cp "$folder/planner.log" "$WS13_PLANNER_WORK/$label.planner.log"
        rm -rf -- "$folder"
    fi
}
trap cleanup EXIT
trap 'exit 143' TERM INT HUP
bash "$MW3_SERVE_PLANNER" "$config" >"$case_log" 2>&1 &
peer=$!
(
    while kill -0 "$peer" 2>/dev/null; do
        own=$(docker inspect --format '{{.State.Pid}}' mw3-planner 2>/dev/null || true)
        used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
        rows=$(nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader,nounits)
        alloc=$(awk -F, -v pid="$own" '$1 == pid {print $2+0}' <<<"$rows")
        printf '%s %s\n' "$used" "${alloc:-0}"
        if (( used >= 14336 || ${alloc:-0} >= 5700 )) || priority_planner; then
            touch "$preempt"
            kill -TERM "$peer" 2>/dev/null || true
            exit 75
        fi
        sleep .5
    done
) >"$WS13_PLANNER_WORK/$label.gpu.tsv" &
watch=$!
for attempt in {1..100}; do
    [[ ! -e $preempt ]] || exit 75
    kill -0 "$peer" || { cat "$case_log"; exit 1; }
    if grep -q 'Planner ready at' "$case_log" && ssh -nT "$WS13_PLANNER_FORWARD_HOST" "ss -Hxl | grep -Fq '$WS13_PLANNER_FORWARD_SOCKET'"; then
        break
    fi
    if (( attempt == 100 )); then cat "$case_log"; exit 1; fi
    sleep .5
done
printf -v remote '%q ' env "MW3_WORK=$MW3_REMOTE_WORK" "MW3_MW2_WORK=$MW3_REMOTE_MW2" "MW3_PYTHON=$MW3_REMOTE_PYTHON" \
    timeout --kill-after=15s 200s taskset -c 32-43 nice -n 15 "$MW3_REMOTE_WORK/sim/ws13-sim/mw3/run_on_muk.sh" "$@"
code=0
ssh -nT "$WS13_PLANNER_FORWARD_HOST" "$remote" >"$WS13_PLANNER_WORK/$label.action.log" 2>&1 || code=$?
[[ ! -e $preempt ]] || exit 75
exit "$code"
