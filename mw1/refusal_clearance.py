"""Replay exact rejected cuRobo joint states against physical twin colliders."""

import argparse
import ast
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from geometry import Jaw, clearances, collider_groups


def replay(path, angle, findings, knuckle):
    model = mj.MjModel.from_xml_path(str(path))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    jaw = Jaw(model)
    jaw.apply(data, knuckle)
    joints = [model.joint(f"joint_{n}").qposadr[0] for n in range(1, 8)]
    data.qpos[model.joint("microwave_hinge").qposadr[0]] = np.radians(angle)
    groups = collider_groups(model)
    for record in findings:
        data.qpos[joints] = record["joint_rad"]
        record["physical_mm"] = clearances(model, data, groups)
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("rejected", type=Path, help="planner log with MW1 blend infeasible diagnostics")
    parser.add_argument("angle", type=float, help="scheduled door angle of the rejected segment")
    parser.add_argument("--knuckle-rad", type=float, default=.75)
    args = parser.parse_args()
    prefix = "MW1 blend infeasible "
    findings = next(ast.literal_eval(line[len(prefix):]) for line in args.rejected.read_text().splitlines()
                    if line.startswith(prefix))
    print(json.dumps(replay(args.model, args.angle, findings, args.knuckle_rad), indent=2))
