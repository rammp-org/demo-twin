#!/usr/bin/env bash
# Isolated ROS 2 on muk; see README.md for the staged runtime.
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
repo=$(cd -- "$here/../.." && pwd)
work=${WS13_WORK:-$HOME/ws13-sim-data}
stage=${WS13_STACK_STAGE:-$work/stack}
model=${WS13_KITCHEN:-$work/build/kitchen.xml}
python=${WS13_PYTHON:-$repo/ws13-sim/env/python.sh}
mode=${1:-cpu-smoke}
goal=${2:-}
detections=${WS13_DETECTIONS:-}
if [[ -z $detections ]]; then
    case $mode in
        cpu-smoke|planner-rpc) detections=recorded ;;
        *) detections=live ;;
    esac
fi
[[ $mode == cpu-smoke || $mode == full || $mode == remote-gpu || $mode == planner-rpc ]] || { echo "usage: $0 [cpu-smoke|full|remote-gpu|planner-rpc] [GOAL_JSON]" >&2; exit 2; }
cpu_set=$(taskset -pc "$$" | awk '{print $NF}')
rt_cpu=${WS13_RT_CPU:-${cpu_set%%[-,]*}}
image=${WS13_ROS_IMAGE:-rammp-arm-test:dev}
docker image inspect "$image" >/dev/null
if [[ $mode != cpu-smoke ]]; then
    [[ ${WS13_PERSIST:-0} == 1 || -f $goal ]] || { echo "Pass the chair ExecuteAction JSON as the second argument" >&2; exit 2; }
    if [[ $mode == full ]]; then
        nvidia-smi --query-gpu=name,memory.free --format=csv ||
            { echo "Full mode needs native cuRobo and SAM3, and no NVIDIA GPU is available" >&2; exit 75; }
    elif [[ $mode == remote-gpu ]]; then
        : "${WS13_DDS_BIND_IP:?set the local sim-network IPv4 address}"
        : "${WS13_GPU_PEER_IP:?set the remote sim-network IPv4 address}"
        [[ -d ${WS13_SHARED_WORLDS:-} ]] || { echo "Set WS13_SHARED_WORLDS to the directory shared with the remote planner" >&2; exit 2; }
    fi
fi
if [[ $mode == planner-rpc ]]; then
    [[ -S ${WS13_PLANNER_SOCKET:-} ]] || { echo "Planner socket unavailable: ${WS13_PLANNER_SOCKET:-unset}" >&2; exit 2; }
fi
[[ -f $model && -f ${model%.xml}.json ]] || { echo "Missing generated kitchen.xml and kitchen.json" >&2; exit 2; }
capability=${WS13_CAPABILITY_REPO:-$stage/repo}
manifest="$stage/deployment/sheppy-manifest.yaml"
profile=${WS13_PROFILE:-$stage/deployment/profiles/gen_1_5_monday_dry.yaml}
for required in "$manifest" "$profile" "$stage/runtime/install/local_setup.bash" "$capability/capabilities/fridge/fridge/node.py" "$stage/bench/gripper.py"; do
    [[ -r $required ]] || { echo "Missing stack dependency $required" >&2; exit 2; }
done
run=$(mktemp -d "${WS13_RUN_ROOT:-$stage}/run.XXXXXXXX")
if [[ -n ${WS13_RUN_POINTER:-} ]]; then printf "%s\n" "$run" >"$WS13_RUN_POINTER"; fi
echo "Logs are in $run"
printf '%s\n' "$model" >"$run/model.path"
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
    pgrep -af "[r]ender_camera.py.*$run|[r]ender_physics.py.*$run|[p]hysics_device.py.*$run|[c]alibrated_device.py.*$run" || true
}
trap cleanup EXIT
trap 'exit 143' TERM INT HUP
kit="$repo/ws11-fridge/monday-next"
cp "$kit/physics_device.py" "$run/physics_device.py"
patch --batch --fuzz=0 -d "$run" -p0 <"$here/mujoco-device.patch"
cp "${model%.xml}.json" "$run/kitchen.json"
if [[ ${WS13_MICROWAVE_CASE:-} ]]; then
    cp "$WS13_MICROWAVE_CASE/observation.json" "$run/microwave-observation.json"
    cp "$WS13_MICROWAVE_CASE/params.yaml" "$run/microwave-params.yaml"
    cp "$WS13_MICROWAVE_CASE/bay.yaml" "$run/cabinet-bay.yaml"
fi
if [[ ${WS13_CABINET_WORLD:-0} == 1 ]]; then
    cp "$(dirname "$model")/cabinet-world.json" "$run/cabinet-world.json"
fi
if [[ -n ${WS13_CABINET_BAY_FILE:-} ]]; then
    cp "$WS13_CABINET_BAY_FILE" "$run/cabinet-bay.yaml"
fi
if [[ ${WS13_RECORDED_OBSERVATION:-0} == 1 ]]; then
    cp "$(dirname "$model")/observation.json" "$run/observation.json"
fi
if [[ -n ${WS13_GRASP_SEED_FILE:-} ]]; then
    cp "$WS13_GRASP_SEED_FILE" "$run/grasp-seed.json"
fi
if [[ -n ${WS13_LIVE_REFERENCE_BIAS_FILE:-} ]]; then
    cp "$WS13_LIVE_REFERENCE_BIAS_FILE" "$run/live-reference-bias.json"
fi
if [[ -n ${WS13_SWING_OFFSET_DEG:-} ]]; then
    printf '%s\n' "$WS13_SWING_OFFSET_DEG" >"$run/swing-offset-deg"
fi
if [[ -f $goal ]]; then cp "$goal" "$run/goal.json"; fi
if [[ -n ${WS13_REPLAY_CASE:-} ]]; then
    cp "$WS13_REPLAY_CASE" "$run/replay-case.json"
    if [[ $detections == recorded ]]; then
        for look in "${WS13_REPLAY_CASE%.json}"/*.npz; do
            [[ ! -f $look ]] || cp "$look" "$run/recorded-look-${look##*/}"
        done
    fi
fi
if [[ -n ${WS13_RECORDED_LOOK:-} ]]; then
    cp "$WS13_RECORDED_LOOK" "$run/recorded-look.npz"
fi
export ROS_DOMAIN_ID="${WS13_ROS_DOMAIN_ID:-46}" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LP_NUM_THREADS=1
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json
export MUJOCO_GL=egl EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 PYTHONDONTWRITEBYTECODE=1
if [[ -n ${WS13_CHAIR_KIT:-} ]]; then
    mkdir -p "$run/chair-profile/profiles"
    cp "$manifest" "$run/chair-profile/sheppy-manifest.yaml"
    cp "$stage/deployment/profiles/gen_1_5_full.yaml" "$run/chair-profile/profiles/"
    flags=(--chair-hook --report-checks --base-motion off --grasp-front --stage-viz --terminal-steps)
    [[ -z ${WS13_PLAN1:-} ]] || flags+=(--plan1 "$WS13_PLAN1")
    "$python" "$WS13_CHAIR_KIT" "$run/chair-profile" \
        --fragment "$capability/capabilities/fridge/rammp-alternative.yaml" "${flags[@]}"
    manifest=$run/chair-profile/sheppy-monday-chair-hook-base-off-dry.yaml
    profile=$run/chair-profile/profiles/gen_1_5_monday_chair_hook_base_off_dry.yaml
    if [[ -f $capability/.git || -d $capability/.git ]]; then
        git -C "$capability" rev-parse HEAD >"$run/capability-commit"
    elif [[ -r $capability/.ws13-commit ]]; then
        cp "$capability/.ws13-commit" "$run/capability-commit"
    fi
fi
"$python" "$here/configure.py" "$manifest" "$profile" "$run" --mode "$mode"
"$python" - "$run/kitchen.json" "$run/episode.json" "$run/fridge.yaml" "${WS13_START_STATE:-}" <<'PY'
import json
import math
from pathlib import Path
import sys
import yaml

profile = json.loads(Path(sys.argv[1]).read_text())
params = yaml.safe_load(Path(sys.argv[3]).read_text())["/fridge"]["ros__parameters"]
state = json.loads(Path(sys.argv[4]).read_text()) if sys.argv[4] else {}
case_file = Path(sys.argv[2]).with_name("replay-case.json")
case = json.loads(case_file.read_text()) if case_file.is_file() else {}
if case and not state:
    state = {"arm_joints_rad": [math.radians(x) for x in case["start_joints_deg"]]}
seed_file = Path(sys.argv[2]).with_name("grasp-seed.json")
ordering_seed = json.loads(seed_file.read_text()) if seed_file.is_file() else case.get("proven_seed")
if ordering_seed:
    # Replan and validate every leg normally with this ordering input.
    seed = Path(sys.argv[2]).parent / "data" / "proven_opens.json"
    records = ordering_seed if isinstance(ordering_seed, list) else [ordering_seed]
    seed.write_text(json.dumps(records) + "\n")
episode = dict(
    station="microwave" if Path(sys.argv[2]).with_name("microwave-observation.json").exists() else "fridge",
    start_state=state or None,
    geometry={"hinge_along_door_m": params["hinge_along_door_m"]},
    sim_rotor_inertia_kg_m2=[.025, .025, .025, .025, .005, .005, .005],
)
dynamics = profile["door_dynamics"].get("driver", {})
for name in ("pad_mu", "seal_n", "closing_spring", "surface_scale"):
    if name in dynamics:
        episode[name] = dynamics[name]
if dynamics.get("speed_cases"):
    by_speed = {float(speed): fields for speed, fields in dynamics["speed_cases"].items()}
    target_speed = float(case.get("speed", dynamics["default_speed"]))
    speed = min(by_speed, key=lambda value: abs(value - target_speed))
    episode.update(replay1_speed=speed, replay1=by_speed[speed])
Path(sys.argv[2]).write_text(json.dumps({"episode": episode}))
PY
transport=(--network none -e ROS_LOCALHOST_ONLY=1)
native_peer_args=()
if [[ $mode == remote-gpu || ( $mode != full && $detections == live ) ]]; then
    "$python" "$here/dds_profile.py" "$WS13_DDS_BIND_IP" "$WS13_GPU_PEER_IP" "$run/fastdds.xml"
    transport=(--network host -e ROS_LOCALHOST_ONLY=0
       -e FASTRTPS_DEFAULT_PROFILES_FILE=/run-ws13/fastdds.xml)
    if [[ $mode == remote-gpu ]]; then
        transport+=(-v "$WS13_SHARED_WORLDS:/run-ws13/worlds")
        native_peer_args=(--remote local --shared-worlds "$WS13_SHARED_WORLDS")
    fi
fi
if [[ $mode == planner-rpc ]]; then
    python3 - "$WS13_PLANNER_SOCKET" <<'PYTHON'
import json
import socket
import sys

with socket.socket(socket.AF_UNIX) as connection:
    connection.settimeout(15)
    connection.connect(sys.argv[1])
    connection.sendall(b'["model", [], []]\n')
    with connection.makefile("rb") as file:
        result = json.loads(file.readline())
    if not result.get("urdf"):
        raise SystemExit(f"Planner socket health check failed: {result.get('error', result)}")
PYTHON
    sed 's|/run-mon3/worlds|/run-ws13/worlds|' "$kit/planner_rpc_ros.py" >"$run/planner_rpc_ros.py"
    transport+=(-e MON3_PLANNER_SOCKET=/run-ws13/planner.sock -v "$WS13_PLANNER_SOCKET:/run-ws13/planner.sock")
else
    if [[ $mode != cpu-smoke ]]; then
        "$python" "$here/full_peers.py" "$name" "$run" "$stage" "${native_peer_args[@]}" --check
    fi
fi
export PYTHONPATH="$run:$stage/bench:$here:$repo/ws13-sim/env:${PYTHONPATH:-}"
setsid nice -n 10 "$python" "$here/calibrated_device.py" \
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
    -e "ROS_DOMAIN_ID=$ROS_DOMAIN_ID" -e RMW_IMPLEMENTATION=rmw_fastrtps_cpp \
    -e HOME=/run-ws13 -e ROS_LOG_DIR=/run-ws13/ros -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=1 \
    -e KINOVA_SIM_PHYSICS_SOCKET=/run-ws13/device.sock -e PYTHONDONTWRITEBYTECODE=1 \
    -e "WS13_CONTACT_DETECTION=${WS13_CONTACT_DETECTION:-observe}" -e "WS13_STAGE_VIZ=${WS13_STAGE_VIZ:-0}" -e "WS13_PERSIST=${WS13_PERSIST:-0}" -e "WS13_DETECTIONS=$detections" -e "WS13_MODE=$mode" -e "WS13_RT_CPU=$rt_cpu" -e "WS13_ACTION_ENDPOINT=${WS13_ACTION_ENDPOINT:-/rammp_orchestrator/execute_action}" \
    -v "$run:/run-ws13" -v "$stage/runtime:/runtime:ro" -v "$capability:/repo:ro" \
    -v "$stage/deployment/config/robots/gen_1_5:/config/robot:ro" \
    -e "WS13_MICROWAVE_CONTROL=${WS13_MICROWAVE_CONTROL:-0}" \
    -v "$repo/ws13-sim/mw1:/mw1:ro" -v "$here:/stack:ro" -v "$repo/ws11-fridge/cam:/cam:ro" \
    --entrypoint /bin/bash "$image" /stack/container.sh >"$run/action.log" 2>&1 &
graph=$!
if [[ $mode == full || $mode == remote-gpu ]]; then
    setsid nice -n 10 "$python" "$here/full_peers.py" "$name" "$run" "$stage" "${native_peer_args[@]}" >"$run/full-peers.log" 2>&1 &
    pids+=("$!")
fi
status=0
wait "$graph" || status=$?
cat "$run/action.log"
exit "$status"
