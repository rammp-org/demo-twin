"""Measure the unpowered microwave door against its own shell."""

import argparse
from collections import defaultdict
from pathlib import Path
import json

import mujoco as mj
import numpy as np


def sweep(path):
    model = mj.MjModel.from_xml_path(str(path))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    door = model.body("microwave_door").id
    joint = model.joint("microwave_hinge")
    shell = model.geom("microwave_shell").id
    contacts = defaultdict(list)
    for angle in range(121):
        data.qpos[joint.qposadr[0]] = np.radians(angle)
        mj.mj_fwdPosition(model, data)
        for contact in data.contact:
            if shell not in contact.geom or contact.dist > 0:
                continue
            g0, g1 = map(int, contact.geom)
            other = g1 if g0 == shell else g0
            if model.geom_bodyid[other] == door:
                contacts[model.geom(other).name].append((angle, round(1000 * contact.dist, 3)))
    return {key: dict(first_deg=min(a for a, _ in pairs), deepest_mm=min(d for _, d in pairs))
            for key, pairs in contacts.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    print(json.dumps(sweep(args.model), indent=2))
