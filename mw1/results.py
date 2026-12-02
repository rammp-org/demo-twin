"""Summarize the action result and sampled physical microwave contacts."""

import argparse
from collections import Counter
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from geometry import collider_groups


def summarize(run):
    result_file = run / "goal-result.json"
    result = json.loads(result_file.read_text()) if result_file.exists() else {}
    if result.get("payload_json"):
        payload = json.loads(result.pop("payload_json"))
        timing = payload.get("timing", {})
        for span in timing.get("spans", []):
            if span["name"].endswith("/arm_motion:approach"):
                result["first_motion_command_s"] = span["start_s"] - timing["start_s"]
                break
        for span in timing.get("spans", []):
            if span["name"] == "open_task/final_preflight":
                result["goal_to_preflight_end_s"] = span["end_s"] - timing["start_s"]
                break
        logs = list(run.glob("data/runs/*/arm.npz"))
        log_begin = next((span for span in timing.get("spans", [])
                          if span["name"] == "debug_log_setup/debug_log_write"), None)
        if len(logs) == 1 and log_begin is not None:
            with np.load(logs[0]) as arm:
                stamps, joints = arm["t"], arm["joints"]
            if len(joints):
                delta = (joints - joints[0] + np.pi) % (2 * np.pi) - np.pi
                moved = np.flatnonzero(np.max(abs(delta), axis=1) >= np.radians(.1))
                if moved.size:
                    result["first_joint_motion_s"] = float(
                        log_begin["start_s"] - timing["start_s"] + stamps[moved[0]]
                    )
        for key in ("route", "final_angle_deg", "holding_handle"):
            if key in payload:
                result[key] = payload[key]
    for filename in ("fridge.log", "microwave.log"):
        capability_log = run / filename
        if capability_log.exists():
            result["stages"] = [
                line.split("]: ", 1)[-1] for line in capability_log.read_text().splitlines()
                if any(k in line for k in (
                    "declined:", "failed:", "refused", "squeeze", "hook finger closure",
                    "firm ->", "holding the handle", "OPEN OK", "OPEN STOPPED", "planning:",
                    "BACK OFF", "PRESET", "Stopped short", "stopped part way",
                ))
            ]
    planner_log = run / "planner.log"
    if planner_log.exists():
        result["requests"] = dict(Counter(
            line.split("Planner RPC ", 1)[1].strip()
            for line in planner_log.read_text().splitlines() if "Planner RPC " in line
        ))
    trace_file = run / "trace.npz"
    if not trace_file.exists():
        return result
    trace = np.load(trace_file)
    if not len(trace["trace"]):
        return result
    log, poses = trace["trace"], trace["qpos"]
    result.update(final_door_deg=float(log[-1, 32]), peak_door_deg=float(log[:, 32].max()),
                  cyclic_wall_s=float(log[-1, 1] - log[0, 1]))
    closure = log[:, 33]
    result["gripper_open_to_closed"] = dict(
        start=float(closure[0]), minimum=float(closure.min()),
        maximum=float(closure.max()), final=float(closure[-1]),
    )
    held = closure > .2
    result["closed_gripper_range"] = [float(v(log[held, 33])) for v in (np.min, np.max)] if held.any() else None
    result["closure_by_angle"] = {
        str(i): float(log[np.flatnonzero(log[:, 32] >= i)[0], 33])
        for i in (1, 5, 8, 20, 40, 60, 80, 90, 94) if log[:, 32].max() >= i
    }
    model = mj.MjModel.from_xml_path((run / "model.path").read_text().strip())
    data = mj.MjData(model)
    groups = {k: set(v) for k, v in collider_groups(model).items()}
    door = model.body("microwave_door").id
    door_geoms = set(np.flatnonzero(model.geom_bodyid == door))
    handle = door_geoms - groups["face"]
    events = {}
    for row, pose in zip(log[::5], poses[::5], strict=True):
        data.qpos[:] = pose
        mj.mj_fwdPosition(model, data)
        for contact in data.contact:
            pair = set(contact.geom)
            if contact.dist > 0:
                continue
            if pair & groups["arm"]:
                group = next((k for k in ("counter", "countercase", "fridgecase", "face", "shell", "chair")
                              if pair & groups[k]), None)
                if pair & handle:
                    group = "handle"
            elif pair & door_geoms and pair & groups["shell"]:
                group = "internal_shell"
            else:
                group = None
            if group is None:
                continue
            event = events.setdefault(group, dict(
                count=0, first_s=float(row[1] - log[0, 1]), door_deg=float(row[32]),
                geoms=[model.geom(int(i)).name or model.body(model.geom_bodyid[i]).name for i in pair],
                deepest_mm=0.,
            ))
            event["count"] += 1
            event["deepest_mm"] = min(event["deepest_mm"], 1000 * contact.dist)
    result["contacts_every_5_cycles"] = events
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.run), indent=2))
