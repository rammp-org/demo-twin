"""Compare the fixed build to every row of the CLOSE1 baseline sweep."""

import argparse
import csv
import json
from pathlib import Path
import re

import numpy as np


def compare(cases, baseline, output):
    with baseline.open(newline="") as source:
        old = list(csv.DictReader(source))
    if len(old) != 243 or len({row["case"] for row in old}) != 243:
        raise ValueError("expected all 243 distinct baseline rows")
    seen = []
    for previous in old:
        metrics_path = cases / ("close2-grid-" + previous["case"]) / "metrics.json"
        measured = json.loads(metrics_path.read_text())
        run = Path((metrics_path.parent / "run.path").read_text().strip())
        logs = (run / "fridge.log").read_text()
        failure = re.findall("close failed: (.*)", logs)
        with np.load(run / "hand.npz") as hand:
            peak_n = float(np.linalg.norm(hand["contact_n"], axis=1).max())
        did_move = bool(re.search(r"outside the open door: 1 leg\(s\)", logs))
        last_angle = measured["last_two_seconds_deg"]
        seated = max(abs(last_angle[0]), abs(last_angle[1])) <= .25
        home = measured["home_max_error_deg"] < 1.
        joint_contact = {
            f"2f85_{side}_{part} / door_slab"
            for side in ("left", "right")
            for part in ("coupler", "follower", "pad1", "pad2")
        }
        unexpected = any(pair not in joint_contact for pair in measured["arm_contacts"])
        action = measured.get("action") or {}
        ok = action.get("ros_status") == 4 and action.get("result_status") == 0
        seen.append({
            **{k: previous[k] for k in ("case", "depth_cm", "dx_cm", "dy_cm", "yaw_deg", "angle_deg")},
            "previous": previous["outcome"],
            "previous_contacts": previous["arm_contacts"],
            "fixed": "verified" if ok else "stopped_or_unverified" if did_move else "refused",
            "reason": failure[-1] if failure else action.get("error_code") or "",
            "seated": seated,
            "home": home,
            "unexpected_contact": unexpected,
            "passed": ok and seated and home and not unexpected,
            "angle_end_deg": measured["final_angle_deg"],
            "contacts": ", ".join(measured["arm_contacts"]),
            "peak_hand_force_n": peak_n,
            "run": str(run),
        })
    with output.open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(seen[0]))
        writer.writeheader()
        writer.writerows(seen)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compare(args.cases, args.baseline, args.output)
