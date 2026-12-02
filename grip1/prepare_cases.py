"""Stage the GRIP1 perception, starting joints and goal inputs from the chair archive."""
import argparse
import json
import math
from pathlib import Path
import re

import yaml

# Run ID, archive directory, selected lag, grasp depth, tilt, firm arc, squeeze, damping, home step.
CASES = (
    (105, "20261201_235814_open", 65, 0.000, 25, 0, .15, 1.0, ""),
    (118, "20261202_013919_open", 55, 0.012, 5, 8, .02, 1.5, ""),
    (122, "20261202_021236_open", 65, 0.012, 5, 8, .02, 1.5, "home"),
    (123, "20261202_021627_open", 65, 0.012, 5, 8, .02, 1.5, "home"),
    (126, "20261202_023411_open", 65, 0.020, 5, 8, .02, 1.5, "home"),
    (127, "20261202_023639_open", 65, 0.020, 5, 8, .02, 1.5, "home"),
    (129, "20261202_024017_open", 65, 0.020, 5, 8, .01, 1.5, "home"),
)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def prepare(archive, work):
    for run, directory, lag, depth, tilt, firm, force, damping, home in CASES:
        original = archive / directory
        case = work / str(run)
        case.mkdir(parents=True, exist_ok=True)
        console = (original / "console.log").read_text()
        record = json.loads((original / "run.json").read_text())
        handle = re.search(r"handle \(mean\) \[([^]]+)\]", console).group(1)
        yaw = re.search(r"placement:.*?, yaw ([-\d.]+) deg", console).group(1)
        write_json(case / "look.json", dict(handle_arm_mount=[float(x) for x in handle.split()],
                                            inward_yaw_deg=float(yaw)))
        q = record["events"][0]["arm"]["joints_deg"]
        write_json(case / "start.json", {"arm_joints_rad": [math.radians(deg) for deg in q]})
        write_json(case / "dynamics.json", {"speed": record["args"]["speed"]})
        params = {key: value for key, value in record["args"].items() if key != "chair_moved"}
        write_json(case / "open.json", dict(engine_id="fridge", action_id="open", params_json=params))
        overlay = dict(
            open_hook_lags_deg=[float(lag)],
            open_hook_force=force,
            open_hook_firm_deg=float(firm),
            open_hook_lineup_m=.08,
            open_grasp_deeper_m=depth,
            open_hook_home_preset=home,
            open_hook_tilt_deg=tilt,
            open_pull_kq=[400., 400., 400., 400., 60., 60., 60.],
            open_pull_zeta=damping,
            start_joints_deg=q,
            pin_behind_face_m=.019,
            hinge_along_door_m=.365,
        )
        (case / "hook.yaml").write_text(yaml.safe_dump(overlay))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Read-only ws11-runs-full folder")
    parser.add_argument("work", type=Path, help="Private output directory")
    args = parser.parse_args()
    prepare(args.archive, args.work)


if __name__ == "__main__":
    main()
