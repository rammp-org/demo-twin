"""Extract planner calls, refusals and the final hinge reading from a sim goal."""

from collections import Counter
import argparse
import json
from pathlib import Path
import re



def summarize(run):
    action = json.loads((run / "goal-result.json").read_text())
    payload = json.loads(action["payload_json"])
    spans = payload.get("timing", {}).get("spans", ())
    phases = Counter()
    for span in spans:
        name = span["name"]
        if name.endswith("/planner_request"):
            pieces = name.split("/")
            phases["/".join(pieces[:2])] += 1
    searches = sorted(run.glob("data/runs/*/stage_search.json"))
    sessions = []
    for path in searches:
        search = json.loads(path.read_text())
        steps = {}
        stage_totals = {}
        for row in search["rows"]:
            stage = str(row["stage"])
            label = row["label"]
            counts = steps.setdefault(stage, {}).setdefault(label, Counter())
            totals = stage_totals.setdefault(stage, Counter())
            counts[row["kind"]] += 1
            totals[row["kind"]] += 1
            if not row["ok"]:
                counts[f"failed/{row['why']}"] += 1
                totals[f"failed/{row['why']}"] += 1
        sessions.append(dict(archive=path.parent.name, search_total=search["summary"],
                             stage_totals=stage_totals, planning_steps=steps))
    latest = sessions[-1] if sessions else {}
    console = (run / "fridge.log").read_text().splitlines()
    selected = next((line.split("plan: ", 1)[1] for line in reversed(console) if "plan: tilt" in line), None)
    refusal = next((line.split("stopped: ", 1)[1] for line in reversed(console) if "stopped: " in line), None)
    preflight = [int(value) for value in re.findall(r"open preflight: [^\n]*?, (\d+) plans", "\n".join(console))]
    release_check = next((line.split("checked plan against the door now: ", 1)[1]
                          for line in reversed(console) if "checked plan against the door now: " in line), None)
    replanned = next((line.split("from where the release ended: ", 1)[1]
                      for line in reversed(console) if "from where the release ended: " in line), None)
    reused = any("the plan checked before the swing" in line for line in console)
    physics = {}
    for line in (run / "device.log").read_text().splitlines():
        if line.startswith('{"hand_to_door_m"'):
            record = json.loads(line)
            physics.update(door_deg=record["door_deg"], peak_door_deg=record["peak_door_deg"])
    return dict(outcome=action["ros_status"], error=action["error_code"], executed=payload.get("executed"),
                selected_plan=selected,
                refusal=refusal, preflight_plans=preflight[-1] if preflight else None,
                preflight_passes=preflight, release_check=release_check, release_replan=replanned, reused=reused,
                planner_requests=phases, search_total=latest.get("search_total", {}),
                stage_totals=latest.get("stage_totals", {}), planning_steps=latest.get("planning_steps", {}),
                search_sessions=sessions, **physics)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.run), indent=2))
