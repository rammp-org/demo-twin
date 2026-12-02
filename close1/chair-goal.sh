#!/usr/bin/env bash
# Run on the chair commissioning host after the CLOSE1 build is loaded.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
case ${1:-dry} in
    dry) goal=close-dry.json ;;
    powered) goal=close.json ;;
    release) goal=release.json ;;
    *) echo "Usage: $0 {dry|powered|release}" >&2; exit 2 ;;
esac
payload=$(python3 - "$here/$goal" <<'PY'
import json
import sys
with open(sys.argv[1]) as stream:
    goal = json.load(stream)
goal["params_json"] = json.dumps(goal["params_json"])
print(json.dumps(goal))
PY
)
docker exec sheppy-fridge bash -lc '
    source /opt/ros/humble/setup.bash
    for setup in /ros2_ws/install/setup.bash /module_ws/install/setup.bash /ws/install/setup.bash; do
        if [[ -f $setup ]]; then source "$setup"; fi
    done
    exec ros2 action send_goal --feedback /fridge/execute_action \
        rammp_orchestrator_interfaces/action/ExecuteAction "$1"
' _ "$payload"
