#!/usr/bin/env bash
# Isolated ROS 2 on muk; see README.md for the staged runtime.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd -- "$here/../.." && pwd)
stage=${WS13_STACK_STAGE:-/tmp/ws13-sim1/stack}
model=${WS13_KITCHEN:-/tmp/ws13-sim1/build/kitchen.xml}
python=${WS13_PYTHON:-$repo/ws13-sim/env/python.sh}
mode=${1:-cpu-smoke}
goal=${2:-}
[[ $mode == cpu-smoke || $mode == full || $mode == remote-gpu ]] || { echo "usage: $0 [cpu-smoke|full|remote-gpu] [GOAL_JSON]" >&2; exit 2; }
cpu_set=$(taskset -pc "$$" | awk '{print $NF}')
rt_cpu=${WS13_RT_CPU:-${cpu_set%%[-,]*}}
image=${WS13_ROS_IMAGE:-rammp-arm-test:dev}
docker image inspect "$image" >/dev/null
if [[ $mode != cpu-smoke ]]; then
    [[ -f $goal ]] || { echo "Pass the chair ExecuteAction JSON as the second argument" >&2; exit 2; }
    if [[ $mode == full ]]; then
        nvidia-smi --query-gpu=name,memory.free --format=csv ||
            { echo "Full mode needs native cuRobo and SAM3, and no NVIDIA GPU is available" >&2; exit 75; }
    else
        : "${WS13_DDS_BIND_IP:?set the local sim-network IPv4 address}"
        : "${WS13_GPU_PEER_IP:?set the remote sim-network IPv4 address}"
        [[ -d ${WS13_SHARED_WORLDS:-} ]] || { echo "Set WS13_SHARED_WORLDS to the directory shared with the remote planner" >&2; exit 2; }
    fi
fi
[[ -f $model && -f ${model%.xml}.json ]] || { echo "Missing generated kitchen.xml and kitchen.json" >&2; exit 2; }
manifest="$stage/deployment/sheppy-manifest.yaml"
profile=${WS13_PROFILE:-$stage/deployment/profiles/gen_1_5_monday_dry.yaml}
for required in "$manifest" "$profile" "$stage/runtime/install/local_setup.bash" "$stage/repo/capabilities/fridge/fridge/node.py" "$stage/bench/gripper.py"; do
    [[ -r $required ]] || { echo "Missing stack dependency $required" >&2; exit 2; }
done
run=$(mktemp -d "$stage/run.XXXXXXXX")
echo "Logs are in $run"
mkdir -p "$run"/{data,worlds,ros}
name="ws13-stack-${run##*.}"
pids=()
cleanup() {
    if [[ $mode != cpu-smoke ]]; then
        for peer in planner sam3 orchestrator; do docker stop -t 2 "$name-$peer" >/dev/null 2>&1 || true; done
    fi
    docker stop -t 2 "$name" >/dev/null 2>&1 || true
    for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
    for pid in "${pids[@]}"; do wait "$pid" 2>/dev/null || true; done
    if [[ -n ${graph:-} ]]; then wait "$graph" 2>/dev/null || true; fi
    docker ps --filter "name=$name" --format '{{.Names}}'
    pgrep -af "[r]ender_camera.py.*$run|[r]ender_physics.py.*$run|[p]hysics_device.py.*$run|[U]nrealEditor" || true
}
trap cleanup EXIT
trap 'exit 143' TERM INT HUP
kit="$repo/ws11-fridge/monday-next"
cp "$kit/physics_device.py" "$run/physics_device.py"
patch --batch --fuzz=0 -d "$run" -p0 <"$here/mujoco-device.patch"
cp "${model%.xml}.json" "$run/kitchen.json"
if [[ -f $goal ]]; then cp "$goal" "$run/goal.json"; fi
if [[ -n ${WS13_RECORDED_LOOK:-} ]]; then
    [[ $mode == cpu-smoke ]] || { echo "A recorded look requires cpu-smoke mode" >&2; exit 2; }
    cp "$WS13_RECORDED_LOOK" "$run/recorded-look.npz"
fi
export ROS_DOMAIN_ID=46 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json
export MUJOCO_GL=egl EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 PYTHONDONTWRITEBYTECODE=1
"$python" "$here/configure.py" "$manifest" "$profile" "$run" --mode "$mode"
"$python" - "$run/kitchen.json" "$run/episode.json" "$run/fridge.yaml" "${WS13_START_STATE:-}" <<'PY'
import json
from pathlib import Path
import sys
import yaml

profile = json.loads(Path(sys.argv[1]).read_text())
params = yaml.safe_load(Path(sys.argv[3]).read_text())["/fridge"]["ros__parameters"]
state = json.loads(Path(sys.argv[4]).read_text()) if sys.argv[4] else {}
episode = dict(
    start_state=state or None,
    geometry={"hinge_along_door_m": params["hinge_along_door_m"]},
    sim_rotor_inertia_kg_m2=[.025, .025, .025, .025, .005, .005, .005],
)
dynamics = profile["door_dynamics"].get("driver", {})
for name in ("pad_mu", "seal_n", "closing_spring", "surface_scale"):
    if name in dynamics:
        episode[name] = dynamics[name]
Path(sys.argv[2]).write_text(json.dumps({"episode": episode}))
PY
transport=(--network none -e ROS_LOCALHOST_ONLY=1)
native_peer_args=()
if [[ $mode == remote-gpu ]]; then
    "$python" "$here/dds_profile.py" "$WS13_DDS_BIND_IP" "$WS13_GPU_PEER_IP" "$run/fastdds.xml"
    transport=(--network host -e ROS_LOCALHOST_ONLY=0
       -e FASTRTPS_DEFAULT_PROFILES_FILE=/run-ws13/fastdds.xml
       -v "$WS13_SHARED_WORLDS:/run-ws13/worlds")
    native_peer_args=(--remote local --shared-worlds "$WS13_SHARED_WORLDS")
fi
if [[ $mode != cpu-smoke ]]; then
    "$python" "$here/full_peers.py" "$name" "$run" "$stage" "${native_peer_args[@]}" --check
fi
export PYTHONPATH="$run:$stage/bench:$here:$repo/ws13-sim/env:${PYTHONPATH:-}"
setsid nice -n 10 "$python" "$run/physics_device.py" \
    --arm "$model" --episode "$run/episode.json" --socket "$run/device.sock" --render >"$run/device.log" 2>&1 &
pids+=("$!")
for view in wrist scene; do
    setsid nice -n 10 "$python" "$here/render_camera.py" "$model" "$run" "$view" >"$run/$view.log" 2>&1 &
    pids+=("$!")
done
for ((i=0; i<150; i++)); do
    [[ -S $run/device.sock ]] && break
    for pid in "${pids[@]}"; do kill -0 "$pid" || { cat "$run/device.log"; exit 1; }; done
    sleep .1
done
[[ -S $run/device.sock ]] || { cat "$run/device.log"; exit 1; }
nice -n 10 docker run --rm --name "$name" "${transport[@]}" --ipc shareable --pull never --cpuset-cpus "$cpu_set" --cpus 3 --memory 12g \
    --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
    -e ROS_DOMAIN_ID=46 -e RMW_IMPLEMENTATION=rmw_fastrtps_cpp \
    -e HOME=/run-ws13 -e ROS_LOG_DIR=/run-ws13/ros -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 \
    -e KINOVA_SIM_PHYSICS_SOCKET=/run-ws13/device.sock -e PYTHONDONTWRITEBYTECODE=1 \
    -e "WS13_MODE=$mode" -e "WS13_RT_CPU=$rt_cpu" -e "WS13_ACTION_ENDPOINT=${WS13_ACTION_ENDPOINT:-/rammp_orchestrator/execute_action}" \
    -v "$run:/run-ws13" -v "$stage/runtime:/runtime:ro" -v "$stage/repo:/repo:ro" \
    -v "$stage/deployment/config/robots/gen_1_5:/config/robot:ro" \
    -v "$here:/stack:ro" -v "$repo/ws11-fridge/cam:/cam:ro" \
    --entrypoint /bin/bash "$image" /stack/container.sh >"$run/action.log" 2>&1 &
graph=$!
if [[ $mode != cpu-smoke ]]; then
    setsid nice -n 10 "$python" "$here/full_peers.py" "$name" "$run" "$stage" "${native_peer_args[@]}" >"$run/full-peers.log" 2>&1 &
    pids+=("$!")
fi
status=0
wait "$graph" || status=$?
cat "$run/action.log"
exit "$status"
