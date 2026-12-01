# WS13 kitchen simulation

The kitchen starts with the Gen1.5 chair parked at the November 30 fridge look pose. The scene frame origin is the floor below the fridge pin. Positive X points out of the closed door, positive Y points from the hinge to the handle, and positive Z points up. MuJoCo owns robot and door state. RAMMS receives the same objects and poses for rendering.

## Generate and inspect on a CPU host

Run from the workspace root. On muk, add its installed uv to your PATH. Point `RAMMS_SOURCE` at a RAMMS checkout with the existing `mujoco/gen3_2f85` assets.

```sh
export PATH="$HOME/.local/bin:$PATH"
export RAMMS_SOURCE="$HOME/atdev/ramms-sim-src"
export WS13_WORK=/tmp/ws13-sim1
export BUILD="$WS13_WORK/build"
export MUJOCO_GL=egl LIBGL_ALWAYS_SOFTWARE=1
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json

ws13-sim/env/python.sh ws13-sim/env/generate.py --arm-assets "$RAMMS_SOURCE/mujoco" --out "$BUILD"
ws13-sim/env/python.sh ws13-sim/env/view.py "$BUILD/kitchen.xml"
ws13-sim/env/python.sh ws13-sim/env/snapshot.py --build "$BUILD" --out "$WS13_WORK/stills"
ws13-sim/env/python.sh ws13-sim/env/verify.py --build "$BUILD"
```

`env/kitchen.yaml` is the entry point for the geometry, frames, chair pose and camera calibration. The two referenced station YAMLs carry per-field tape and photo provenance. Update station placement and provisional room measurements in `room_layout_placeholder`. Door dynamics plug into `stations.fridge_dynamics`. The MJCF `hinge` mapping feeds the named fridge hinge and the `driver` mapping carries the seal and pad properties that the stack adapter understands.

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
WS13_START_STATE=/tmp/ws13-sim1/start.json \
WS13_RECORDED_LOOK=/tmp/ws13-sim1/inputs/20261201_013231_look1_try1.npz \
  nice taskset -c 8-15 ws13-sim/stack/run.sh cpu-smoke /tmp/ws13-sim1/inputs/run.json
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
py /tmp/ws13-sim1/ramms-job/run_in_editor.py
```

Use your absolute path when `WS13_WORK` differs. The editor script imports assets, poses the models, writes RGB PNGs, and reads scene and wrist optical depth into row-major `float32` metres. It uses a custom projection for the off-centre real intrinsics. Check `done.json` or `error.txt` in the job directory. The bundle preparation passed on CPU. The editor capture and RAMMS depth readback still need their first verification on a GPU host.

## SIM2 interface

| Interface | Contract |
| --- | --- |
| `$BUILD/kitchen.xml` | MuJoCo model with `look` keyframe, `chair` and `arm_mount` bodies, `joint_1` through `joint_7` joints and torque actuators, and `fridge_hinge` and `microwave_hinge` joints. |
| `$BUILD/kitchen.json` | World-to-arm placement as `world_T_arm_mount` (maps arm points into world); calibrated `arm_mount_T_scene_optical` and `eef_T_wrist_optical`; `cameras.<scene\|wrist>.{K,size,frame_id}`; station poses, RAMMS manifests and door dynamics. |
| `ws13-sim/env/state.py` | `from_bag`, `from_arm_log` and `apply(model, data, state)` expose the recorded start state. |
| `ws13-sim/env/camera.py` | `Cameras(model, profile).frame(data, "wrist")` or `"scene"` returns RGB8 and optical-Z uint16 millimetres in the real resolution. |
| `ws13-sim/stack/run.sh` | Isolated CPU preflight and GPU-enabled stack entry points. See the [stack runtime and endpoints](stack/README.md). |

Kitchen measurements, visuals and stack status are in [REPORT_SIM1.md](REPORT_SIM1.md).
