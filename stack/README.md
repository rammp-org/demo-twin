# Run the parked chair stack on the generated kitchen

The muk CPU smoke starts the ROS 2 Humble fridge implementation from `ws11/tue`, the MON4 implementation of the Kinova driver with its cyclic transport directed to MuJoCo, and the chair robot description. It publishes live wrist and scene RGB, registered 16UC1 optical depth in millimetres, camera info and timestamped TF on the chair topic names. The parked base adapter supplies odometry, MIB state and the base control handoff services. Move-base requests are outside this graph. CPU smoke provides the Detect API with simulated handle geometry. SAM3 inference, real cuRobo and orchestrator execution require the native peers below.

## Prepare once

Stage the existing desktop-built amd64 Humble underlays and chair profile on muk. The setup reads the existing builds and capability checkout.

```sh
ws13-sim/stack/stage_runtime.sh
```

Keep the WS13 checkout staged under `/tmp/ws13-sim1/src` on muk with the parent kitchen documentation’s MuJoCo build and Python toolchain. The setup uses muk’s existing `rammp-arm-test:dev` image without changing it and unpacks required packages under the stack stage.

```sh
cd /tmp/ws13-sim1/src
export PATH="$HOME/.local/bin:$PATH"
ws13-sim/stack/stage_muk_deps.sh
```

## CPU smoke

```sh
cd /tmp/ws13-sim1/src
nice taskset -c 8-15 ws13-sim/stack/run.sh cpu-smoke
```

This checks both camera topic triplets, TF at their capture times, the Kinova joint state, fridge action and Detect service. Pass the included dry goal or a parked chair's original `run.json` to exercise the capability’s live handle fit. This mode always sets the fridge's `allow_execute` to false, including for a chair request with `execute: true`. The request stops at the absent planner. Read the action result, device trace and ROS bag in the printed run directory.

```sh
nice taskset -c 8-15 ws13-sim/stack/run.sh cpu-smoke ws13-sim/stack/dry-open.json
```

Set `WS13_START_STATE` to an environment state file created by `ws13-sim/env/state.py` and set `WS13_KITCHEN` to a generated `kitchen.xml` when using a different model. The default start is the model’s `look` keyframe. For an opt-in recorded wrist label, set `WS13_RECORDED_LOOK` to a saved detection NPZ with `handle_mask`, `base_T_cam` and `K`. It is admitted for the wrist only at matching intrinsics and within 10 mm / 1.5° of the saved optical pose. The fit still consumes live simulated depth. This intentionally regularized service replacement does not test SAM3 or generalize a mask along the approach.

On muk the smoke verified both 640 × 400 camera topics with stamped TF and the production driver's eight published arm/finger joints. A dry Standard request using geometric masks accepted two identical looks at `[0.6848, 0.0372, 0.3224]` m in `arm_mount` (+0.3° yaw, 2.4 mm fit RMS). The original speed-1 `20261201_013230_open/run.json`, with the recorded wrist label and live simulated depth, accepted two identical looks at `[0.6825, 0.0377, 0.3179]` m (+0.3° yaw, 2.9 mm RMS, 94% inliers). Both reached `/rammp_curobo/set_world` and stopped there with zero plans. The arm held its start joints and the door stayed at 0°. Production SAM3 inference still needs a GPU run.

## Native peers on a GPU host

On a compatible GPU host with the staged runtime and local compatible images, pass a chair action JSON or a capability `run.json` from a parked run.

```sh
ws13-sim/stack/run.sh full /path/to/run.json
```

The composition uses the chair profile's selected containers for planner, SAM3 and orchestrator, with image/argv overrides for native builds. They share the isolated sim DDS namespace. The production Jetson arm/fridge containers are ARM64. For amd64 use the staged MON4 driver and platform-specific builds of the GPU and orchestrator peers. Each peer image and command can be overridden with `WS13_{PLANNER,SAM3,ORCHESTRATOR}_IMAGE` and a JSON argv array in `WS13_{PLANNER,SAM3,ORCHESTRATOR}_COMMAND`. The launcher checks readiness before goal submission through `/rammp_orchestrator/execute_action`. It keeps the arm token handoff enabled in full mode and uses the base lock services and parked goals with `drive_base: false` and `base_moves: false`.

The stack leaves the planner's generated obstacle layers and live appliance world construction on the chair profile. Only the MuJoCo plant has the generated room and both stations today. The GUI streaming token is disabled for this headless graph. The rendered kitchen has been exercised through the cyclic port; end-to-end contact, the planner’s world, native SAM3, orchestrator registration and resource handoff still need a full run.

For the remote 5090 split, mount one shared planner-world directory on both hosts. Use a dedicated simulation network or VPN subnet, with the two addresses able to exchange ROS domain 46 UDP. Use time synchronization so camera capture stamps and TF remain comparable. Set up native planner and SAM3 on the GPU host, pointed at the simulation interfaces and the shared world path.

```sh
# On the 5090 host, use its staged deployment and a new writable peer run directory.
stage=/tmp/ws13-sim1/stack
peer_run=$stage/remote-peer-run
mkdir -p "$peer_run/ros"
python3 ws13-sim/stack/configure.py "$stage/deployment/sheppy-manifest.yaml" \
  "$stage/deployment/profiles/gen_1_5_monday_dry.yaml" "$peer_run" --mode remote-gpu
python3 ws13-sim/stack/dds_profile.py "$GPU_SIM_IP" "$MUK_SIM_IP" "$peer_run/fastdds.xml"
python3 ws13-sim/stack/full_peers.py ws13-gpu "$peer_run" "$stage" \
  --remote gpu --shared-worlds "$GPU_SHARED_WORLDS"
```

Start the muk side with the orchestrator image present locally. The binding addresses are reversed between the two machines.

```sh
WS13_DDS_BIND_IP="$MUK_SIM_IP" WS13_GPU_PEER_IP="$GPU_SIM_IP" \
  WS13_SHARED_WORLDS="$MUK_SHARED_WORLDS" \
  nice taskset -c 8-15 ws13-sim/stack/run.sh remote-gpu /path/to/run.json
```

The UDP-only profile passed a loopback ROS publisher/subscriber test on muk. The split host path still needs a two-host GPU test. Stop the remote peer command after the run. This night's desktop limit rules out running native planner and SAM3 concurrently there. No NVIDIA PCI function was enumerated on muk, so a same-host full run is also unavailable there.
