#!/usr/bin/env bash
# Run independent plants sequentially, with one desktop planner per case.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[[ $# == 2 ]] || { echo "usage: $0 DESKTOP_PLANNER_CONFIG CAPABILITY_COMMIT" >&2; exit 2; }
config=$1
commit=$2
[[ $commit =~ ^[0-9a-f]{40}$ ]] || exit 2
: "${WS13_CLOSE3_SCRATCH:?Set the desktop scratch path}"
export WS13_CLOSE2_SCRATCH=$WS13_CLOSE3_SCRATCH
export WS13_CLOSE_PLANNER_LAUNCHER=$here/../stack/serve_planner.sh
export UV_CACHE_DIR=/mnt/data/ws11-fridge-monday/uv-cache
cases=$(ssh -o BatchMode=yes muk 'cat ~/ws13-sim-data-close/cases/matrix.txt')
while IFS= read -r key; do
    [[ $key =~ ^d[0-9]{2}-x[-+][0-9]+-y[-+][0-9]+-yaw[-+][0-9]+-a[0-9]{2,3}$ ]] || exit 2
    if [[ -f $WS13_CLOSE3_SCRATCH/stop-grid ]]; then exit 0; fi
    staged="close3-grid-$key"
    remote='w=$HOME/ws13-sim-data-close; t=$HOME/ws13-sim-close/ws13-sim;'
    if ssh -o BatchMode=yes muk "$remote
        c=\$w/cases/$staged
        test -s \"\$c/metrics.json\" &&
            read -r run <\"\$c/run.path\" &&
            test \"\$(cat \"\$run/capability-commit\")\" = '$commit'
    "; then
        continue
    fi
    printf '%s %s\n' "$(date -Iseconds)" "$key"
    status=0
    bash "$here/../close2/run_peer.sh" "$config" \
        "$remote bash \"\$t/close1/run-case.sh\" '$staged' \"\$t/close2/close.json\" \"\$w/builds/close3-calibration\"" ||
        status=$?
    if ! ssh -o BatchMode=yes muk "$remote
        c=\$w/cases/$staged
        test -s \"\$c/metrics.json\" &&
            read -r run <\"\$c/run.path\" &&
            test \"\$(cat \"\$run/capability-commit\")\" = '$commit'
    "; then
        printf 'case %s has no verified run record (exit %s)\n' "$key" "$status" >&2
        exit 1
    fi
done <<<"$cases"
