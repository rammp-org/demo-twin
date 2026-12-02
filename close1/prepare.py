"""Build the CLOSE1 trial inputs from the baseline saved door geometry."""

import argparse
from itertools import product
import json
import math
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ENV = HERE.parent / "env"
HOME = [0.4711, -2.0048, 3.1208, -2.1846, 0.0614, -1.1793, 1.2785]
LOOK = [1.15122, -0.86254, -2.14326, -2.27853, 2.30541, 1.82422, 0.07330]
TONIGHT = ([0.76, -0.065, 0.365], -3.5)


def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def repark(door, handle, yaw_deg, angle):
    anchor = door["cabinet_anchor"]
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw - anchor[3]), math.sin(yaw - anchor[3])
    updated = dict(door)
    for key in ("closed_grasp_pos", "closed_handle", "hinge", "hinge_pivot", "hinge_estimate",
                "closed_hold_pos", "front_hold"):
        if door.get(key) is not None:
            x, y, z = [v - a for v, a in zip(door[key], anchor[:3], strict=True)]
            updated[key] = [handle[0] + c*x - s*y, handle[1] + s*x + c*y, handle[2] + z]
    dz = handle[2] - anchor[2]
    for key in ("handle_mid_z", "support_floor_z", "cabinet_sweep_handle_z"):
        updated[key] += dz
    updated["door_z"] = [z + dz for z in door["door_z"]]
    updated.update(
        closed_normal=[-math.cos(yaw), -math.sin(yaw), 0.0],
        cabinet_anchor=[*handle, yaw],
        door_open_deg=angle,
    )
    return updated


def prepare(work, seed, depth, parks, angles):
    bay = yaml.safe_load((ENV / "cad" / "bay.yaml").read_text())
    bay["registration"]["door_face_behind_strips_front_m"] = depth / 100
    bay_path = work / f"bay-{depth:02d}.yaml"
    bay_path.write_text(yaml.safe_dump(bay))
    config = yaml.safe_load((ENV / "kitchen.yaml").read_text())
    config["cad_bay"] = str(bay_path)
    config["chair"]["collision_layers"][0] = str(HERE / "gen15-seat-6d39293.yaml")
    config_path = work / f"kitchen-{depth:02d}.yaml"
    config_path.write_text(yaml.safe_dump(config))
    for (dx, dy, yaw_delta), angle in product(parks, angles):
        key = f"d{depth:02d}-x{dx:+d}-y{dy:+d}-yaw{yaw_delta:+d}-a{angle:02d}"
        case = work / key
        case.mkdir(exist_ok=True)
        handle, yaw = TONIGHT
        shifted = [handle[0] + dx / 100, handle[1] + dy / 100, handle[2]]
        yaw += yaw_delta
        dump(case / "look.json", dict(handle_arm_mount=shifted, inward_yaw_deg=yaw))
        dump(case / "door.json", repark(seed, shifted, yaw, angle))
        dump(case / "start.json", dict(arm_joints_rad=HOME, door_deg={"fridge_hinge": angle}))
        dump(case / "case.json", dict(depth_cm=depth, dx_cm=dx, dy_cm=dy, yaw_deg=yaw_delta, angle_deg=angle))
        (case / "kitchen.config").write_text(str(config_path) + "\n")
        yield key


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("seed", type=Path)
    parser.add_argument("--nominal", action="store_true")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    seed = json.loads(args.seed.read_text())
    parks = [(0, 0, 0)] if args.nominal else list(product((-3, 0, 3), repeat=3))
    angles = [94] if args.nominal else [80, 94, 100]
    for depth in ([0] if args.nominal else [0, 2, 4]):
        for name in prepare(args.work.resolve(), seed, depth, parks, angles):
            print(name)
