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


def measurements(case_dir):
    metrics = case_dir / "metrics.json"
    if not metrics.is_file():
        return {"after": "not-run", "reason": "no completed plant run"}
    result = json.loads(metrics.read_text())
    run = Path((case_dir / "run.path").read_text().strip())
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
    with np.load(run / "hand.npz") as trace:
        peak = float(np.linalg.norm(trace["contact_n"], axis=1).max())
    contacts = result["arm_contacts"]
    return {
        "after": status,
        "reason": failure or result_code or "",
        "seated": max(abs(float(a)) for a in angles) <= .25,
        "home": result["home_max_error_deg"] < 1.,
        "unexpected_contact": bool(set(contacts) - ALLOWED_CONTACTS),
        "final_angle_deg": float(result["final_angle_deg"]),
        "peak_force_n": peak,
        "contacts": ", ".join(contacts),
        "run": run.name,
    }


def compare(cases, baseline, output):
    with baseline.open(newline="") as source:
        previous = list(csv.DictReader(source))
    if len({row["case"] for row in previous}) != 243 or len(previous) != 243:
        raise ValueError("expected the 243 distinct CLOSE2 comparison rows")
    rows = []
    for row in previous:
        rows.append({
            **{field: row[field] for field in CASE_COLUMNS},
            "close2": row["fixed"],
            **measurements(cases / f"close3-grid-{row['case']}"),
        })
    fields = (*CASE_COLUMNS, "close2", "after", "reason", "seated", "home", "unexpected_contact",
              "final_angle_deg", "peak_force_n", "contacts", "run")
    with output.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compare(args.cases, args.baseline, args.output)
