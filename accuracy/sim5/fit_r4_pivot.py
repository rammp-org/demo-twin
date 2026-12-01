"""Build an R4 sensitivity plant with the pivot from the recorded pull arc."""

import argparse
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nominal", type=Path)
    parser.add_argument("console", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    match = re.search(r"hinge from the swing's arc: \[([^\]]+)\]", args.console.read_text())
    target_xy = np.asarray([float(value) for value in match[1].split()])
    model = mj.MjModel.from_xml_path(str(args.nominal / "kitchen.xml"))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    arm = data.body("arm_mount")
    arm_rotation = arm.xmat.reshape(3, 3)
    joint = model.joint("fridge_hinge")
    anchor = data.xanchor[joint.id]
    source = arm_rotation.T @ (anchor - arm.xpos)
    delta_world = arm_rotation[:, :2] @ (target_xy - source[:2])
    door_rotation = data.xmat[joint.bodyid[0]].reshape(3, 3)
    new_position = joint.pos + door_rotation.T @ delta_world

    shutil.copytree(args.nominal, args.output)
    path = args.output / "kitchen.xml"
    document = ET.parse(path)
    document.find(".//joint[@name='fridge_hinge']").set("pos", " ".join(map(str, new_position)))
    document.write(path, encoding="unicode")
    changed = mj.MjModel.from_xml_path(str(path))
    state = mj.MjData(changed)
    mj.mj_forward(changed, state)
    np.testing.assert_allclose(state.geom_xpos, data.geom_xpos, atol=1e-8)
    final = arm_rotation.T @ (state.xanchor[joint.id] - arm.xpos)
    np.testing.assert_allclose(final[:2], target_xy, atol=1e-8)
    print(f"pivot arm_mount XY m: {source[:2]} -> {final[:2]}")


if __name__ == "__main__":
    main()
