"""Collect MW3's completed cases from the private Muk run directory."""

import argparse
import json
from pathlib import Path
import re

import mujoco
import numpy as np
import yaml


SWING_CLEARANCE = re.compile(r"verified swing face clearance ≥ ([\d.]+) mm")
AFTER_PULL_CLOSURE = re.compile(r"hook finger closure: [\d.]+ at grasp, ([\d.]+) after pull")
TOOL_ANGLE = re.compile(r"hook angle from the tool and bar geometry: ([\d.]+)°")


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() and path.stat().st_size else None


def collect(root, pattern):
    cases = {}
    for case in sorted((root / "cases").glob(pattern)):
        result = read_json(case / "result.json")
        if not result or "ros_status" not in result:
            continue
        run = Path((case / "run.path").read_text().strip())
        profile = yaml.safe_load((case / "params.yaml").read_text())
        obs = read_json(case / "observation.json")
        log = (run / "fridge.log").read_text()
        gate = [float(match) for match in SWING_CLEARANCE.findall(log)]
        angles = TOOL_ANGLE.findall(log)
        checked = read_json(case / "checked.json")
        powered_mesh = read_json(case / "mesh.json")
        margins = {}
        hinge_near_release = None
        if powered_mesh:
            model = mujoco.MjModel.from_xml_path((run / "model.path").read_text().strip())
            with np.load(run / "trace.npz") as data:
                closure_match = AFTER_PULL_CLOSURE.findall(log)
                if angles and closure_match and result["ros_status"] == 4:
                    trace = data["trace"]
                    held = np.flatnonzero(trace[:, 33] >= float(closure_match[-1]) - .002)
                    if held.size:
                        hinge_near_release = float(trace[held[-1], 32])
                for joint in (2, 4, 6):
                    dof = model.joint(f"joint_{joint}")
                    q = data["qpos"][:, dof.qposadr[0]]
                    margins[f"J{joint}"] = float(np.degrees(np.minimum(q - dof.range[0], dof.range[1] - q).min()))
        cases[case.name] = dict(
            park_arm_mount_m=obs["handle_arm_mount"],
            target_deg=profile["open_hook_target_deg"],
            lag_deg=profile["open_hook_lags_deg"],
            depth_m=profile["open_grasp_deeper_m"],
            grasp_offset_m=.035,
            speed=.3,
            run_path=str(run),
            result=result,
            checked_preflight=bool(checked),
            checked=checked,
            swing_gate_mm=min(gate) if gate else None,
            release_tool_angle_deg=float(angles[-1]) if angles else None,
            hinge_near_release_deg=hinge_near_release,
            powered=powered_mesh,
            powered_joint_margins_deg=margins,
        )
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("pattern")
    args = parser.parse_args()
    print(json.dumps(collect(args.root, args.pattern), indent=2))
