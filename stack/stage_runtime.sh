#!/usr/bin/env bash
# Run in the desktop checkout to stage the existing x86 MON4 build on muk.
set -euo pipefail
src=${WS13_MON_ROOT:-/mnt/data/ws11-fridge-monday}
cap=${WS13_CAPABILITY:-/mnt/data/atdev-muk/rkce-ws11-tue}
bench=${WS13_GRIPPER_BENCH:-/mnt/data/ws11-fridge-dr6/bench/v5}
unset SSH_AUTH_SOCK
stage=$(ssh -o BatchMode=yes muk 'printf "%s/stack" "${WS13_WORK:-$HOME/ws13-sim-data}"')
ssh muk "mkdir -p $stage/runtime $stage/repo $stage/deployment $stage/bench"
tar -C "$src/mon3/build-1" -cf - install | ssh muk "tar -C $stage/runtime -xf -"
tar -C "$src/mon2/pip/cmeel.prefix" -cf - lib | ssh muk "tar -C $stage/runtime -xf -"
tar -C "$src/dev-32e18ee/december_2026" -cf - sheppy-manifest.yaml profiles/{gen_1_5_full,gen_1_5_monday_dry}.yaml \
    config/robots/{gen_1_5,flatbot} | ssh muk "tar -C $stage/deployment -xf -"
git -C "$cap" archive HEAD | ssh muk "tar -C $stage/repo -xf -"
tar -C "$bench" -cf - gripper.py | ssh muk "tar -C $stage/bench -xf -"
tar -C "$src" -cf - colcon-install | ssh muk "tar -C $stage/runtime -xf -"
git -C "$cap" rev-parse HEAD | ssh muk "cat >$stage/capability-commit"
