"""Isolate the fitted cabinet shift while holding the fridge and recorded grasp fixed."""

import argparse
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation


def transform(position, matrix):
    result = np.eye(4)
    result[:3, :3] = matrix.reshape(3, 3)
    result[:3, 3] = position
    return result


def build(nominal, aligned, output):
    shutil.copytree(nominal, output)
    nominal_profile = json.loads((nominal / "kitchen.json").read_text())
    aligned_profile = json.loads((aligned / "kitchen.json").read_text())
    base = np.asarray(nominal_profile["world_T_arm_mount"])
    variant = np.asarray(aligned_profile["world_T_arm_mount"])
    displacement = base @ np.linalg.inv(variant)
    path = output / "kitchen.xml"
    xml = ET.parse(path)
    model = mj.MjModel.from_xml_path(str(path))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    count = 0
    for geom in xml.findall(".//geom"):
        name = geom.get("name", "")
        if not name.startswith(("fridge_case_", "taped_", "counter")):
            continue
        g = model.geom(name)
        if not g.contype[0]:
            continue
        pose = data.geom(g.id)
        parent = data.body(g.bodyid[0])
        local = np.linalg.inv(transform(parent.xpos, parent.xmat)) @ displacement @ transform(pose.xpos, pose.xmat)
        geom.set("pos", " ".join(map(str, local[:3, 3])))
        geom.set("quat", " ".join(map(str, np.roll(Rotation.from_matrix(local[:3, :3]).as_quat(), 1))))
        count += 1
    if count != 23:
        raise ValueError(f"Expected 23 cabinet colliders, found {count}")
    xml.write(path)
    nominal_profile["cabinet_only_registration_variant"] = aligned_profile["registration_variant"]
    (output / "kitchen.json").write_text(json.dumps(nominal_profile, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nominal", type=Path)
    parser.add_argument("aligned", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.nominal, args.aligned, args.output)
