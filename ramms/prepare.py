"""Prepare a RAMMS capture bundle from the same model and state used by MuJoCo."""
import argparse
import json
import math
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # this repo; WS11 inputs are vendored under ws11-fridge/
sys.path.insert(0, str(HERE.parent / "env"))
sys.path.insert(0, str(REPO / "ws11-fridge/scene"))
from state import apply
from render_station import unreal_pose


def body_pose(data, name):
    body = data.body(name)
    return unreal_pose(body.xmat.reshape(3, 3), body.xpos)


def camera_pose(data, name):
    camera = data.camera(name)
    gl = camera.xmat.reshape(3, 3)
    # OpenGL has right/up/back axes. RAMMS wants forward/left/up.
    return unreal_pose(np.column_stack([-gl[:, 2], -gl[:, 0], gl[:, 1]]), camera.xpos)


def jobs(build, output, state, *, trace=None, fps=15, start_s=None, preimported=False):
    profile = json.loads((build / "kitchen.json").read_text())
    manifests = {name: json.loads(Path(file).read_text()) for name, file in profile["manifests"].items()}
    model = mj.MjModel.from_xml_path(str(build / "kitchen.xml"))
    data = mj.MjData(model)
    apply(model, data, state)
    room = profile["room"]

    def items(include_robot):
        for name, manifest in manifests.items():
            if not include_robot and name in {"arm", "chair"}:
                continue
            for part in manifest["parts"]:
                if name == "arm":
                    body_name = part["body"]
                elif part["body"] == "door":
                    body_name = manifest["door_body"]
                else:
                    body_name = name
                item = dict(asset=part["asset"], pose=body_pose(data, body_name))
                if trace is not None and (name == "arm" or part["body"] == "door"):
                    item["moving_body"] = body_name
                yield item

    def capture(name, camera, spec, include_robot):
        width, height = spec["size"]
        K = spec.get("K")
        fov = spec.get("fov_deg") if K is None else math.degrees(2 * math.atan(width / (2 * K[0][0])))
        return dict(name=name, meshes=list(items(include_robot)), pose=camera_pose(data, camera),
                    size=[width, height], fov_deg=fov, K=K)

    whole_view = profile.get("whole_view") or profile["room_layout_placeholder"]["whole_view"]
    if trace is None:
        captures = [capture(name, name + "_camera", spec, True) for name, spec in profile["cameras"].items()]
        captures.append(capture("whole", "whole", whole_view, True))
        for station in ("fridge", "microwave"):
            for name, spec in manifests[station]["views"].items():
                if state is None:
                    for appliance in ("fridge", "microwave"):
                        hinge = data.joint(manifests[appliance]["hinge_joint"])
                        hinge.qpos[:] = math.radians(spec["door_deg"] if station == appliance else 0)
                    mj.mj_forward(model, data)
                captures.append(capture(name, name, spec, False))
    else:
        with np.load(trace) as archive:
            times, qpos = archive["trace"][:, 0], archive["qpos"]
        data.qpos[:] = qpos[0]
        mj.mj_fwdPosition(model, data)
        wide = capture("whole", "whole", whole_view, True)
        moving_parts = [i for i, item in enumerate(wide["meshes"]) if "moving_body" in item]
        moving_bodies = [wide["meshes"][i]["moving_body"] for i in moving_parts]
        samples = np.arange(max(times[0], start_s or 0.0), times[-1], 1 / fps)
        if not len(samples):
            raise ValueError("The selected start time follows the last trace sample")
        frames = []
        for i in np.searchsorted(times, samples):
            data.qpos[:] = qpos[i]
            mj.mj_fwdPosition(model, data)
            frames.append([body_pose(data, name) for name in moving_bodies])
        wide["animation"] = dict(fps=fps, start_s=float(samples[0]), moving_parts=moving_parts, frames=frames)
        captures = [wide]

    output.mkdir(parents=True, exist_ok=True)
    (output / "import_materials.py").write_bytes((HERE / "import_materials.py").read_bytes())
    lights = [dict(xyz=[100 * x, -100 * y, 100 * z], rpy=[0, -90, 0], lumens=lumens, size=[120, 60])
              for x, y, z, lumens in room["lights"]]
    x, y, z, lumens = room["fill"]
    lights.append(dict(xyz=[100 * x, -100 * y, 100 * z], rpy=[0, 0, 180], lumens=lumens, size=[300, 200]))
    spec = dict(captures=captures, lights=lights, exposure=room["exposure"], manifests=profile["manifests"],
                preimported=preimported)
    (output / "capture.json").write_text(json.dumps(spec, indent=2))
    source = (HERE / "capture_in_editor.py").read_text()
    (output / "run_in_editor.py").write_text(
        "from pathlib import Path\nJOB = Path(__file__).resolve().parent\n" + source
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--trace", type=Path, help="render a wide still and real-time frames from trace.npz")
    parser.add_argument("--fps", type=int, default=15)
    parser.add_argument("--start-s", type=float, help="trim the stationary pre-roll before this plant time")
    parser.add_argument("--preimported", action="store_true", help="reuse the editor project's previously imported meshes")
    args = parser.parse_args()
    if args.fps < 1:
        parser.error("--fps must be positive")
    jobs(args.build, args.out.resolve(), json.loads(args.state.read_text()) if args.state else None,
         trace=args.trace, fps=args.fps, start_s=args.start_s, preimported=args.preimported)



if __name__ == "__main__":
    main()
