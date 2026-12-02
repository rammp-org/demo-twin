#!/usr/bin/env bash
# Start one isolated desktop planner for a single remote experiment.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
config=$1
shift
: "${WS13_CLOSE2_SCRATCH:?Set a dedicated planner scratch directory outside the home filesystem}"
cd "$WS13_CLOSE2_SCRATCH"
exec 9>.close2-planner.lock
flock -n 9 || { echo "A CLOSE2 planner is already starting, running or stopping"; exit 75; }
unset SSH_AUTH_SOCK
while read -r running; do
    mounts=$(docker inspect --format '{{range .Mounts}}{{println .Source}}{{end}}' "$running" 2>/dev/null) || continue
    if [[ $mounts == *"$PWD/planner."* ]]; then
        echo "Existing CLOSE2 planner container $running"
        exit 75
    fi
done < <(docker ps --filter name=ws13-planner- --format '{{.Names}}')
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
[[ $used -lt 10000 ]] || { echo "GPU reserve unavailable (${used} MiB)"; exit 75; }
log=$(mktemp ./desktop.XXXXXXXX.log)
bash "${WS13_CLOSE_PLANNER_LAUNCHER:-$here/../stack/serve_planner.sh}" "$config" >"$log" 2>&1 &
peer=$!
tunnel_ctl=
name=
gpu_watch=
cleanup() {
    if [[ -n $gpu_watch ]]; then
        kill -TERM "$gpu_watch" 2>/dev/null || true
        wait "$gpu_watch" 2>/dev/null || true
    fi
    if [[ -n $tunnel_ctl ]]; then ssh -S "$tunnel_ctl" -O exit muk 2>/dev/null || true; fi
    kill -TERM "$peer" 2>/dev/null || true
    wait "$peer" 2>/dev/null || true
    if [[ -n $name ]]; then
        if [[ -n $(docker ps --filter "name=^/$name$" --format '{{.Names}}') ]]; then
            docker stop -t 2 "$name"
        fi
        docker ps --filter "name=$name" --format '{{.Names}}'
        pgrep -af "[s]sh.*$name.sock|[g]pu_planner.py.*$name" || true
    fi
    ssh muk 'w=$HOME/ws13-sim-data-close; if [[ -S $w/peer.sock ]] && ! ss -Hxl | grep -F "$w/peer.sock"; then rm -f "$w/peer.sock"; fi; pgrep -af "[c]alibrated_device.py.*ws13-sim-data-close|[r]ender_camera.py.*ws13-sim-data-close" || true; docker ps --format "{{.Names}}"'
}
trap cleanup EXIT
trap 'exit 143' TERM HUP INT
for ((i=0; i<240; i++)); do
    ready=$(awk '/^Planner ready at / {print $4; exit}' "$log")
    [[ -z $ready ]] || break
    kill -0 "$peer" 2>/dev/null || { cat "$log"; exit 1; }
    sleep .5
done
[[ -n $ready ]] || { cat "$log"; exit 1; }
name=$(basename "$ready" .sock)
socket="$(basename "$(dirname "$ready")")/$name.sock"
tunnel_ctl="$(dirname "$socket")/tunnel.ctl"
ssh -fNT -M -S "$tunnel_ctl" -o BatchMode=yes -o ExitOnForwardFailure=yes -R "/home/swapnil/ws13-sim-data-close/peer.sock:./$socket" muk
(
    owned=$(docker inspect --format '{{.State.Pid}}' "$name")
    while kill -0 "$peer" 2>/dev/null; do
        total=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits)
        usage=$(nvidia-smi --query-compute-apps=pid,used_gpu_memory --format=csv,noheader,nounits)
        own=$(awk -F, -v pid="$owned" '$1 == pid { print $2 + 0; exit }' <<<"$usage")
        printf '%s\t%s\t%s\n' "$(date -Iseconds)" "$total" "${own:-0}" >>"${log%.log}.gpu.tsv"
        if (( total >= 14000 || ${own:-0} >= 5700 )); then
            echo "Closing $name at GPU budget (total $total MiB, own ${own:-0} MiB)" >&2
            docker stop -t 2 "$name" >/dev/null || true
            break
        fi
        sleep 2
    done
) 9>&- &
gpu_watch=$!
ssh -S "$tunnel_ctl" muk "$@"
