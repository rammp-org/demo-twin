#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/humble/setup.bash
source /ws/install/setup.bash
source /runtime/install/local_setup.bash
source /runtime/colcon-install/local_setup.bash
export PYTHONPATH=/repo/capabilities/fridge:/repo/shared/door_common:/repo/shared/capability_ui:/repo/capability_engine:/cam:/runtime/python:/runtime/deps/opt/ros/humble/lib/python3.10/site-packages:/runtime/deps/opt/ros/humble/local/lib/python3.10/dist-packages:${PYTHONPATH:-}
export LD_LIBRARY_PATH=/runtime/lib:/runtime/deps/opt/ros/humble/lib:/runtime/deps/usr/lib:/runtime/deps/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}
if [[ ${1:-} == goal ]]; then
    exec python3 /stack/goal.py /run-ws13/goal.json --endpoint "$WS13_ACTION_ENDPOINT" --timeout 480
fi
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
if [[ $WS13_MODE == cpu-smoke || $WS13_MODE == planner-rpc ]]; then arbitration=disabled; fi
if [[ $WS13_DETECTIONS == recorded ]]; then
    peers=(--geometric)
    for look in /run-ws13/recorded-look*.npz; do
        [[ ! -f $look ]] || peers+=(--recorded-look "$look")
    done
fi
spawn arm "$driver" --sim --rt-priority 0 --cpu "$WS13_RT_CPU" --ros-args \
    --params-file /config/robot/arm_presets.yaml -p "arbitration_mode:=$arbitration" \
    -p "contact_detection:=$WS13_CONTACT_DETECTION"
spawn peers python3 /stack/ros_peers.py /run-ws13 /run-ws13/kitchen.json /config/robot "${peers[@]}"
if [[ $WS13_MODE == planner-rpc ]]; then
    spawn planner python3 /run-ws13/planner_rpc_ros.py
fi
if [[ -f /run-ws13/microwave-observation.json ]]; then
    export PYTHONPATH="/repo/capabilities/microwave:$PYTHONPATH"
    capability=fridge
    if [[ $WS13_MICROWAVE_CONTROL == 1 ]]; then capability=microwave; fi
    spawn "$capability" python3 /mw1/observed_node.py --ros-args --params-file "/run-ws13/$capability.yaml"
elif [[ $WS13_STAGE_VIZ == 1 ]]; then
    spawn fridge python3 /stack/viz_node.py --ros-args --params-file /run-ws13/fridge.yaml
else
    spawn fridge python3 -m fridge.node --ros-args --params-file /run-ws13/fridge.yaml
fi
if [[ $WS13_PERSIST == 1 ]]; then
    if [[ $WS13_MODE != cpu-smoke ]]; then
        python3 /stack/check_ros.py 120 "$WS13_ACTION_ENDPOINT"
    else
        python3 /stack/check_ros.py 30
    fi
    touch /run-ws13/ready
    wait -n
elif [[ $WS13_MODE != cpu-smoke ]]; then
    python3 /stack/check_ros.py 120 "$WS13_ACTION_ENDPOINT"
    python3 /stack/goal.py /run-ws13/goal.json --endpoint "$WS13_ACTION_ENDPOINT"
else
    python3 /stack/check_ros.py 30
    if [[ -f /run-ws13/goal.json ]]; then
        python3 /stack/goal.py /run-ws13/goal.json --endpoint /fridge/execute_action --timeout 35
    fi
fi
