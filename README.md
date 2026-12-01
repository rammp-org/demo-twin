# WS13 kitchen simulation

**Replay on muk** · `cd ~/ws13-sim && ws13-sim/bin/sim play open-004` prints the MCAP and Foxglove layout. Use `sim list` for available recordings.

**Test the chair build on muk** · From `~/ws13-sim`, run `ws13-sim/bin/sim goal ~/ws13-sim-data/sim3/std-dry.json --build ~/ws13-sim-data/builds/tue3` with the desktop planner socket peer running. This starts and stops a fresh graph.

The recordings, exports and staged runtime live in `~/ws13-sim-data`. Set `WS13_WORK` to select a different data root.

[December 1 collision reproduction, camera checks, and RAMMS comparisons](REPORT_SIM4.md)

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
