#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/humble/setup.bash
source /ws/install/setup.bash
source /runtime/install/local_setup.bash
source /runtime/colcon-install/local_setup.bash
export PYTHONPATH=/repo/capabilities/fridge:/repo/shared/door_common:/repo/shared/capability_ui:/repo/capability_engine:/cam:/runtime/python:/runtime/deps/opt/ros/humble/lib/python3.10/site-packages:/runtime/deps/opt/ros/humble/local/lib/python3.10/dist-packages:${PYTHONPATH:-}
export LD_LIBRARY_PATH=/runtime/lib:/runtime/deps/opt/ros/humble/lib:/runtime/deps/usr/lib:/runtime/deps/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
spawn() {
    local name=$1
    shift
    "$@" >"/run-ws13/$name.log" 2>&1 &
}
driver=/runtime/install/kinova_gen3_ros2/lib/kinova_gen3_ros2/kinova_gen3_node
test -x "$driver"
if ldd "$driver" | grep 'not found'; then
    echo "Driver image is missing a MON4 runtime library" >&2
    exit 1
fi
spawn description ros2 launch kinova_gen3_description description.launch.py mount_file:=/config/robot/mount.yaml
arbitration=enforced
peers=()
if [[ $WS13_MODE == cpu-smoke ]]; then
    arbitration=disabled
    peers=(--geometric)
    if [[ -f /run-ws13/recorded-look.npz ]]; then peers+=(--recorded-look /run-ws13/recorded-look.npz); fi
fi
spawn arm "$driver" --sim --rt-priority 0 --cpu "$WS13_RT_CPU" --ros-args \
    --params-file /config/robot/arm_presets.yaml -p "arbitration_mode:=$arbitration"
spawn peers python3 /stack/ros_peers.py /run-ws13 /run-ws13/kitchen.json /config/robot "${peers[@]}"
spawn fridge python3 -m fridge.node --ros-args --params-file /run-ws13/fridge.yaml
if [[ $WS13_MODE != cpu-smoke ]]; then
    python3 /stack/check_ros.py 120 "$WS13_ACTION_ENDPOINT"
    python3 /stack/goal.py /run-ws13/goal.json --endpoint "$WS13_ACTION_ENDPOINT"
else
    python3 /stack/check_ros.py 30
    if [[ -f /run-ws13/goal.json ]]; then
        python3 /stack/goal.py /run-ws13/goal.json --endpoint /fridge/execute_action --timeout 35
    fi
fi
