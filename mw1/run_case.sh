#!/usr/bin/env bash
# Run one case from the desktop, with a separate GPU peer and a fresh graph.
set -euo pipefail
(( $# >= 9 && $# <= 11 )) || { echo "usage: $0 CONFIG CASE X Y DEPTH_M HEIGHT_M hook|hook-dry|control|control-pull TARGET_DEG LAG_DEG [nominal|today [TILT_DEG]]" >&2; exit 2; }
config=$(realpath "$1")
label=$2
[[ $label =~ ^[A-Za-z0-9_-]+$ ]] || exit 2
# The next values go into the remote shell command.
for value in "$3" "$4" "$5" "$6" "$8" "$9"; do [[ $value =~ ^-?[0-9]*\.?[0-9]+$ ]] || exit 2; done
[[ $7 == hook || $7 == hook-dry || $7 == control || $7 == control-pull ]] || exit 2
model_variant=${10:-nominal}
[[ $model_variant == nominal || $model_variant == today ]] || exit 2
tilt=${11:-5}
[[ $tilt =~ ^-?[0-9]+$ ]] || exit 2
here=$(cd "$(dirname "$0")" && pwd)
unset SSH_AUTH_SOCK
export WS13_ROS_DOMAIN_ID=47
source "$config"
gpu_used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
(( gpu_used < 14336 )) || { echo "GPU has $gpu_used MiB in use"; exit 75; }
scratch="$WS13_PLANNER_WORK/$label"
mkdir -p "$scratch"
remote="cd ~/ws13-sim-mw && ws13-sim/mw1/run_on_muk.sh"
peer=
watcher=
cleanup() {
    [[ -z $watcher ]] || kill "$watcher" 2>/dev/null || true
    if [[ $peer ]]; then
        kill -TERM "$peer" 2>/dev/null || true
        wait "$peer" || true
    fi
    docker ps --format '{{.Names}} {{.Mounts}}' | awk '/ws13-planner/ && /\/mw1\/runtime/'
    pgrep -af '[s]sh.*ws13-sim-data-mw/peer.sock' || true
    ssh -nT muk 'docker ps --format "{{.Names}} {{.Mounts}}" | awk "/ws13-sim-data-mw/"; pgrep -af "[p]ython.*ws13-sim-data-mw/(cases|run\\.)" || true'
}
trap cleanup EXIT
trap 'exit 143' TERM INT HUP
"$here/../stack/serve_planner.sh" "$config" > "$scratch/planner.log" 2>&1 &
peer=$!
for attempt in {1..60}; do
    kill -0 "$peer" || { cat "$scratch/planner.log"; exit 1; }
    if [[ -r $scratch/planner.log ]] && grep -q 'Planner ready at' "$scratch/planner.log"; then
        container=$(sed -n 's/.*(\(ws13-planner-[^)]*\)).*/\1/p' "$scratch/planner.log")
        if ssh -nT muk 'test -S ~/ws13-sim-data-mw/peer.sock'; then break; fi
    fi
    sleep 1
done
if [[ ${container:-} ]]; then
    (
        pid=$(docker inspect --format '{{.State.Pid}}' "$container")
        while kill -0 "$pid" 2>/dev/null; do
            rows=$(nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader,nounits)
            used=$(awk -F, -v pid="$pid" '$1 == pid {print $2+0}' <<<"$rows")
            if [[ $used ]]; then
                echo "$used"
                if (( used >= 5900 )); then docker stop -t 2 "$container" >&2; exit 75; fi
            fi
            sleep .5
        done
    ) > "$scratch/gpu-mib.log" &
    watcher=$!
fi
ssh -nT muk "$remote $label $3 $4 $5 $6 $7 $8 $9 $model_variant $tilt" | tee "$scratch/action.log"
