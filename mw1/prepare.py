"""Stage a microwave-relative park, nominal observation and collision profile."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
import yaml

from geometry import collider_groups


def prepare(source, output, x, y, depth, target, lag, tilt):
    model = mj.MjModel.from_xml_path(str(source))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    mj.mj_forward(model, data)
    bar = data.site("microwave_handle_site").xpos.copy()
    front = bar + [.009, 0., 0.]
    chair = model.body("chair")
    park = [front[0] + x, front[1] + y, data.xpos[chair.id, 2]]
    rotation = np.diag([-1., -1., 1.])
    transform = np.eye(4)
    transform[:3, :3], transform[:3, 3] = rotation, park
    local = rotation.T @ (front - park)

    geoms = collider_groups(model)
    boxes = []
    for i in geoms["counter"] + geoms["countercase"] + geoms["fridgecase"]:
        if model.geom_type[i] != mj.mjtGeom.mjGEOM_BOX:
            raise ValueError("expected axis-aligned cabinet boxes")
        centre = data.geom_xpos[i] - front
        dims = 2 * np.abs(data.geom_xmat[i].reshape(3, 3)) @ model.geom_size[i]
        boxes.append(dict(name=model.geom(i).name, position=(-centre[0], centre[1], centre[2]),
                          dims=dims.tolist()))
    bay = dict(handle_height_m=float(front[2]), cabinet_bay=boxes)
    output.mkdir(parents=True, exist_ok=True)
    (output / "bay.yaml").write_text(yaml.safe_dump(json.loads(json.dumps(bay))))
    profile = yaml.safe_load(Path(__file__).with_name("hook.yaml").read_text())["/fridge"]["ros__parameters"]
    profile.update(open_grasp_deeper_m=depth, open_hook_target_deg=target,
                   open_hook_lags_deg=[lag], open_hook_tilt_deg=tilt)
    (output / "params.yaml").write_text(yaml.safe_dump(profile))
    (output / "observation.json").write_text(json.dumps(dict(handle_arm_mount=local.tolist(), inward_yaw_deg=0.)))

    root = ET.parse(source)
    node = root.find(".//body[@name='chair']")
    node.set("pos", " ".join(map(str, park)))
    node.set("quat", "0 0 0 1")
    # Match the Dec 1 Gen1.5 survey used by the deployed planner. The old
    # scan_05 box extended 72 mm too far towards the arm and intersected home.
    scan = node.find("geom[@name='chair_seat_scan_05']")
    if scan is not None:
        scan.set("name", "chair_seat_measured_armrest")
        scan.set("pos", "-0.327 -0.0075 0.333")
        scan.set("size", "0.185 0.0525 0.015")
        bracket = ET.SubElement(node, "geom", scan.attrib)
        bracket.set("name", "chair_seat_armrest_bracket")
        bracket.set("pos", "-0.377 -0.0075 0.274")
        bracket.set("size", "0.135 0.0525 0.044")
    for asset in root.findall("asset/*"):
        if "file" in asset.attrib:
            asset.set("file", str((source.parent / asset.get("file")).resolve()))
    root.write(output / "kitchen.xml")
    kitchen = json.loads(source.with_suffix(".json").read_text())
    kitchen["world_T_arm_mount"] = transform.tolist()
    kitchen["door_dynamics"] = {}
    (output / "kitchen.json").write_text(json.dumps(kitchen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--x", type=float, required=True)
    parser.add_argument("--y", type=float, required=True)
    parser.add_argument("--depth", type=float, required=True)
    parser.add_argument("--target", type=float, default=75.)
    parser.add_argument("--lag", type=float, default=46.)
    parser.add_argument("--tilt", type=int, default=5)
    args = parser.parse_args()
    prepare(args.model.resolve(), args.output, args.x, args.y, args.depth, args.target, args.lag, args.tilt)
