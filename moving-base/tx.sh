#!/usr/bin/env bash
# muk: run a script inside the active STUNE1 twin's stack container. usage: tx.sh SCRIPT [ARGS...]
set -euo pipefail
W=$HOME/ws13-sim-data-stune1; read -r run <"$W/active/run"
mkdir -p "$run/stune1"; cp "$HOME/ws13-sim-stune1/scripts/"*.py "$run/stune1/"
s=$1; shift
exec docker exec -e VB_RUN="${VB_RUN:-0.03}" "stune1-stack-${run##*.}" bash -c 'source /opt/ros/humble/setup.bash; source /ws/install/setup.bash; source /runtime/install/local_setup.bash; source /runtime/colcon-install/local_setup.bash
export PYTHONPATH=/repo/capabilities/fridge:/repo/shared/door_common:/repo/shared/capability_ui:/repo/capability_engine:/runtime/python:/runtime/deps/opt/ros/humble/lib/python3.10/site-packages:/runtime/deps/opt/ros/humble/local/lib/python3.10/dist-packages:${PYTHONPATH:-}
export LD_LIBRARY_PATH=/runtime/lib:/runtime/deps/opt/ros/humble/lib:/runtime/deps/usr/lib:/runtime/deps/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
cd /run-ws13/stune1 && sed -i "s|/tmp/stune1_|/run-ws13/stune1/|g" *.py && python3 "$@"' _ "$s" "$@"
