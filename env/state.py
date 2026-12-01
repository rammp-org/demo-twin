"""Read a run's start state and apply it through the environment's named joints."""
import argparse
import json
import math
from pathlib import Path

import mujoco as mj
import numpy as np

ARM_JOINTS = tuple(f"joint_{i}" for i in range(1, 8))
DOORS = ("fridge_hinge", "microwave_hinge")


def from_bag(path, *, offset_s=0.):
    """Extract the first complete JointState at or after offset_s from bag start."""
    from rosbags.highlevel import AnyReader
    from rosbags.typesys import Stores, get_typestore

    with AnyReader([Path(path)], default_typestore=get_typestore(Stores.ROS2_HUMBLE)) as bag:
        connections = [conn for conn in bag.connections if conn.topic == "/joint_states"]
        if not connections:
            raise ValueError(f"No /joint_states in {path}")
        start = bag.start_time + round(offset_s * 1e9)
        for conn, timestamp, raw in bag.messages(connections=connections, start=start):
            message = bag.deserialize(raw, conn.msgtype)
            joints = dict(zip(message.name, message.position))
            if all(name in joints or f"arm_{name}" in joints for name in ARM_JOINTS):
                angles = [float(joints[name] if name in joints else joints[f"arm_{name}"]) for name in ARM_JOINTS]
                return dict(arm_joints_rad=angles, door_deg={"fridge_hinge": 0.},
                            source=str(path), receive_timestamp_ns=timestamp)
    raise ValueError(f"No complete seven-joint state at {offset_s}s in {path}")


def from_arm_log(path, *, offset_s=0.):
    """Load an initial sample from the arm.npz stored beside a real run.json."""
    with np.load(path, allow_pickle=False) as data:
        times = data["t"]
        index = int(np.searchsorted(times, times[0] + offset_s))
        if index == len(times):
            raise ValueError(f"No arm sample at {offset_s}s in {path}")
        return dict(arm_joints_rad=data["joints"][index].tolist(), door_deg={"fridge_hinge": 0.},
                    recorded_finger_position_rad=float(data["gripper"][index]),
                    source=str(path), arm_timestamp_s=float(times[index]))


def apply(model, data, state=None):
    """Reset to look, then apply optional case state; angles and jaw are radians."""
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    if state is not None:
        angles = np.asarray(state["arm_joints_rad"], dtype=float)
        if angles.shape != (7,) or not np.all(np.isfinite(angles)):
            raise ValueError("arm_joints_rad must contain seven finite angles")
        for name, angle in zip(ARM_JOINTS, angles):
            data.joint(name).qpos[:] = angle
        for name, angle in state.get("door_deg", {}).items():
            if name not in DOORS or not math.isfinite(angle):
                raise ValueError(f"Invalid hinge state {name}: {angle}")
            data.joint(name).qpos[:] = math.radians(angle)
    mj.mj_forward(model, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--bag", type=Path)
    source.add_argument("--arm-log", type=Path, help="arm.npz from a chair run directory")
    parser.add_argument("--offset-s", type=float, default=0.)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fridge-door-deg", type=float, default=0.)
    args = parser.parse_args()
    if args.offset_s < 0 or not math.isfinite(args.offset_s):
        parser.error("--offset-s must be finite and nonnegative")
    out = (from_bag(args.bag, offset_s=args.offset_s) if args.bag
           else from_arm_log(args.arm_log, offset_s=args.offset_s))
    out["door_deg"]["fridge_hinge"] = args.fridge_door_deg
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
