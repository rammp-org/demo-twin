"""Summarize a complete powered sweep and emit every case as CSV."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path


def outcome(metrics):
    if metrics is None:
        return "missing"
    action = metrics["action"]
    if not action or action["ros_status"] != 4 or action["result_status"] != 0:
        return "action failed"
    if any(not pair.endswith(" / door_slab") for pair in metrics["arm_contacts"]):
        return "unexpected contact"
    if max(map(abs, metrics["last_two_seconds_deg"])) > 0.25:
        return "door ajar"
    if metrics["home_max_error_deg"] > 1.0:
        return "arm away from home"
    return "pass"


def summarize(cases, out):
    groups = defaultdict(Counter)
    rows = []
    matrix = (cases / "matrix.txt").read_text().splitlines()
    for key in matrix:
        case = cases / key
        geometry = json.loads((case / "case.json").read_text())
        path = case / "metrics.json"
        metrics = json.loads(path.read_text()) if path.exists() else None
        result = outcome(metrics)
        groups[geometry["depth_cm"], geometry["angle_deg"]][result] += 1
        row = {"case": key, **geometry, "outcome": result}
        for key in ("wall_s", "planned_motion_s", "final_angle_deg", "home_max_error_deg"):
            row[key] = metrics.get(key) if metrics else None
        row["arm_contacts"] = ", ".join(metrics["arm_contacts"]) if metrics else ""
        row["planner_calls"] = json.dumps(metrics["planner_calls"], sort_keys=True) if metrics else ""
        row["run"] = (case / "run.path").read_text().strip() if (case / "run.path").exists() else ""
        rows.append(row)
    with out.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("| Setback (cm) | Start angle (deg) | Total | Passed | Other outcomes |")
    print("| ---: | ---: | ---: | ---: | --- |")
    for (depth, angle), counts in sorted(groups.items()):
        details = ", ".join(f"{n} {result}" for result, n in counts.items() if result != "pass") or "—"
        print(f"| {depth} | {angle} | {sum(counts.values())} | {counts['pass']} | {details} |")
    return any(counts["missing"] for counts in groups.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raise SystemExit(summarize(args.cases, args.out))
