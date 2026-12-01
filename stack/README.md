# Run the parked chair stack on the generated kitchen

The muk CPU smoke starts the ROS 2 Humble fridge implementation from `ws11/tue`, the MON4 implementation of the Kinova driver with its cyclic transport directed to MuJoCo, and the chair robot description. It publishes live wrist and scene RGB, registered 16UC1 optical depth in millimetres, camera info and timestamped TF on the chair topic names. The parked base adapter supplies odometry, MIB state and the base control handoff services. Move-base requests are outside this graph. CPU smoke provides the Detect API with simulated handle geometry. SAM3 inference, real cuRobo and orchestrator execution require the native peers below.

## Prepare once

Stage the existing desktop-built amd64 Humble underlays and chair profile on muk. The setup reads the existing builds and capability checkout.

```sh
ws13-sim/stack/stage_runtime.sh
```

Keep the WS13 checkout staged under `$HOME/ws13-sim` on muk with the parent kitchen documentation’s MuJoCo build and Python toolchain. The setup uses muk’s existing `rammp-arm-test:dev` image without changing it and unpacks required packages under the stack stage.

```sh
cd $HOME/ws13-sim
export PATH="$HOME/.local/bin:$PATH"
ws13-sim/stack/stage_muk_deps.sh
```

## CPU smoke

```sh
cd $HOME/ws13-sim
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
stage=${WS13_WORK:-$HOME/ws13-sim-data}/stack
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

## Planner host for `sim up`

The one-command CPU stack lives on muk. A GPU host can provide the v5 cuRobo
core through its Unix socket. The planner ROS action and service adapter
runs inside the muk graph. The adapter sends the world and plan requests
through the socket, so the planner host needs neither remote DDS discovery
nor a shared world directory.

On the GPU host, stage the amd64 cuRobo image, the matching core and
`gpu_planner.py` from the WS11 physics benchmark, and the Gen1.5 robot assets
layout used by `ws11-fridge/monday-next/run_physics_planner.sh`. Set the corresponding
mounts in a GPU-host config, then run `ws13-sim/stack/serve_planner.sh HOST_CONFIG`.
The launcher prints its socket path when ready and tears down its child
container on exit. Keep the socket and scratch on a Linux filesystem.

```sh
# GPU host config
WS13_PLANNER_IMAGE=local-curobo-image:tag
WS13_PLANNER_CORE=/path/to/RAMMP-CuRobo/core
WS13_PLANNER_CONFIG=/path/to/gen_1_5/curobo
WS13_PLANNER_MODEL=/path/to/staged-model
WS13_PLANNER_BENCH=/path/to/benchmark
WS13_PLANNER_WORK=/path/to/scratch
# The flattened robot URDF may refer to meshes under /opt/ros.
WS13_PLANNER_ROS=/path/to/staged/opt/ros
# Optional. Have the launcher establish and clean up the tunnel.
WS13_PLANNER_FORWARD_HOST=muk
WS13_PLANNER_FORWARD_SOCKET=/absolute/muk/home/ws13-sim-data/peer-wsl5090.sock
```

If the optional forward settings are omitted, forward the printed socket
path from the GPU host in a separate terminal. Use a unique muk socket name.

```sh
ssh -NT -o ExitOnForwardFailure=yes -o StreamLocalBindMask=0177 \
  -R /absolute/muk/home/ws13-sim-data/peer-wsl5090.sock:/path/to/printed-planner.sock muk
```

On muk, make the host setting once.

```sh
work=${WS13_WORK:-$HOME/ws13-sim-data}
mkdir -p "$work/hosts"
printf 'WS13_PLANNER_SOCKET=%q\n' "$work/peer-wsl5090.sock" \
  >"$work/hosts/wsl5090.conf"

~/ws13-sim/ws13-sim/bin/sim up --planner wsl5090 --detections recorded
~/ws13-sim/ws13-sim/bin/sim goal open-004
~/ws13-sim/ws13-sim/bin/sim down
```

`sim down` stops the graph and camera/device children it launched. Stop the
separately started SSH tunnel and GPU container on the GPU host. For the
recorded mode, the parked graph accepts the chair goal schema directly at
`/fridge/execute_action`. It runs the production fridge node and Kinova driver
against the plant, with resource arbitration disabled and the base parked.
The archived look mask is accepted only near its capture pose and consumes
live simulated depth. See the native graph above for orchestrator handoff.

### Windows RTX 5090 with WSL2

1. Verify that the WSL distribution is version 2 and that it sees the 5090
   with `nvidia-smi`. Use a Windows host driver that supports WSL CUDA and
   expose the GPU to the container runtime. [NVIDIA CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/)
2. In **each image that uses CUDA**, execute a real device kernel such as
   `python -c 'import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_capability(), torch.cuda.get_arch_list()); print((torch.ones(1, device="cuda")+1).item())'`.
   The 5090 should report capability `(12, 0)`. The CUDA 12.8 PyTorch build
   introduced Blackwell support. Rebuild and exercise cuRobo's compiled
   extensions for `sm_120` too. A working PyTorch kernel alone does not verify
   those extensions. Verify the socket server starts and a pose plan succeeds.
   [PyTorch Blackwell support](https://pytorch.org/blog/pytorch-2-7/)
3. Start the planner and outgoing SSH socket tunnel as above. This route works
   when WSL can reach muk by SSH, independent of whether the WSL IP is reachable
   from muk. A stale socket from a killed tunnel can be removed after the owning
   tunnel is confirmed dead.
4. For `--detections live`, configure `WS13_DDS_BIND_IP` and
   `WS13_GPU_PEER_IP` in `~/ws13-sim-data/hosts/sam3.conf` on muk and run the `sam3` peer only with
   `full_peers.py --remote gpu --only sam3` using the reciprocal Fast DDS profile.
   SAM 3 uses the pinned peer addresses and needs bidirectional UDP reachability,
   including through the WSL firewall or a dedicated VPN, and a matching
   `/perception/sam3/detect` interface. The planner still uses the SSH socket.
5. For RAMMS capture, use the render host's separately installed project and
   editor, with the generated scene bundle from `ws13-sim/ramms/prepare.py`.
   Verify the editor and GPU renderer with the supplied scene cameras before
   running any experiment. See the parent README for the capture command.

## VIZ1 in the SIM2 graph

The muk setup stages the VIZ1 capability at revision `8fb3609` under
`~/ws13-sim-data/viz1/capability`. With that copy available, `sim up` enables
`stage_viz_enabled` and records the node's own stage topics in the action bag
along with ROS logs, joint states and hand wrench. `sim goal` prints the run
folder and exports the bag to the combined Foxglove layout. The layout's
**VIZ1 stage views** tab uses the original viewer panels.

The completed speed-1 open on the isolated muk graph used the chair's
contact `observe` mode, the case's `auto` grasp, and its recorded front-grasp
seed in the fridge node's ordinary grasp history. Every leg still goes
through the normal planning and validation. The simulation action ran
through release and push, with a measured MuJoCo terminal angle of 87.61°.
[Powered result and trace](../REPORT_SIM2.md#powered-open)

## Chair candidate builds

On muk, put the current chair kit's `prepare.py` and companion
`measurements.yaml` in `$WS13_WORK/chair-kit`. The runtime deployment needs
its source `profiles/gen_1_5_full.yaml` beside the staged Monday profile.
Pass a capability checkout or a source archive directory as `--build`.
A Git checkout's commit is captured in the run directory. For an archive,
include a `.ws13-commit` containing the full source revision. Use the same
archive or checkout revision that supplies the chair image.

```sh
work=${WS13_WORK:-$HOME/ws13-sim-data}
ws13-sim/bin/sim goal "$work/sim3/std-dry.json" --build "$work/builds/tue3"
ws13-sim/bin/sim goal "$work/sim3/plan2-std-dry.json" --build "$work/builds/tue3" --plan1 2
```

Both commands expect the desktop socket peer already running. Use
`--planner HOST` to select a different configured peer. The rendered
profile and the applied ROS parameters are in the printed graph run
directory. For two-terminal dry stepping, start the graph with
`sim up --build WORKTREE --planner HOST` and run the patched step client in
the graph container. See the [SIM3 report](../REPORT_SIM3.md).
