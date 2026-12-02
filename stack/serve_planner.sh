#!/usr/bin/env bash
# Serve the benchmark cuRobo core with an optional reverse Unix socket tunnel.
set -euo pipefail
[[ $# == 1 && -f $1 ]] || { echo "Usage: $0 HOST_CONFIG" >&2; exit 2; }
source "$1"
: "${WS13_PLANNER_IMAGE:?Set a compatible cuRobo image on the GPU host}"
: "${WS13_PLANNER_CORE:?Set the cuRobo core directory}"
: "${WS13_PLANNER_CONFIG:?Set the Gen1.5 cuRobo config directory}"
: "${WS13_PLANNER_MODEL:?Set the staged robot model directory}"
: "${WS13_PLANNER_BENCH:?Set the directory containing gpu_planner.py}"
: "${WS13_PLANNER_WORK:?Set a Linux filesystem scratch directory}"
mkdir -p "$WS13_PLANNER_WORK"
work=$(mktemp -d "$WS13_PLANNER_WORK/planner.XXXXXXXX")
name=ws13-planner-${work##*.}
echo "Planner scratch: $work"
mkdir -p "$work/cache" "$work/tmp"
tunnel=
remove_stale_tunnel() {
    # The inbound sshd can leave its Unix socket pathname after disconnect.
    # Keep a live listener untouched if a replacement is already using it.
    ssh -T -o BatchMode=yes -o UpdateHostKeys=no "$WS13_PLANNER_FORWARD_HOST" \
        bash -s -- "$WS13_PLANNER_FORWARD_SOCKET" <<'REMOTE'
socket=$1
if [[ -S $socket ]] && ! ss -Hxl | grep -F -- "$socket" >/dev/null; then
    rm -- "$socket"
fi
REMOTE
}
cleanup() {
    if [[ -n $tunnel ]]; then kill -TERM "$tunnel" 2>/dev/null || true; fi
    docker stop -t 2 "$name" >/dev/null 2>&1 || true
    if [[ -n ${monitor:-} ]]; then
        kill -TERM "$monitor" 2>/dev/null || true
        wait "$monitor" 2>/dev/null || true
    fi
    if [[ -n $tunnel ]]; then
        wait "$tunnel" 2>/dev/null || true
        remove_stale_tunnel || true
    fi
    if [[ -n ${launcher:-} ]]; then wait "$launcher" 2>/dev/null || true; fi
    docker ps --filter "name=$name" --format '{{.Names}}'
    pgrep -af "[g]pu_planner.py.*$name|[s]sh.*$work/$name.sock" || true
}
trap cleanup EXIT
trap 'exit 143' TERM INT HUP

extra=()
if [[ -n ${WS13_PLANNER_ROS:-} ]]; then
    extra+=(-v "$WS13_PLANNER_ROS:/opt/ros:ro")
fi
if [[ ${WS13_PLANNER_EXCLUSIVE:-0} == 1 ]]; then
    active=$(docker ps --format '{{.Names}}' | grep -E '^ws11-' || true)
    [[ -z $active ]] || { printf 'GPU window is busy. Active WS11 containers:\n%s\n' "$active" >&2; exit 75; }
    active=$(nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader)
    [[ -z $active ]] || { printf 'GPU compute is busy:\n%s\n' "$active" >&2; exit 75; }
fi
cat >"$work/run.py" <<'PY'
import os
import runpy
import sys

limit_mib = int(os.environ["WS13_CUDA_ALLOCATOR_MIB"])
if limit_mib:
    import torch

    total_bytes = torch.cuda.get_device_properties(0).total_memory
    torch.cuda.set_per_process_memory_fraction(min(1., limit_mib * 2**20 / total_bytes), 0)
sys.argv[0] = "/bench/gpu_planner.py"
runpy.run_path(sys.argv[0], run_name="__main__")
PY
nice -n 15 docker run --rm --name "$name" --network none --pull never --cpus 1 --memory 10g --gpus all \
    --user "$(id -u):$(id -g)" -e HOME=/work/tmp -e TMPDIR=/work/tmp -e "ROS_DOMAIN_ID=${WS13_ROS_DOMAIN_ID:-46}" \
    -e XDG_CACHE_HOME=/work/cache -e CUDA_CACHE_PATH=/work/cache/nv -e PYTHONPATH=/core \
    -e "WS13_CUDA_ALLOCATOR_MIB=${WS13_CUDA_ALLOCATOR_MIB:-0}" -e PYTHONDONTWRITEBYTECODE=1 \
    -v "$WS13_PLANNER_CORE:/core:ro" -v "$WS13_PLANNER_BENCH:/bench:ro" \
    -v "$WS13_PLANNER_MODEL:/work/model:ro" -v "$WS13_PLANNER_CONFIG:/work/model/config:ro" \
    -v "$work:/work" "${extra[@]}" \
    --entrypoint nice "$WS13_PLANNER_IMAGE" -n 15 python3 -u /work/run.py --assets /work/model \
    --socket /work/$name.sock --seed 1531 --collision-cache-obb 60 >"$work/planner.log" 2>&1 &
launcher=$!
if [[ ${WS13_PLANNER_EXCLUSIVE:-0} == 1 ]]; then
    (
        while kill -0 "$launcher" 2>/dev/null; do
            own_pid=$(docker inspect --format '{{.State.Pid}}' "$name" 2>/dev/null || true)
            other_containers=$(docker ps --format '{{.Names}}' | grep -E '^ws11-' || true)
            gpu_rows=$(nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader,nounits)
            if [[ -n $gpu_rows ]]; then
                printf '%s\t%s\n' "$(date -Iseconds)" "$gpu_rows" >>"$work/gpu-usage.tsv"
            fi
            violation=$(awk -F, -v pid="$own_pid" -v limit="${WS13_GPU_LIMIT_MIB:-5700}"                 'NF >= 2 && ($1 != pid || $2 >= limit) { print }' <<<"$gpu_rows")
            if [[ -n $other_containers || -n $violation ]]; then
                printf 'Ending exclusive GPU run. WS11 containers: %s; GPU rows: %s\n' "$other_containers" "$violation" >&2
                docker stop -t 2 "$name" >/dev/null 2>&1 || true
                exit 75
            fi
            sleep .5
        done
    ) >"$work/gpu-budget.log" 2>&1 &
    monitor=$!
fi
for ((i=0; i<240; i++)); do
    [[ -S $work/$name.sock ]] && break
    kill -0 "$launcher" 2>/dev/null || { cat "$work/planner.log"; exit 1; }
    sleep .5
done
[[ -S $work/$name.sock ]] || { cat "$work/planner.log"; exit 1; }
echo "Planner ready at $work/$name.sock ($name)"
if [[ -n ${WS13_PLANNER_FORWARD_HOST:-} ]]; then
    : "${WS13_PLANNER_FORWARD_SOCKET:?Set the socket path on muk}"
    [[ $WS13_PLANNER_FORWARD_SOCKET =~ ^/[a-zA-Z0-9_./-]+$ ]] ||
        { echo "Use an absolute forward socket path without shell metacharacters." >&2; exit 2; }
    remove_stale_tunnel
    (
        cd "$work"
        exec ssh -NT -o BatchMode=yes -o ExitOnForwardFailure=yes -o UpdateHostKeys=no \
            -R "$WS13_PLANNER_FORWARD_SOCKET:/proc/self/cwd/$name.sock" "$WS13_PLANNER_FORWARD_HOST"
    ) &
    tunnel=$!
fi
jobs=("$launcher")
if [[ -n $tunnel ]]; then jobs+=("$tunnel"); fi
if [[ -n ${monitor:-} ]]; then jobs+=("$monitor"); fi
wait -n "${jobs[@]}"
