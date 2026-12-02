#!/usr/bin/env bash
# Execute the prepared case list with a fresh desktop planner and muk graph for every case.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
unset SSH_AUTH_SOCK
config=$1
pending=$(ssh muk 'cd ~/ws13-sim-data-close/cases && while IFS= read -r key; do
    if ! test -s "$key/metrics.json"; then printf "%s\n" "$key"; fi
done <matrix.txt')
[[ -n $pending ]] || exit 0
readarray -t cases <<<"$pending"
for key in "${cases[@]}"; do
    [[ $key =~ ^d[0-9]{2}-x[-+][0-9]+-y[-+][0-9]+-yaw[-+][0-9]+-a[0-9]{2,3}$ ]] || exit 2
    echo "$(date -Iseconds) $key"
    command='w=$HOME/ws13-sim-data-close; t=$HOME/ws13-sim-close/ws13-sim/close1;'
    if "$here/run-peer.sh" "$config" "$command \"\$t/run-case.sh\" '$key' \"\$t/close.json\" \"\$w/builds/close1-final\""; then
        echo "$key action succeeded"
    else
        status=$?
        echo "$key launch or action exited $status"
    fi
done
