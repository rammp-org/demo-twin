"""Align the archived after-motion plan to the executed joint samples."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar


def tracking(run):
    metadata = json.loads((run / "run.json").read_text())
    release = next(event["t"] for event in metadata["events"]
                   if event["kind"] == "gripper" and event["cmd"] == 0)
    with np.load(run / "arm.npz") as arm:
        t, q, effort = (arm[key].astype(float) for key in ("t", "joints", "effort"))
    with np.load(run / "stage_plan.npz") as plan:
        target_t = plan["after_motion_t"]
        target = np.unwrap(plan["after_motion_q"], axis=0)

    def error(start):
        clock = t - start
        planned = np.column_stack([np.interp(clock, target_t, column) for column in target.T])
        return np.rad2deg(np.angle(np.exp(1j * (q - planned))))

    def cost(start):
        # The early moving segment precedes the cabinet on both routes.
        mask = (t > start + 1) & (t < start + 15)
        return np.median(np.linalg.norm(error(start)[mask], axis=1))

    candidates = np.arange(release, min(release + 36, t[-1] - 15), .1)
    best = min(candidates, key=cost)
    start = minimize_scalar(cost, bounds=(best - .15, best + .15), method="bounded").x
    return dict(release=release, start=start, baseline_median_l2_deg=cost(start)), t, error(start), effort


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--window", type=float, nargs=2, required=True)
    args = parser.parse_args()
    model, t, errors, torque = tracking(args.run)
    print(json.dumps(model))
    print("time_s  tracking_error_deg_J1_to_J7   torque_Nm_J1_to_J7")
    for sample in np.arange(*args.window, .125):
        i = np.abs(t - sample).argmin()
        print(f"{t[i]:7.3f}", *[np.array2string(row[i], precision=2) for row in (errors, torque)])
