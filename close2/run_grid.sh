#!/usr/bin/env bash
# One independently reset plant and one bounded desktop planner per case.
set -euo pipefail
[[ $# == 2 ]] || { echo "Usage: $0 CLOSE2_PEER_WRAPPER HOST_CONFIG" >&2; exit 2; }
peer=$1 config=$2
: "${WS13_CLOSE2_SCRATCH:?Set the per-run scratch directory}"
pending=$(ssh -o BatchMode=yes muk 'w=$HOME/ws13-sim-data-close/cases; while IFS= read -r key; do
    target=$w/close2-grid-$key
    mkdir -p "$target"
    for name in kitchen.xml kitchen.json start.json door.json look.json; do
        ln -sfn "$w/$key/$name" "$target/$name"
    done
    if [[ ! -s $target/metrics.json ]]; then echo "$key"; fi
done <"$w/matrix.txt"')
[[ -n $pending ]] || exit 0
readarray -t cases <<<"$pending"
for key in "${cases[@]}"; do
    while [[ -f $WS13_CLOSE2_SCRATCH/pause-grid ]]; do sleep 5; done
    [[ $key =~ ^d[0-9]{2}-x[-+][0-9]+-y[-+][0-9]+-yaw[-+][0-9]+-a[0-9]{2,3}$ ]] || exit 2
    printf '%s %s\n' "$(date -Iseconds)" "$key"
    status=0
    remote='w=$HOME/ws13-sim-data-close; t=$HOME/ws13-sim-close/ws13-sim;'
    "$peer" "$config" "$remote bash \"\$t/close1/run-case.sh\" 'close2-grid-$key' \"\$t/close2/close.json\" \"\$w/builds/close2\"" || status=$?
    if ! ssh -o BatchMode=yes muk "test -s \$HOME/ws13-sim-data-close/cases/close2-grid-$key/metrics.json"; then
        printf 'Case %s failed to produce plant metrics (exit %s)\n' "$key" "$status" >&2
        exit 1
    fi
done
