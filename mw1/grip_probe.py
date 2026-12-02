"""Probe the real plant adapter's jaw servo at a prepositioned closed-door grasp."""

import argparse
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from calibrated_device import Device


def probe(model, work, joints):
    plant = Device(model, dict(station="microwave", geometry={"hinge_along_door_m": .3329},
                               start_state={"arm_joints_rad": joints}), work)
    q = np.asarray(joints)
    zero = np.zeros(7)
    mode = np.zeros(7, dtype=int)
    results = {}
    for phase, seconds, target, force in (
        ("firm", 1.0, 1.0, .5), ("loosen", .3, None, .02), ("light", 1.0, .82, .02),
    ):
        if target is None:
            target = plant.gripper.closure - .04
        for _ in range(round(seconds / plant.model.opt.timestep)):
            plant.step(mode, q, zero, zero, (1., target, .5, force))
        counts = dict(bar_pad=0, face_hand=0)
        for contact in plant.data.contact:
            a, b = map(int, contact.geom)
            names = (plant.model.geom(a).name, plant.model.geom(b).name)
            if contact.dist <= 0. and any(i in plant.pads for i in (a, b)):
                counts["bar_pad"] += any(name.startswith("microwave_handle") for name in names)
            if contact.dist <= 0. and any(i in plant.hand for i in (a, b)):
                counts["face_hand"] += "microwave_door_frame" in names
        results[phase] = dict(target=target, force=force, closure=plant.gripper.closure,
                              hinge_deg=float(np.degrees(plant.data.qpos[plant.hinge_qpos])),
                              pad_normal_n=float(plant.pad_normal_n[plant.frame - 1]), **counts)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("x", type=float)
    parser.add_argument("y", type=float)
    args = parser.parse_args()
    rows = json.loads(args.geometry.read_text())
    joints = next(row["q0"] for row in rows if row["park"][:2] == [args.x, args.y])
    model = Path((args.run / "model.path").read_text().strip())
    print(json.dumps(probe(model, args.run, joints), indent=2))
