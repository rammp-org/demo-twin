"""Record the action result and independent physical measurements for each CLOSE3 case."""

import argparse
import csv
import json
from pathlib import Path
import re

import numpy as np


CASE_COLUMNS = ("case", "depth_cm", "dx_cm", "dy_cm", "yaw_deg", "angle_deg")
ALLOWED_CONTACTS = {
    f"2f85_{side}_{part} / door_slab"
    for side in ("left", "right")
    for part in ("coupler", "follower", "pad1", "pad2")
}


def measurements(case_dir, commit=None):
    metrics = case_dir / "metrics.json"
    pointer = case_dir / "run.path"
    if not metrics.is_file() or not pointer.is_file() or metrics.stat().st_mtime_ns < pointer.stat().st_mtime_ns:
        return {"after": "not-run", "reason": "no completed plant run"}
    result = json.loads(metrics.read_text())
    run = Path(pointer.read_text().strip())
    if commit is not None and (run / "capability-commit").read_text().strip() != commit:
        return {"after": "not-run", "reason": "the available plant run used a different build"}
    logs = (run / "fridge.log").read_text()
    result_code = result["action"].get("error_code")
    if result["action"]["ros_status"] == 4:
        status = "verified"
    elif result_code == "close_unverified":
        status = "unverified"
    else:
        status = "stopped" if "one trajectory" in logs else "refused"
    angles = result["last_two_seconds_deg"]
    failures = re.findall(r"close failed: (.*)|STOPPED \(([^)]*)\)", logs)
    failure = "" if status == "verified" or not failures else next(x for x in failures[-1] if x)
    with np.load(run / "hand.npz") as hand, np.load(run / "trace.npz") as plant:
        force = np.linalg.norm(hand["contact_n"], axis=1)
        samples = plant["trace"]
        near_stop = np.abs(samples[:, 32]) <= .25
        peak = float(force.max())
        stop_peak = float(force[near_stop].max()) if near_stop.any() else None
        stop_arrival_peak = None
        if near_stop.any():
            first = samples[np.argmax(near_stop), 0]
            arriving = near_stop & (samples[:, 0] <= first + .5)
            stop_arrival_peak = float(force[arriving].max())
    contacts = result["arm_contacts"]
    return {
        "after": status,
        "reason": failure or result_code or "",
        "seated": max(abs(float(a)) for a in angles) <= .25,
        "home": result["home_max_error_deg"] < 1.,
        "unexpected_contact": bool(set(contacts) - ALLOWED_CONTACTS),
        "final_angle_deg": float(result["final_angle_deg"]),
        "peak_force_n": peak,
        "peak_within_quarter_deg_n": stop_peak,
        "peak_at_first_stop_arrival_n": stop_arrival_peak,
        "contacts": ", ".join(contacts),
        "run": run.name,
    }


def compare(cases, baseline, output, commit=None):
    with baseline.open(newline="") as source:
        previous = list(csv.DictReader(source))
    if len({row["case"] for row in previous}) != 243 or len(previous) != 243:
        raise ValueError("expected the 243 distinct CLOSE2 comparison rows")
    rows = []
    for row in previous:
        rows.append({
            **{field: row[field] for field in CASE_COLUMNS},
            "close2": row["fixed"],
            **measurements(cases / f"close3-grid-{row['case']}", commit),
        })
    fields = (*CASE_COLUMNS, "close2", "after", "reason", "seated", "home", "unexpected_contact",
              "final_angle_deg", "peak_force_n", "peak_within_quarter_deg_n",
              "peak_at_first_stop_arrival_n", "contacts", "run")
    with output.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--commit")
    args = parser.parse_args()
    compare(args.cases, args.baseline, args.output, args.commit)
