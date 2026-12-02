"""Replay measured chair arm joints and jaw commands with free jaw and door physics.

The measured arm motion is an input. This isolates contact behavior from planner
and impedance differences. It cannot verify a full action or closed-loop tracking.
"""
import argparse
import json
from pathlib import Path

import mujoco as mj
import numpy as np


def grip_events(record, times, actual):
    previous = actual[0]
    for event in record["events"]:
        if event["kind"] != "gripper":
            continue
        target, end = event["cmd"], event["t"]
        direction = np.sign(target - previous)
        movement = (times >= end - 0.95) & (times <= end)
        movement &= direction * (actual - previous) > 0.008
        onset = times[np.flatnonzero(movement)[0]] if movement.any() else end
        yield onset, target, event["force"] if event["force"] is not None else 0.5
        previous = event["measured"]


def replay(model_path, chair_run):
    record = json.loads((chair_run / "run.json").read_text())
    measured = np.load(chair_run / "arm.npz")
    times = measured["t"]
    q_record = np.unwrap(measured["joints"], axis=0)
    commands = iter(grip_events(record, times, measured["gripper"]))
    next_command = next(commands, None)
    if next_command is None:
        raise ValueError(f"No recorded gripper commands in {chair_run}")

    profile = json.loads(model_path.with_suffix(".json").read_text())
    dynamics = profile["door_dynamics"]["driver"]
    speeds = {float(speed): spec for speed, spec in dynamics["speed_cases"].items()}
    case = speeds[min(speeds, key=lambda speed: abs(speed - record["args"]["speed"]))]
    model = mj.MjModel.from_xml_path(str(model_path))
    data = mj.MjData(model)
    # Match the production driver adapter, which overrides the viewer timestep.
    model.opt.timestep = dt = 0.001
    arm = [model.joint(f"joint_{i}") for i in range(1, 8)]
    position_ids = [joint.qposadr[0] for joint in arm]
    velocity_ids = [joint.dofadr[0] for joint in arm]
    hinge = model.joint("fridge_hinge")
    hinge_q, hinge_v = hinge.qposadr[0], hinge.dofadr[0]
    model.dof_frictionloss[hinge_v] = case["coulomb_nm"]
    model.dof_damping[hinge_v] = 0
    finger = model.actuator("2f85_fingers_actuator").id
    model.actuator_ctrlrange[finger, 1] = 400
    tendon = model.tendon("2f85_split").id
    pads = {model.geom(f"2f85_{side}_pad{i}").id for side in ("left", "right") for i in (1, 2)}
    bar = {i for i in range(model.ngeom) if model.geom(i).name.startswith("handle_bar_")}
    for geom in pads | bar:
        model.geom_friction[geom, 0] = dynamics["pad_mu"]

    start = max(times[0], next_command[0] - 1.)
    t = np.arange(start, times[-1], dt)
    reference = np.column_stack([np.interp(t, times, q) for q in q_record.T])
    velocity = np.gradient(reference, dt, axis=0)
    trajectory = []
    target = demand = 0.
    force = .5
    closure = 0.
    wrench = np.zeros(6)
    for stamp, q, v in zip(t, reference, velocity, strict=True):
        while next_command is not None and stamp >= next_command[0]:
            _, target, force = next_command
            next_command = next(commands, None)
        data.qpos[position_ids] = q
        data.qvel[velocity_ids] = v
        angle = np.degrees(data.qpos[hinge_q])
        peak, end = case["seal_peak_deg"], case["seal_zero_deg"]
        data.qfrc_applied[hinge_v] = -case["seal_peak_nm"] * max(0., min(angle / peak, (end - angle) / (end - peak)))
        # Two fingers at 85 mm/s for a full 85 mm stroke at speed 0.5.
        increment = 510 * dt
        demand += np.clip(target * 255 - demand, -increment, increment)
        moment_arm = np.interp(closure, [.53, .70, .82], [.110, .110, .127])
        cap = (20 + 215 * force) * moment_arm
        model.actuator_forcerange[finger] = [-cap, cap]
        boost = cap / model.actuator_gainprm[finger, 0] if target == 1 and demand == 255 and closure < .95 else 0.
        data.ctrl[finger] = demand + boost
        mj.mj_step(model, data)
        closure = float(np.clip(data.ten_length[tendon] / .8, 0., 1.))
        pad_bar_force = 0.
        for i, contact in enumerate(data.contact):
            a, b = contact.geom
            if (a in pads and b in bar) or (b in pads and a in bar):
                mj.mj_contactForce(model, data, i, wrench)
                pad_bar_force += wrench[0]
        trajectory.append((stamp, angle, closure, target, force, pad_bar_force))
    return np.array(trajectory), times, measured["gripper"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("chair_run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    trace, chair_time, chair_closure = replay(args.model, args.chair_run)
    np.savez_compressed(args.output, trace=trace, chair_time=chair_time, chair_closure=chair_closure,
                        columns=["time_s", "door_deg", "closure", "jaw_target", "force_command", "pad_bar_normal_n"])


if __name__ == "__main__":
    main()
