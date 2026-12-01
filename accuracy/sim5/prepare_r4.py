"""Stage the evening December 1 park from its read-only R4 run archive."""

import argparse
import json
import math
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run = json.loads((args.run / "run.json").read_text())
    console = (args.run / "console.log").read_text()
    mean = re.search(r"handle \(mean\) \[([^\]]+)\]", console)
    normal = re.search(r"door normal \[([^\]]+)\] -> yaw", console)
    nx, ny, _ = map(float, normal[1].split())
    inward_yaw = math.degrees(math.atan2(-ny, -nx))
    observation = dict(handle_arm_mount=list(map(float, mean[1].split())), inward_yaw_deg=inward_yaw)
    start = next(event["arm"]["joints_deg"] for event in run["events"] if event["kind"] == "start")
    case = dict(start_joints_deg=start, speed=run["args"]["speed"], inferred_grasp_param="front",
                proven_seed=[
                    dict(grasp="front", pitch=25, lag=0, standoff=0.08, flip=False,
                         source="arm", when="2026-12-01"),
                    dict(grasp="front", pitch=30, lag=0, standoff=0.12, flip=False,
                         source="plan", when="2026-12-01"),
                ],
                source="20261201_234423_open", open_push_first=[0.25, 0.0, 1.0],
                open_release_replan="same")
    args.output.mkdir(parents=True, exist_ok=True)
    for name, data in (("observation.json", observation), ("open-104.json", case)):
        (args.output / name).write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    main()
