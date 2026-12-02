"""Summarize a complete powered sweep and emit every case as CSV."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path


def flags(metrics):
    return (
        max(map(abs, metrics["last_two_seconds_deg"])) <= 0.25,
        metrics["home_max_error_deg"] <= 1.0,
        any(not pair.endswith(" / door_slab") for pair in metrics["arm_contacts"]),
    )


def outcome(metrics, seated=False, home=False, contacts=False):
    if metrics is None:
        return "missing"
    action = metrics["action"]
    if not action or action["ros_status"] != 4 or action["result_status"] != 0:
        return "action failed"
    if contacts:
        return "unexpected contact"
    if not seated:
        return "door ajar"
    if not home:
        return "arm away from home"
    return "pass"


def summarize(cases, out):
    groups = defaultdict(Counter)
    measurements = defaultdict(Counter)
    rows = []
    matrix = (cases / "matrix.txt").read_text().splitlines()
    for key in matrix:
        case = cases / key
        geometry = json.loads((case / "case.json").read_text())
        path = case / "metrics.json"
        metrics = json.loads(path.read_text()) if path.exists() else None
        group = geometry["depth_cm"], geometry["angle_deg"]
        seated, home, contacts = flags(metrics) if metrics else (None, None, None)
        result = outcome(metrics, seated, home, contacts)
        groups[group][result] += 1
        if metrics:
            measurements[group].update(seated=int(seated), home=int(home), contacts=int(contacts))
        row = dict(case=key, **geometry, outcome=result, seated=seated, home=home, unexpected_contact=contacts)
        for key in ("wall_s", "planned_motion_s", "final_angle_deg", "home_max_error_deg"):
            row[key] = metrics.get(key) if metrics else None
        row["arm_contacts"] = ", ".join(metrics["arm_contacts"]) if metrics else ""
        row["planner_calls"] = json.dumps(metrics["planner_calls"], sort_keys=True) if metrics else ""
        row["error_code"] = (metrics["action"] or {}).get("error_code") if metrics else None
        row["run"] = (case / "run.path").read_text().strip() if (case / "run.path").exists() else ""
        rows.append(row)
    with out.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("| Setback (cm) | Start angle (deg) | Cases | Seated | Home | Unexpected contact | Passed | Other outcomes |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    for (depth, angle), counts in sorted(groups.items()):
        details = ", ".join(f"{n} {result}" for result, n in counts.items() if result != "pass") or "—"
        seen = measurements[depth, angle]
        print(f"| {depth} | {angle} | {sum(counts.values())} | {seen['seated']} | {seen['home']} | "
              f"{seen['contacts']} | {counts['pass']} | {details} |")
    return any(counts["missing"] for counts in groups.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    raise SystemExit(summarize(args.cases, args.out))
