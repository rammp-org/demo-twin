"""Summarize planner evidence and measure dry or powered routes in the physical bays."""

import argparse
import json
from pathlib import Path
import re

from clearance import route_metrics
from summarize import summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("nominal", type=Path, nargs="?")
    parser.add_argument("aligned", type=Path, nargs="?")
    parser.add_argument("--powered", action="store_true", help="measure executed plans in each run's physical plant")
    parser.add_argument("--glob", dest="pattern", help="select goal logs by filename")
    args = parser.parse_args()
    if not args.powered and (args.nominal is None or args.aligned is None):
        parser.error("dry plans require both physical models")
    pattern = args.pattern or ("power*.goal" if args.powered else "dry*.goal")
    for goal_log in sorted(args.evidence.glob(pattern)):
        log = goal_log.read_text()
        found = re.search(r"Stack ready .*? Open (\S+)/action\.log", log)
        if not found:
            continue
        run = Path(found.group(1))
        if not (run / "goal-result.json").exists():
            continue
        record = summarize(run)
        record["run"] = run.name
        if args.powered:
            result_hinge = re.search(r"MuJoCo door at result: (-?\d+\.\d+)°", log)
            if result_hinge:
                record["door_at_result_deg"] = float(result_hinge.group(1))
            model = Path((run / "model.path").read_text().strip())
            record["physical"] = route_metrics(model, run / "trace.npz", False)
        elif record["outcome"] == 4:
            paths = sorted(run.glob("data/runs/*/stage_plan.npz"))
            if paths:
                record["nominal"] = route_metrics(args.nominal, paths[-1], True)
                record["aligned"] = route_metrics(args.aligned, paths[-1], True)
        (args.evidence / f"{goal_log.stem}.metrics.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
