"""Collect checked-open and mesh replay results from the isolated MW2 cases."""

import argparse
import json
from pathlib import Path

import yaml


def collect(root, prefix):
    cases = {}
    for path in sorted((root / "cases").glob(f"{prefix}*")):
        result_file = path / "result.json"
        if not result_file.exists():
            continue
        result = json.loads(result_file.read_text())
        params = yaml.safe_load((path / "params.yaml").read_text())
        pose = json.loads((path / "observation.json").read_text())["handle_arm_mount"]
        goal = json.loads((path / "goal.json").read_text())["params_json"]
        run_path = Path((path / "run.path").read_text().strip())
        stages = result.get("stages", ())
        check = {
            "park_arm_mount_m": [round(x, 5) for x in pose],
            "target_deg": params["open_hook_target_deg"],
            "lag_deg": params["open_hook_lags_deg"],
            "depth_m": params["open_grasp_deeper_m"],
            "grasp_offset_m": goal["grasp_offset_m"],
            "speed": goal["speed"],
            "execute": goal["execute"],
            "run_path": str(run_path),
            "checked_preflight": (run_path / "checked-hook.json").is_file(),
            "result": result,
        }
        replay_file = path / "replay.json"
        if replay_file.is_file() and replay_file.stat().st_size:
            check["replay"] = json.loads(replay_file.read_text())
            check["goal_to_replay_motion_s"] = (
                result.get("goal_to_preflight_end_s", result["action_wall_s"]) +
                check["replay"]["first_replay_motion_s"]
            )
        profile_file = path / "powered-meshes.json"
        if profile_file.is_file() and profile_file.stat().st_size:
            check["powered_meshes"] = json.loads(profile_file.read_text())
        if stages and not check["checked_preflight"]:
            check["first_refusal"] = next((s for s in stages if "declined:" in s), stages[-1])
        cases[path.name] = check
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("prefix")
    parser.add_argument("--expected", type=int)
    args = parser.parse_args()
    cases = collect(args.root, args.prefix)
    if args.expected is not None and len(cases) != args.expected:
        parser.error(f"got {len(cases)} result files, expected {args.expected}")
    print(json.dumps(cases, indent=2))
