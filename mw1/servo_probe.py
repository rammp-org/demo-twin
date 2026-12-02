"""Diagnostic position-servo replay of a guarded IK path in the MCU plant.

The real hinge and jaws are free. This starts at the grasp and bypasses
ROS, cuRobo, and the hook's impedance/tracking logic. It cannot authorize
a hardware trajectory.
"""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np

from calibrated_device import Device
from geometry import collider_groups


def trial(model, work, poses, light_target, light_force, variant):
    path = np.asarray(poses)
    start = path[0, 1:].tolist()
    episode = dict(station="microwave", geometry={"hinge_along_door_m": .3329},
                   start_state={"arm_joints_rad": start})
    plant = Device(model, episode, work)
    zero = np.zeros(7)
    mode = np.zeros(7, dtype=int)
    groups = {group: set(indices) for group, indices in collider_groups(plant.model).items()}
    watched = ("face", "shell", "counter", "countercase", "fridgecase")
    # Each stage records physical angle, closure and earliest unintended
    # arm contact. These independent plant measurements are not computed
    # from the desired path angle.
    rows = []
    collisions = {}
    bar = {i for i in plant.door if plant.model.geom(i).name.startswith("microwave_handle")}

    def advance(lab, seconds, angle_start, angle_end, target, force, watch_grip):
        steps = round(seconds / plant.model.opt.timestep)
        closed = plant.gripper.closure
        for i in range(steps + 1):
            u = i / steps
            angle = angle_start + (angle_end - angle_start) * u * u * (3. - 2. * u)
            q = np.array([np.interp(angle, path[:, 0], k) for k in path[:, 1:].T])
            plant.step(mode, q, zero, zero, (1., target, .5, force))
            if i % 10:
                continue
            measured = float(np.degrees(plant.data.qpos[plant.hinge_qpos]))
            closure = plant.gripper.closure
            pad_contacts = sum(
                1 for c in plant.data.contact
                if c.dist <= 0 and set(c.geom) & bar and set(c.geom) & plant.pads
            )
            rows.append([lab, angle, measured, closure, pad_contacts, float(plant.data.time)])
            for contact in plant.data.contact:
                pair = set(contact.geom)
                if contact.dist > 0 or not pair & groups["arm"]:
                    continue
                for group in watched:
                    if pair & groups[group] and group not in collisions:
                        collisions[group] = dict(goal_deg=angle, measured_deg=measured,
                                                 closure=closure, dist_mm=1000. * contact.dist)
            if collisions:
                return "unexpected contact"
            if watch_grip and closure >= min(light_target - .01, closed + .05):
                return "closure stop"
        return "finished stage"

    phases = [
        ("firm close", 1., 0., 0., 1., .5, False),
        ("firm pull", 1.5, 0., 8., 1., .5, False),
        ("loosen", .35, 8., 8., None, light_force, False),
        ("light reclose", .6, 8., 8., light_target, light_force, False),
        ("light pull", 9., 8., float(path[-1, 0]), light_target, light_force, True),
    ]
    outcome = {}
    for label, seconds, low, high, target, force, watch in phases:
        if target is None:
            target = plant.gripper.closure - .04
        outcome[label] = advance(label, seconds, low, high, target, force, watch)
        if outcome[label] != "finished stage":
            break
    np.savez(work / f"servo-probe-{variant}-{light_target:.2f}-{light_force:.2f}.npz", values=np.asarray([row[1:] for row in rows], dtype=float),
             phase=np.asarray([row[0] for row in rows]), columns=["target_deg", "hinge_deg", "closure", "pad_contacts", "sim_time_s"])
    return dict(stages=outcome, unexpected_contacts=collisions,
                stage_ends={name: next(row[1:] for row in rows[::-1] if row[0] == name) for name in outcome},
                final=rows[-1],
                peak_angle_deg=max(row[2] for row in rows))


def relieve_shell(model):
    """Remove only the modeled shell/door interference for a sensitivity case."""
    document = ET.parse(model)
    parent = next(node for node in document.iter("body")
                  if node.find("./geom[@name='microwave_shell']") is not None)
    shell = parent.find("./geom[@name='microwave_shell']")
    parent.remove(shell)
    ET.SubElement(parent, "body", name="microwave_shell_collision").append(shell)
    ET.SubElement(document.getroot().find("contact"), "exclude",
                  body1="microwave_shell_collision", body2="microwave_door")
    path = model.with_name("kitchen-relieved-shell.xml")
    document.write(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("--light-target", type=float, default=.82)
    parser.add_argument("--light-force", type=float, default=.02)
    parser.add_argument("--relieve-shell", action="store_true")
    args = parser.parse_args()
    rows = json.loads(args.geometry.read_text())
    if len(rows) != 1 or rows[0]["clear_angle"] is None or rows[0]["clear_angle"] != rows[0]["angle"]:
        raise SystemExit("requires a single collision-free IK path")
    model = args.case / "kitchen.xml"
    variant = "nominal"
    if args.relieve_shell:
        model = relieve_shell(model)
        variant = "relieved-shell"
    print(json.dumps(trial(model, args.case, rows[0]["poses"], args.light_target, args.light_force, variant), indent=2))
