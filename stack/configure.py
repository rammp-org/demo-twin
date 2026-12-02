#!/usr/bin/env python3
"""Render the simulation ROS parameters from the chair deployment (read-only)."""
import argparse
import json
import os
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
CHAIR = HERE.parents[1] / "ws11-fridge/monday-next/chair-state-20261130"


def selected_alternative(manifest, node_name, alternative_id):
    node = next(node for node in manifest["nodes"] if node["name"] == node_name)
    return next(alt for alt in node["alternatives"] if alt["id"] == alternative_id)


def write_params(output, node, params):
    (output / f"{node}.yaml").write_text(yaml.safe_dump({f"/{node}": {"ros__parameters": params}}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("cpu-smoke", "full", "remote-gpu", "planner-rpc"), required=True)
    args = parser.parse_args()
    manifest = yaml.safe_load(args.manifest.read_text())
    profile = yaml.safe_load(args.profile.read_text())
    overrides = profile["overrides"]
    selected = profile["selections"]

    def selection(node):
        alternative = selected[node]
        if isinstance(alternative, list):
            alternative, = alternative
        return selected_alternative(manifest, node, alternative)

    def params(node):
        return {**selection(node).get("params", {}), **overrides.get(node, {})}

    args.output.mkdir(parents=True, exist_ok=True)
    fridge = params("fridge")
    measurements = yaml.safe_load((CHAIR / "measurements-20261130-tape-hinge.yaml").read_text())
    fridge.update(measurements["fridge"])
    fridge.update(
        data_dir="/run-ws13/data", planner_world_dir="/run-ws13/worlds",
        use_orchestrator=args.mode in ("full", "remote-gpu"),
        allow_execute=args.mode != "cpu-smoke", open_step_through=False,
    )
    case = args.output / "replay-case.json"
    if case.is_file():
        recorded = json.loads(case.read_text())
        if not os.environ.get("WS13_CHAIR_KIT"):
            fridge["grasp"] = recorded["inferred_grasp_param"]
        for setting in ("open_push_first", "open_release_replan"):
            if setting in recorded:
                fridge[setting] = recorded[setting]
    if os.environ.get("WS13_CABINET_BAY_FILE"):
        fridge["cabinet_bay_file"] = "/run-ws13/cabinet-bay.yaml"
        fridge["cabinet_inflation_m"] = float(os.environ.get("WS13_CABINET_INFLATION_M", "0"))
    if os.environ.get("WS13_MEASURED_DOOR_DEPTH") == "1":
        tape = json.loads((args.output / "kitchen.json").read_text())["fridge_taped"]
        fridge["door_depth_m"] = tape["door_slab_thickness_m"] + tape["door_liner_thickness_m"]
    if push := os.environ.get("WS13_PUSH_FIRST"):
        fridge["open_push_first"] = [float(value) for value in json.loads(push)]
        fridge["open_release_replan"] = "same"
    if os.environ.get("WS13_STAGE_VIZ") == "1":
        fridge["stage_viz_enabled"] = True
    microwave_params = args.output / "microwave-params.yaml"
    if microwave_params.is_file():
        fridge.update(yaml.safe_load(microwave_params.read_text()))
        fridge.update(cabinet_bay_file="/run-ws13/cabinet-bay.yaml",
                      record_bag=False, allow_execute=args.mode != "cpu-smoke")
        if os.environ.get("WS13_MICROWAVE_CONTROL") == "1":
            write_params(args.output, "microwave", dict(
                allow_execute=True, use_orchestrator=False,
                record_bag=False, data_dir="/run-ws13/data",
            ))
    write_params(args.output, "fridge", fridge)
    orchestrator = params("orchestrator")
    orchestrator["push_token_to_streaming_node"] = False  # No display/stream bridge in this parked graph.
    write_params(args.output, "rammp_orchestrator", orchestrator)
    write_params(args.output, "rammp_curobo", params("planner"))
    write_params(args.output, "sam3", params("sam3"))
    peers = {name: selection(name)["container"] for name in ("planner", "sam3", "orchestrator")}
    (args.output / "selected-peers.json").write_text(json.dumps(peers, indent=2) + "\n")


if __name__ == "__main__":
    main()
