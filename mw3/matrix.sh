#!/usr/bin/env bash
# Run MW3's registered grid, fine grid and matched powered/contact cases.
set -euo pipefail
config=$(realpath "${1:?GPU desktop config required}")
here=$(cd "$(dirname "$0")" && pwd)
source "$config"
complete() {
    [[ ! -e $WS13_PLANNER_WORK/$1.preempted ]] || return 1
    ssh -nT "$WS13_PLANNER_FORWARD_HOST" "test -s '$MW3_REMOTE_WORK/cases/$1/result.json' && grep -q ros_status '$MW3_REMOTE_WORK/cases/$1/result.json'"
}
case_run() {
    local failures=0 code
    until complete "$1"; do
        code=0
        "$here/run_case.sh" "$config" "$@" || code=$?
        if (( code != 75 )) && ! complete "$1"; then
            (( ++failures < 3 )) || { echo "No action result for $1 after $failures attempts"; return 1; }
        fi
        if ! complete "$1"; then
            if [[ -e $WS13_PLANNER_WORK/$1.preempted ]]; then sleep 15; else sleep 5; fi
        fi
    done
}
depth=-.005
for profile in stock trial; do
    for height in today nominal; do
        for y in 15 20; do
            case_run "mw3-power-$profile-$height-$y" .85 ".$y" "$depth" 60 powered "$height" "$profile"
        done
    done
done
registered_grid() {
    local target=$1
    for x in 60 65 70 75 80 85; do
        for y in 10 15 20 25 30 35; do
            case_run "mw3-grid-$target-$x-$y" ".$x" ".$y" "$depth" "$target" dry today stock
        done
    done
}
registered_grid 60
for x in 84 85 86; do
    for y in 14 15 16; do
        case_run "mw3-local-$x-$y" ".$x" ".$y" "$depth" 60 dry today stock
    done
done
registered_grid 75
