# demo-twin: MuJoCo twin of the RAMMP fridge/microwave kitchen

A MuJoCo model of the Gen1.5 power wheelchair with its Kinova Gen3 arm and Robotiq 2F-85 gripper, parked in front of
a mini-fridge in a cabinet bay and a microwave on the counter. Dimensions come from tape measurements and CAD of the
real station. The fridge and microwave doors have hinges. The chair carries the calibrated scene and wrist cameras.

## Quickstart (standalone MuJoCo twin)

Needs `git` and [uv](https://docs.astral.sh/uv/). No GPU, ROS or Docker is needed. Tested on Ubuntu x86_64 (CI runs
these steps); macOS is untested.

```sh
git clone https://github.com/rammp-org/demo-twin && cd demo-twin
./env/fetch_arm.sh                               # Kinova Gen3 + Robotiq 2F-85 from MuJoCo Menagerie -> third_party/
uv run python env/generate.py --out build        # writes build/kitchen.xml (+ kitchen.json, meshes, textures)
uv run pytest -q                                 # headless smoke test: load, hold the arm, open the fridge door
```

Optional:

```sh
uv run python env/view.py build/kitchen.xml                            # interactive viewer (needs a display; mjpython on macOS)
MUJOCO_GL=egl uv run python env/snapshot.py --build build --out stills # headless camera RGB-D + overview stills
uv run python env/verify.py --build build                              # camera projection and door clearance checks
```

`snapshot.py` renders offscreen with EGL. Without a GPU, install Mesa's EGL (Ubuntu: `sudo apt-get install libegl1
libgl1-mesa-dri`). It then falls back to software rendering.

The model has a `look` keyframe (arm at the recorded fridge look pose), torque `motor` actuators `joint_1`..`joint_7`
(Nm, no built-in gravity compensation), the gripper's `2f85_fingers_actuator`, hinge joints `fridge_hinge` and
`microwave_hinge`, and cameras `scene_camera`, `wrist_camera` and `whole`. `tests/test_smoke.py` shows how to hold the
arm with `qfrc_bias` and push the door. The world origin is on the floor under the fridge hinge pin. +X points out of
the closed door, +Y from the hinge to the handle, and +Z up.

### Food container

`uv run python env/generate.py --out build --food-container counter` adds the free jar beside the microwave.
Use `microwave` for the centre of the turntable on the cavity floor or `fridge` for the lower interior shelf.
For a persistent setting, set `food_container.placement` in `env/kitchen.yaml`. Set `food_container.lid` to
`false` for an open jar. The default build leaves the container out and keeps the original qpos layout.

The brim's 84.3 mm outer radius and 55 mm height above the support are measured. The remaining geometry, 0.30 kg
mass, and contact friction are estimates. [Asset notes](env/assets/food_container/README.md)

[Counter still](media/food-container-counter.jpg) · [Microwave still](media/food-container-microwave.jpg)

### Where things come from

| Input | Source |
| --- | --- |
| Kinova Gen3, Robotiq 2F-85 | [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie), pinned commit in `env/fetch_arm.sh`. `kinova_gen3` is BSD-3-Clause (Kinova inc.) and `robotiq_2f85` is BSD-2-Clause (ROS-Industrial). They are fetched, not stored in this repo. `env/compose_gen3_2f85.py` (from [rammp-org/ramms-sim](https://github.com/rammp-org/ramms-sim)) attaches the gripper to the arm, the same way as the RAMMS asset tree. |
| Fridge, cabinet, microwave, room | `ws11-fridge/scene/` (`stationlib.py`, `build.py`, station YAMLs), vendored from the internal WS11 workspace. Textures are procedural. |
| Chair collision layers, camera mounts | `ws11-fridge/h-gen15/`, `ws11-fridge/monday-next/chair-state-20261130/cameras.yaml` (vendored). |
| Chair visual scan, printed handle CAD and contact hulls | `env/assets/` |
| Geometry, frames, chair pose, cameras | `env/kitchen.yaml`, `env/cad/bay.yaml` |

### Folders

| Folder | What |
| --- | --- |
| `env/` | Model generator, viewer, snapshot, verification, start-state tools. **Tier (a), works standalone.** |
| `ws11-fridge/` | Vendored station builders and chair/camera inputs used by `env/generate.py`. |
| `tests/` | Headless smoke test (also run by GitHub Actions). |
| `stack/`, `bin/` | ROS 2 stack launcher and helpers. Tier (b), see below. |
| `ramms/` | RAMMS (Unreal) render job preparation. Tier (c), see below. |
| `playback/`, `accuracy/`, `grip1/`, `close1..3/`, `moving-base/` | Experiment scripts for recorded chair runs. Most need chair recordings or the stack, which are not in this repo. |
| `REPORT_*.md`, `HANDOFF.md`, `media/` | Reports and evidence from the internal sprint. |

### What does not work from a fresh clone

- **(b) Full ROS 2 stack** (`stack/`, `bin/sim`, `close*/`, `grip1/`, `moving-base/`). This runs the production Kinova
  driver through its sim transport, the fridge capability node and the cuRobo planner against this model. The
  sources are on GitHub under rammp-org ([kinova-gen3-driver](https://github.com/rammp-org/kinova-gen3-driver),
  [rammp-kitchen-capability-engines](https://github.com/rammp-org/rammp-kitchen-capability-engines),
  [RAMMP-CuRobo](https://github.com/rammp-org/RAMMP-CuRobo), [rammp-deployments](https://github.com/rammp-org/rammp-deployments)).
  The scripts, however, expect prebuilt ROS 2 Humble images (`rammp-arm-test:dev`), staged underlays and a chair
  profile from the team's machines (`stack/stage_runtime.sh`), a CUDA GPU for cuRobo and SAM3, and recorded chair data
  (`~/ws13-sim-data`). None of these are published. Treat the commands below as internal documentation. Ask the
  rammp-org maintainers for access.
- **(c) RAMMS renders** (`ramms/`). These need a RAMMS Unreal editor build
  ([rammp-org/ramms-sim](https://github.com/rammp-org/ramms-sim)) on a GPU host. The generated job is run from the
  editor's Python console. This path was not tested from a fresh clone.
- The recorded chair runs, bags and archives that the reports reference are not in this repo.
- The repo has no LICENSE file yet. The third-party robot models keep their own licenses (see above).

---

# Internal workflows (WS13 kitchen simulation)

The rest of this README is the internal sprint documentation. Commands use the old `ws13-sim/` prefix, which is now
this repo's root. `--arm-assets` defaults to `third_party/` and can still point at a RAMMS `mujoco/` checkout.


**Replay on muk** · `cd ~/ws13-sim && ws13-sim/bin/sim play open-004` prints the MCAP and Foxglove layout. Use `sim list` for available recordings.

**Test the chair build on muk** · From `~/ws13-sim`, run `ws13-sim/bin/sim goal ~/ws13-sim-data/sim3/std-dry.json --build ~/ws13-sim-data/builds/tue3` with the desktop planner socket peer running. This starts and stops a fresh graph.

The recordings, exports and staged runtime live in `~/ws13-sim-data`. Set `WS13_WORK` to select a different data root.

[December 1 collision reproduction, camera checks, and RAMMS comparisons](REPORT_SIM4.md)

[Hook grip calibration, seven chair comparisons, and the open–close replay](REPORT_GRIP1.md)

The default kitchen starts with the Gen1.5 chair parked at the November 30 fridge look pose. The December 1 cases use their recorded start joints and a 623 mm arm-mount height from the December 1 look. The scene frame origin is the floor below the fridge pin. Positive X points out of the closed door, positive Y points from the hinge to the handle, and positive Z points up. MuJoCo owns robot and door state. RAMMS receives the same objects and poses for rendering.

## Generate and inspect on a CPU host

Run from the workspace root. On muk, add its installed uv to your PATH. Point `RAMMS_SOURCE` at a RAMMS checkout with the existing `mujoco/gen3_2f85` assets.

```sh
export PATH="$HOME/.local/bin:$PATH"
export RAMMS_SOURCE="$HOME/atdev/ramms-sim-src"
export WS13_WORK="${WS13_WORK:-$HOME/ws13-sim-data}"
export BUILD="$WS13_WORK/build"
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json

ws13-sim/env/python.sh ws13-sim/env/generate.py --arm-assets "$RAMMS_SOURCE/mujoco" --out "$BUILD"
ws13-sim/env/python.sh ws13-sim/env/view.py "$BUILD/kitchen.xml"
ws13-sim/env/python.sh ws13-sim/env/snapshot.py --build "$BUILD" --out "$WS13_WORK/stills"
ws13-sim/env/python.sh ws13-sim/env/verify.py --build "$BUILD"
```

`env/kitchen.yaml` is the entry point for the geometry, frames, chair pose and camera calibration. The two referenced station YAMLs carry appliance and finish provenance. [The CAD bay](env/cad/bay.yaml) defines the fridge case, counter case and taped front strips. The microwave’s placement on the CAD countertop and the surrounding room and lights are appearance estimates. [Dimension changes](env/cad/dimensions.md) Door dynamics plug into `stations.fridge_dynamics`. The MJCF `hinge` mapping feeds the named fridge hinge and the `driver` mapping carries the seal and pad properties that the stack adapter understands.

## Run a recorded start state

```sh
ws13-sim/env/python.sh ws13-sim/env/state.py --bag "$BAG" --out "$WS13_WORK/start.json"
# Or, for any chair run that has arm.npz
ws13-sim/env/python.sh ws13-sim/env/state.py --arm-log "$RUN/arm.npz" --out "$WS13_WORK/start.json"
ws13-sim/env/python.sh ws13-sim/env/snapshot.py --build "$BUILD" --state "$WS13_WORK/start.json" --out "$WS13_WORK/recorded-start"
```

The state JSON supplies seven Kinova angles in ROS joint order and named door angles in degrees. The default hinge state is closed, matching these recordings. Use `--offset-s` and `--fridge-door-deg` to select a sample and set a known nonzero angle. The gripper starts open for these look states. The JSON preserves the recorded finger reading when the source is `arm.npz`. The stack launcher accepts this JSON in `WS13_START_STATE`.

## Replay a recorded Hook Open

New kitchen builds put the Robotiq chassis 14 mm beyond the arm flange and carry the printed fridge bar's taped depth into the CAD registration. The GRIP1 contact trial also uses rounded pad collision geometry, tighter rigid-link constraints, and an effective pad coefficient of 0.30. It completed the three tested 20 mm opens and the run-127 open–close sequence. The parked close left a gap at the run-126 look. It also held the bar on two 12 mm pulls that slipped on the chair. Use it to exercise the recorded open–close sequence. Grip-dependent changes still need matching hardware evidence. [Run results and limits](REPORT_GRIP1.md)

Generate fixtures into a private work directory using the read-only chair archive. The selected lag, grasp depth and regrip settings are in the per-run overlay.

```sh
ws13-sim/env/python.sh ws13-sim/grip1/prepare_cases.py "$CHAIR_RUNS" "$WS13_WORK/grip1-cases"
CASE="$WS13_WORK/grip1-cases/127"
BUILD="$WS13_WORK/grip1-model"
ws13-sim/env/python.sh ws13-sim/env/generate.py --arm-assets "$RAMMS_SOURCE/mujoco" \
  --look "$CASE/look.json" --out "$BUILD"
ws13-sim/env/python.sh ws13-sim/grip1/contact_trial.py "$BUILD" "$BUILD-contact" --pad-cad
```

The test uses the existing planner-RPC stack with the generated contact model, `start.json` for the initial joints, `dynamics.json` for the archived speed and `hook.yaml` for the node settings. In a private copy of the stack, stage [recorded_node.py](grip1/recorded_node.py) next to `viz_node.py` and run it as the VIZ node entry point. Set `WS13_RECORDED_OBSERVATION=1` so the launcher gives it the model's archived look. This supplies the archived perception result to the unchanged Open planner. The round trip sends the existing parked-close goal to the same graph after the generated Open goal succeeds. Close uses the live simulated scene depth. [Parked-close goal](close1/close.json) and [stack setup](stack/README.md)

## Run the staged CPU stack on muk

The checkout, generated model and staged runtime are available on muk. The original speed-1 chair goal can exercise the same fridge node’s perception with live simulation frames and its archived wrist mask.

```sh
cd ~/ws13-sim
export PATH="$HOME/.local/bin:$PATH"
ws13-sim/bin/sim up
ws13-sim/bin/sim goal open-004
ws13-sim/bin/sim down
```

Expect a refused result at the missing planner service in CPU dry mode. The same goal reached that boundary with both camera streams, two accepted wrist fits, and the door and arm still at their start poses. For the full graph and independent GPU host set-up, see the [stack guide](stack/README.md).

## Validate against a new bag

```sh
ws13-sim/env/python.sh ws13-sim/accuracy/read_bag.py "$BAG" "$WS13_WORK/validation/samples"
# Mark the visible edges on the sampled JPEGs using the documented annotation schema.
ws13-sim/env/python.sh ws13-sim/accuracy/measure.py "$WS13_WORK/validation/samples" "$ANNOTATIONS" \
  --kitchen "$BUILD/kitchen.json" --parts "$BUILD/ramms/fridge/manifest.json" \
  --out "$WS13_WORK/validation/accuracy"
```

The read-only sampler needs stamped RGB-D, CameraInfo and TF. The scoring script reports both the calibrated geometry projection and the scene projection after a two-angle registration fit. See the annotation workflow and the depth quality rules. [Accuracy workflow](accuracy/README.md)

## RAMMS capture on the render host

Generate the environment on that host using the commands above. Generated XML and manifests contain local asset paths. Use `RAMMS_SOURCE` for that host's RAMMS checkout. The bundle includes the WS11 glTF/material importer. The capture bundle is reversible except for the imported content under `/Game/WS13Kitchen`, which is regenerated on subsequent runs.

```sh
ws13-sim/env/python.sh ws13-sim/ramms/prepare.py --build "$BUILD" \
  --out "$WS13_WORK/ramms-job"
```

In the RAMMS editor, open an empty level and run the generated script from its Python console.

```text
py /absolute/path/to/ws13-sim-data/ramms-job/run_in_editor.py
```

Use your absolute path when `WS13_WORK` differs. The editor script imports assets, poses the models, writes RGB PNGs, and reads scene and wrist optical depth into row-major `float32` metres. It uses a custom projection for the off-centre real intrinsics. Check `done.json` or `error.txt` in the job directory. The CAD fridge, microwave and whole-set RGB captures passed in RAMMS. The calibrated scene view also produced a depth readback. [Photos and RAMMS renders](REPORT_SIM4.md#ramms-and-evidence)

## SIM2 interface

| Interface | Contract |
| --- | --- |
| `$BUILD/kitchen.xml` | MuJoCo model with `look` keyframe, `chair` and `arm_mount` bodies, `joint_1` through `joint_7` joints and torque actuators, and `fridge_hinge` and `microwave_hinge` joints. |
| `$BUILD/kitchen.json` | World-to-arm placement as `world_T_arm_mount` (maps arm points into world); calibrated `arm_mount_T_scene_optical` and `eef_T_wrist_optical`; `cameras.<scene\|wrist>.{K,size,frame_id}`; station poses, RAMMS manifests and door dynamics. |
| `ws13-sim/env/state.py` | `from_bag`, `from_arm_log` and `apply(model, data, state)` expose the recorded start state. |
| `ws13-sim/env/camera.py` | `Cameras(model, profile).frame(data, "wrist")` or `"scene"` returns RGB8 and optical-Z uint16 millimetres in the real resolution. |
| `ws13-sim/stack/run.sh` | Isolated CPU preflight and GPU-enabled stack entry points. See the [stack runtime and endpoints](stack/README.md). |

Kitchen measurements, visuals and stack status are in [REPORT_SIM1.md](REPORT_SIM1.md).

## Playback and goals

`sim list` lists the November 30 node runs and full-rate kit bags, plus December 1 cases `open-101` and `open-102`. The December 1 cases have recorded arm data and plans and are marked `arm-log`. Playback exports require a staged ROS bag. Use the short name, a run directory, a ROS 2 bag directory or a standalone
bag payload. The original recordings stay read-only. The first playback
renders camera pairs offline and stores a seekable MCAP under
`~/ws13-sim-data/play/`. The printed `scp` command fetches the two viewer files.
In Foxglove, open the MCAP and import the provided layout once. All four camera
panels share the recording timeline. Switch to the VIZ1 stage views tab for
the original stage viewer's geometry, look images, grip, pull and search. The twin uses recorded arm and jaw joints and a
closed door, so use the recorded panels to inspect real door motion after the
pull. Playback is distinct from running the powered stack against the physical
door in the twin.

The small bags contain both RGB and depth cameras and TF, with RGB-D sampled
at about 1 Hz. They lack `/joint_states`, `/gripper_state`, `/ee_state`, and
`/rosout`. Playback uses the associated `arm.npz` for joints and jaw in radians
and `console.log` for stage logs, at its one-second timestamp precision. The
two full-rate bags include raw joint, jaw and hand wrench signals and the node
logs. VIZ1's stage views include its door-frame force derivation from separate
kit captures for all four runs. The Camera comparison tab's raw wrench panel
only has data for the full-rate bags.

`sim up` starts the pinned CPU runtime and leaves it running for goals.
`sim goal` accepts an original chair goal JSON or a recording alias and prints
the reached stages, exact run directory and a Foxglove file with VIZ1’s live
stage messages. For one of the four archived runs, the stack loads REPLAY1’s
recorded start joints, two look masks and the matching speed-case force
parameters. If the running stack holds a different case or has already sent
a goal, it restarts the plant before replaying. Use `sim up --case open-003`
to start that particular case up front. Without `--planner`, execution
stops at the missing planner before motion. With a configured GPU socket peer
it can run powered motion. See the [GPU host guide](stack/README.md).

A goal file can be the chair action envelope, a saved `run.json`, or the raw
`params_json` payload for a fridge open. With `--build WORKTREE`, the build
must be readable on muk. The launcher renders the front-grasp, base-off,
report-checks, stage-view profile with the staged chair kit. It starts from
open-002's park, look masks and speed-0.2 force calibration for the morning
goal files. Use `--plan1 2` for the Plan 2 profile and `--planner HOST` to
select a configured socket peer. The build-selected command defaults to the
`desktop` peer. The ROS graph and plant exit after the goal. The separately
started GPU peer has its own launcher and lifecycle.
[Morning runs and dry-step transcript](REPORT_SIM3.md)

`sim check open-003` re-runs the published camera comparison and accuracy table.
For a new recording, `sim check BAG` extracts synchronized RGB-D views and
renders matching twin views. Pass a second argument with hand-labelled
pixel features to score those edges for that bag.


## December 1 contact check and stack comparison

Use the [report](REPORT_SIM4.md) to interpret the replay in relation to the
real onset and the two camera views. In the commands below, run on muk from
`~/ws13-sim` with the CPU environment from the generation example.

```sh
SIM4="$WS13_WORK/sim4"
ws13-sim/env/python.sh ws13-sim/env/generate.py \
  --arm-assets "$RAMMS_SOURCE/mujoco" --out "$SIM4/today" --look today
ws13-sim/env/python.sh ws13-sim/env/replay_contacts.py \
  "$SIM4/today/kitchen.xml" "$SIM4/raw/r2"
WS13_BUILD_DIR="$SIM4/today" ws13-sim/bin/sim check \
  "$SIM4/photos" ws13-sim/accuracy/sim4/today-annotations.json
ws13-sim/bin/sim goal open-102 --build "$WS13_WORK/builds/tue4" --planner desktop
```

Use `--look LOOK_JSON` for another run with `handle_arm_mount` in metres and
`inward_yaw_deg` in degrees. The arm-mount height is the taped bar height
minus the look’s bar height. Use `--registration-variant
ws13-sim/env/cad/contact-aligned-20261201.json` with the December 1 look to
generate the experimental registration and run the same checks under a
different output directory. `WS13_BUILD_DIR` selects a prebuilt model for
the camera comparison. RGB-only prepared samples must include the camera
intrinsics and still labels. [December 1 photo staging](accuracy/sim4/prepare_photos.py)

On the staged scratch builds, run the exact-look A/B with the desktop planner
peer available. Stop the peer after each run. The observation scratch build
applies [recorded-look-sim.patch](stack/recorded-look-sim.patch) to tue4.
The cabinet scratch build also applies WS11 CAB2’s `cabinet-world.patch` and
[the small simulator wiring patch](stack/cabinet-world-sim.patch). The
planner boxes are generated from the same bay file used by MuJoCo.

```sh
WS13_RECORDED_OBSERVATION=1 ws13-sim/bin/sim goal open-102 \
  --build "$WS13_WORK/builds/tue4-sim4-observation" --planner desktop
WS13_RECORDED_OBSERVATION=1 WS13_CABINET_WORLD=1 ws13-sim/bin/sim goal open-102 \
  --build "$WS13_WORK/builds/tue4-sim4-cabinet" --planner desktop
```

## Test a cabinet-aware build against both December 1 bays

The cabinet-aware build accepts a handle-relative profile generated from
the same [CAD bay](env/cad/bay.yaml) as the physical twin. Generate it once
and supply the same file to every run. Use the
[recorded observation patch](stack/recorded-look-sim.patch) on a scratch
copy of the capability build to feed the measured handle and normal at
the geometry boundary.

```sh
work="${WS13_WORK:-$HOME/ws13-sim-data}"
mkdir -p "$work/sim5"
ws13-sim/env/python.sh ws13-sim/env/cad/bay_geometry.py \
  ws13-sim/env/cad/bay.yaml "$work/sim5/cabinet-bay.yaml" \
  --inflation-faces 0 1 1 0 0 0 --push-settle-margin-deg 5
export WS13_CABINET_BAY_FILE="$work/sim5/cabinet-bay.yaml"
export WS13_CABINET_INFLATION_M=0.040
export WS13_RECORDED_OBSERVATION=1
```

`WS13_CABINET_INFLATION_M` configures additional padding in the arm planner.
The profile generator accepts `--inflation-faces` with six 0/1 entries
for negative and positive depth, lateral and height. The December 1
directed profile uses `0 1 1 0 0 0` and 0.040 m additional padding.
It sets `--push-settle-margin-deg 5` to allow an initial 95° push when the
door sweep and the arm path both pass. The file defaults to zero margin.
A fresh grasp retry uses the standard target. See the
[December 1 cabinet validation](REPORT_SIM5.md) for the measured
bay comparisons, release offsets and scope of the observations.

The [calibrated retry patch](stack/calibrated-retry-look-sim.patch)
applies after the recorded observation patch. It injects the archived look
on the first detection. Later detections can use a common correction in
`WS13_LIVE_REFERENCE_BIAS_FILE`, a JSON vector subtracted from the fresh
simulated fit. The correction is measured in the nominal twin before
injection, and the same file is used across registrations. The capability
holds the original cabinet pose during the retry.

With the desktop peer running, pass `open-102` or `open-101` to `sim goal`
with `--build` pointing to the staged cabinet-aware build. Select the
physical bay with `WS13_BUILD_DIR`. The nominal December 1 build and the
contact-aligned build both carry the nominal recorded observation.
`WS13_PUSH_FIRST` accepts a JSON array for dry probes of a preferred
placement. It also selects the existing same-placement release replan.

[Physical clearance tool](accuracy/sim5/clearance.py) reads
the powered plant's `trace.npz`, or a dry run's `stage_plan.npz` with
`--planned`. Each input model supplies its own arm and cabinet transforms.
Positive front-plane distance is toward the chair.

[swing-offset-sim.patch](stack/swing-offset-sim.patch) is a scratch-build
experiment for release replanning. Set `WS13_SWING_OFFSET_DEG=-2` or
`WS13_SWING_OFFSET_DEG=2` to execute a freshly checked held pull at the
offset angle. The preflight push remains checked from the original
release angle, so the node's normal release check decides whether to
replan.

For the seeded comparison, set `WS13_GRASP_SEED_FILE` to a file containing
the proven grasp candidate below. The node reads this as an early search
candidate and still checks the entire route.

```json
{"grasp":"front","pitch":30,"lag":0,"standoff":0.12,"flip":false,"source":"plan","when":"2026-12-01"}
```

For a RAMMS replay bundle, pass the powered run's model directory and
`trace.npz` to [ramms/prepare.py](ramms/prepare.py). The whole-scene
capture uses the first trace sample for the still and resamples the arm,
jaw and door state at the specified playback rate for the video.

```sh
ws13-sim/env/python.sh ws13-sim/ramms/prepare.py \
  --build "$work/build-today" --trace "$run/trace.npz" \
  --out "$work/sim5/render" --fps 15
```


## Replay the evening December 1 park

`open-104` uses the source action, first joint state and mean reported
look of archive `20261201_234423_open`. Stage the read-only recording as
`$work/recordings/20261201_234423_open` before preparing the case.

```sh
run="$work/recordings/20261201_234423_open"
r4="$work/sim5/r4"
python3 ws13-sim/accuracy/sim5/prepare_r4.py "$run" "$r4"
cp "$r4/open-104.json" "$work/replay1/cases/open-104.json"
ws13-sim/env/python.sh ws13-sim/env/generate.py \
  --arm-assets "$RAMMS_SOURCE/mujoco" --out "$r4/nominal" \
  --look "$r4/observation.json"
ws13-sim/env/python.sh ws13-sim/accuracy/sim5/fit_r4_pivot.py \
  "$r4/nominal" "$run/console.log" "$r4/fitted-pivot"
```

Set `WS13_BUILD_DIR` to the fitted-pivot plant for the physical sensitivity
test. With the cabinet-aware build and the directed cabinet profile at
40 mm inflation and zero settling margin, run `sim goal open-104` with
`WS13_RECORDED_OBSERVATION=1`. A live grasp retry, if needed, uses the same
observation corrections as the earlier December tests.

The finished December 1 captures show the accepted nominal R2 repeat.
The video plays the physical trace at 15 fps. [Wide still](media/ramms-sim5-full.png) ·
[Opening video](media/ramms-sim5-open.mp4) · [SIM5 report](REPORT_SIM5.md)
