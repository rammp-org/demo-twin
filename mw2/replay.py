"""Replay the production hook's checked joint trajectories against the twin meshes."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mw1"))
from geometry import Jaw, clearances, collider_groups, mj


def replay(run):
    plan = json.loads((run / "checked-hook.json").read_text())
    model_path = Path((run / "model.path").read_text().strip())
    model = mj.MjModel.from_xml_path(str(model_path))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    joints = [model.joint(f"joint_{j}").qposadr[0] for j in range(1, 8)]
    hinge = model.joint("microwave_hinge")
    hinge_id = hinge.qposadr[0]
    tool = model.site("arm_tool_frame").id
    jaw = Jaw(model)
    groups = collider_groups(model)
    q_limits = np.array([model.joint(f"joint_{j}").range for j in (2, 4, 6)])
    tf = np.asarray(json.loads((run / "kitchen.json").read_text())["world_T_arm_mount"])
    door = plan["door"]
    held_in_tool = np.asarray(door["hold_in_tool"])
    vec = np.asarray(door["closed_hold_pos"])[:2] - np.asarray(door["hinge"])[:2]
    stage_stats = {}
    angle = 0.
    elapsed = 0.
    first = None
    initial = np.asarray(plan["stages"]["approach"]["q"][0])
    stages = dict(plan["stages"])
    for phase, jaw_phase in (("approach", "grasp"), ("firm", "regrasp"), ("light", "release")):
        endpoint = stages[phase]["q"][-1]
        stages[jaw_phase] = dict(q=[endpoint] * 21, t=np.linspace(0., 1., 21))
    order = ("approach", "grasp", "firm", "regrasp", "light", "release", "withdraw", "home")
    for phase in order:
        stage = stages[phase]
        swing = phase in {"firm", "light"}
        checks = {}
        margin = np.inf
        t, path = np.asarray(stage["t"]), np.asarray(stage["q"])
        for stamp, q in zip(t, path, strict=True):
            if first is None and np.max(np.abs(q - initial)) > np.radians(.1):
                first = elapsed + stamp
            data.qpos[joints] = q
            mj.mj_kinematics(model, data)
            if swing:
                held = data.site_xpos[tool] + data.site_xmat[tool].reshape(3, 3) @ held_in_tool
                local = (held - tf[:3, 3]) @ tf[:3, :3]
                lever = local[:2] - np.asarray(door["hinge"])[:2]
                angle = door["open_sign"] * np.degrees(np.arctan2(vec[0] * lever[1] - vec[1] * lever[0], vec @ lever))
            data.qpos[hinge_id] = np.radians(angle)
            if swing:
                knuckle = .75
            elif phase == "grasp":
                knuckle = .75 * stamp
            elif phase == "regrasp":
                knuckle = .75 - .04 * (1. - abs(2 * stamp - 1))
            elif phase == "release":
                knuckle = .75 * (1. - stamp)
            else:
                knuckle = 0.
            jaw.apply(data, knuckle)
            parts = clearances(model, data, groups)
            # The hand-only face measurement is useful for the bar fit; the
            # entire arm must also be clear of the face.
            arm_parts = clearances(model, data, dict(groups, fingers=groups["arm"]))
            parts["arm_face"] = arm_parts["face"]
            checks = {key: min(value, checks.get(key, np.inf)) for key, value in parts.items()}
            bounded = q[[1, 3, 5]]
            margin = min(margin, np.degrees(np.min(np.minimum(bounded - q_limits[:, 0], q_limits[:, 1] - bounded))))
        elapsed += t[-1]
        stage_stats[phase] = dict(samples=len(t), clearance_mm=checks, joint_margin_deg=float(margin),
                                  end_door_deg=float(angle), duration_s=float(t[-1]))

    minima = {key: min(s["clearance_mm"][key] for s in stage_stats.values()) for key in checks}
    return dict(target_deg=plan["target_deg"], final_door_deg=float(angle), first_replay_motion_s=float(first),
                clearance_mm=minima, joint_margin_deg=min(s["joint_margin_deg"] for s in stage_stats.values()),
                stages=stage_stats, penetration=any(x <= 0 for x in minima.values()))


def powered_trace(run):
    """Measure the moving meshes on the driven sim's saved joint and hinge state."""
    model = mj.MjModel.from_xml_path((run / "model.path").read_text().strip())
    data = mj.MjData(model)
    groups = collider_groups(model)
    arm_face = dict(groups, fingers=groups["arm"])
    ids = [model.joint(f"joint_{j}").qposadr[0] for j in range(1, 8)]
    bounded = [1, 3, 5]
    q_limits = np.array([model.joint(f"joint_{j}").range for j in (2, 4, 6)])
    with np.load(run / "trace.npz") as trace:
        samples = trace["qpos"]
        log = trace["trace"]
    # Cyclic traces are 1 kHz. Check meshes every 5 ms as well as the final
    # sample. Existing MW1 contact evidence also samples every fifth state.
    indices = np.unique(np.r_[np.arange(0, len(samples), 5), len(samples) - 1])
    minima = {}
    for i in indices:
        data.qpos[:] = samples[i]
        clearance = clearances(model, data, groups)
        clearance["arm_face"] = clearances(model, data, arm_face)["face"]
        minima = {name: min(value, minima.get(name, np.inf)) for name, value in clearance.items()}
    q = samples[:, ids]
    joint_margin = np.minimum(q[:, bounded] - q_limits[:, 0], q_limits[:, 1] - q[:, bounded])
    params = yaml.safe_load((run / "microwave-params.yaml").read_text())
    home_error = (q[-1] - params["open_hook_home_joints"] + np.pi) % (2 * np.pi) - np.pi
    return dict(samples=len(indices), clearance_mm=minima, peak_door_deg=float(log[:, 32].max()),
                final_door_deg=float(log[-1, 32]), home_max_error_deg=float(np.degrees(np.max(abs(home_error)))),
                joint_margin_deg=float(np.degrees(joint_margin.min())),
                penetration=any(x <= 0 for x in minima.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--powered", action="store_true")
    args = parser.parse_args()
    measure = powered_trace if args.powered else replay
    print(json.dumps(measure(args.run), indent=2))
