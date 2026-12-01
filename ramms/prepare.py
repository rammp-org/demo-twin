"""Prepare a RAMMS capture bundle from the same model and state used by MuJoCo."""
import argparse
import json
import math
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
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


def jobs(build, output, state, installer):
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
                yield dict(asset=part["asset"], pose=body_pose(data, body_name))

    def capture(name, camera, spec, include_robot):
        width, height = spec["size"]
        K = spec.get("K")
        fov = spec.get("fov_deg") if K is None else math.degrees(2 * math.atan(width / (2 * K[0][0])))
        return dict(name=name, meshes=list(items(include_robot)), pose=camera_pose(data, camera),
                    size=[width, height], fov_deg=fov, K=K)

    captures = [capture(name, name + "_camera", spec, True) for name, spec in profile["cameras"].items()]
    captures.append(capture("whole", "whole", profile["room_layout_placeholder"]["whole_view"], True))
    for station in ("fridge", "microwave"):
        for name, spec in manifests[station]["views"].items():
            if state is None:
                for appliance in ("fridge", "microwave"):
                    data.joint(manifests[appliance]["hinge_joint"]).qpos[:] = math.radians(spec["door_deg"] if station == appliance else 0)
                mj.mj_forward(model, data)
            captures.append(capture(name, name, spec, False))

    output.mkdir(parents=True, exist_ok=True)
    # Reuse the already tested WS11 glTF/material importer with an isolated job directory.
    source = installer.read_text()
    anchor = 'BUILD = Path("/mnt/data/ws11-fridge-scene/build")'
    if source.count(anchor) != 1:
        raise ValueError(f"Unexpected WS11 importer layout in {installer}")
    patched = source.replace(anchor, f"BUILD = Path({str(output)!r})")
    (output / "import_station.py").write_text(patched)
    lights = [dict(xyz=[100 * x, -100 * y, 100 * z], rpy=[0, -90, 0], lumens=lumens, size=[120, 60])
              for x, y, z, lumens in room["lights"]]
    x, y, z, lumens = room["fill"]
    lights.append(dict(xyz=[100 * x, -100 * y, 100 * z], rpy=[0, 0, 180], lumens=lumens, size=[300, 200]))
    spec = dict(captures=captures, lights=lights, exposure=room["exposure"], manifests=profile["manifests"])
    (output / "capture.json").write_text(json.dumps(spec, indent=2))
    source = (HERE / "capture_in_editor.py").read_text()
    (output / "run_in_editor.py").write_text("from pathlib import Path\n" + f"JOB = Path({str(output)!r})\n" + source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--installer", type=Path, required=True,
                        help="RAMMS checkout's Scripts/ws11_scene/import_station.py")
    args = parser.parse_args()
    jobs(args.build, args.out.resolve(), json.loads(args.state.read_text()) if args.state else None, args.installer)


if __name__ == "__main__":
    main()
