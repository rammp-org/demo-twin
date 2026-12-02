"""Measure a close from the cyclic plant trace and planner RPC log."""

import argparse
from collections import Counter
import json
import re
from pathlib import Path

import mujoco as mj
import numpy as np

HOME = np.array([0.4711, -2.0048, 3.1208, -2.1846, 0.0614, -1.1793, 1.2785])


def measure(run):
    model = mj.MjModel.from_xml_path((run / "model.path").read_text().strip())
    data = mj.MjData(model)
    mount = model.body("arm_mount").id
    arm_bodies = {mount}
    for i in range(mount + 1, model.nbody):
        if model.body_parentid[i] in arm_bodies:
            arm_bodies.add(i)
    arm_geoms = {i for i, body in enumerate(model.geom_bodyid) if body in arm_bodies}
    with np.load(run / "trace.npz") as log:
        trace = log["trace"]
        pairs = {}
        for row, pose in zip(trace, log["qpos"], strict=True):
            data.qpos[:] = pose
            mj.mj_fwdPosition(model, data)
            for contact in data.contact:
                a, b = map(int, contact.geom)
                if a not in arm_geoms and b in arm_geoms:
                    a, b = b, a
                if a not in arm_geoms or contact.dist > 0:
                    continue
                if b in arm_geoms:
                    continue
                pair = (model.geom(a).name or model.body(model.geom_bodyid[a]).name,
                        model.geom(b).name or model.body(model.geom_bodyid[b]).name)
                stats = pairs.setdefault(pair, dict(first_s=float(row[1]), last_s=0, depth_mm=0))
                stats["last_s"] = float(row[1])
                stats["depth_mm"] = max(stats["depth_mm"], -1000 * float(contact.dist))
    calls = Counter(line.split()[-1] for line in (run / "planner.log").read_text().splitlines()
                    if line.startswith("Planner RPC "))
    home = np.degrees(np.abs((trace[-1, 4:11] - HOME + np.pi) % (2 * np.pi) - np.pi))
    result = run / "goal-result.json"
    last = trace[trace[:, 1] >= trace[-1, 1] - 2.0, 32]
    wall_path = run / "wall-s"
    planned = re.search(r"(\d+\.\d+) s planned motion", (run / "fridge.log").read_text())
    return dict(
        wall_s=float(wall_path.read_text()) if wall_path.exists() else None,
        planned_motion_s=float(planned.group(1)) if planned else None,
        action=json.loads(result.read_text()) if result.exists() else None,
        planner_calls=calls,
        trace_samples=len(trace),
        initial_angle_deg=float(trace[0, 32]),
        final_angle_deg=float(trace[-1, 32]),
        minimum_angle_deg=float(trace[:, 32].min()),
        last_two_seconds_deg=[float(last.min()), float(last.max())],
        home_max_error_deg=float(home.max()),
        arm_contacts={" / ".join(pair): stats for pair, stats in pairs.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(measure(parser.parse_args().run), indent=2))
