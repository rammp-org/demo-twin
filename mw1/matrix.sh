#!/usr/bin/env bash
# A fresh planner and plant for every row. Refused goals remain in the results.
set -euo pipefail
[[ $# == 1 || $# == 2 ]] || { echo "usage: $0 GPU_HOST_CONFIG [PARK]" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
while read -r park x y; do
    [[ $# == 1 || $2 == "$park" ]] || continue
    for depth in 0 .008; do
        for height in 0 .035; do
            label="hook-${park}-d${depth//./}-h${height//./}"
            "$here/run_case.sh" "$1" "$label" "$x" "$y" "$depth" "$height" hook 75 46 || true
        done
    done
    "$here/run_case.sh" "$1" "pull-$park" "$x" "$y" 0 0 control-pull 75 46 || true
    "$here/run_case.sh" "$1" "control-$park" "$x" "$y" 0 0 control 75 46 || true
done <<'EOF'
P1 .70 .20
P2 .80 .15
P3 .65 .20
EOF
