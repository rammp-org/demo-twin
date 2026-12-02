#!/usr/bin/env bash
# Full production dry preflight at each of MW1's 36 registered parks.
set -euo pipefail
config=$(realpath "${1:?GPU host configuration required}")
here=$(cd "$(dirname "$0")" && pwd)
unset SSH_AUTH_SOCK
for target in 60 75; do
    for x in 60 65 70 75 80 85; do
        for y in 10 15 20 25 30 35; do
            case_id="mw2-dry-grid-${target}-${x}-${y}"
            if ssh -nT muk "test -s ~/ws13-sim-data-mw/cases/$case_id/result.json"; then
                continue
            fi
            for attempt in 1 2 3; do
                "$here/../mw1/run_case.sh" "$config" "$case_id" ".$x" ".$y" 0 .035 hook-dry "$target" 12 today || true
                # A completed action refusal is still an observed outcome.
                if ssh -nT muk "test -s ~/ws13-sim-data-mw/cases/$case_id/result.json"; then
                    break
                fi
                if (( attempt == 3 )); then
                    echo "No action result for $case_id after $attempt attempts" >&2
                    exit 1
                fi
                sleep 30
            done
        done
    done
done
