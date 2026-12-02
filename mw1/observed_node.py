"""Run a stock node with the same exact closed-station observation in both routes."""

import json
import math
import os
from pathlib import Path

import numpy as np

from door_common import common, open_door as shared
from door_common.perception import HANDLE_QUAT


def observation():
    values = json.loads(Path("/run-ws13/microwave-observation.json").read_text())
    h = np.asarray(values["handle_arm_mount"], dtype=float)
    yaw = math.radians(values["inward_yaw_deg"])
    inward = np.array([math.cos(yaw), math.sin(yaw), 0.])
    along = np.cross(-inward, [0., 0., 1.])
    edge = h + .0381 * inward + .3429 * along
    mid = h + .0381 * inward + .1532 * along + [0., 0., .019]
    return h, HANDLE_QUAT.copy(), -inward, h[2] + np.array([-.108, .146]), mid, edge


if __name__ == "__main__":
    shared.detect_handle = observation
    if os.environ.get("WS13_MICROWAVE_CONTROL") == "1":
        from microwave import node, open_door

        def scene_face():
            _, _, normal, bounds, centre, _ = observation()
            door = dict(normal=normal, door_z=bounds, door_mid=centre, width=.3794)
            common.camera().fixed_box = open_door._door_box(door, 1.)
            return centre, normal

        # Give the stock view planner the same scene geometry that seeds the
        # wrist observation. Its view motion and all later checks are intact.
        open_door._detected_face = scene_face
        # A refusal at the tested park ends this trial. The stock placement
        # advice probes hypothetical neighbouring parks without moving.
        shared._placement_advice = lambda *_: ""
    else:
        from fridge import node, open_door

        preflight = open_door._hook_preflight

        def capture(*args, **kwargs):
            plan = preflight(*args, **kwargs)
            if plan and plan["after"].home is not None:
                stages = [("approach", plan["approach"]), ("firm", plan["swing"])]
                if "light_swing" in plan:
                    stages.append(("light", plan["light_swing"]))
                stages.extend((("withdraw", plan["after"].motion), ("home", plan["after"].home)))
                report = {
                    "door": plan["door"],
                    "target_deg": plan["swing_deg"],
                    "stages": {name: dict(q=motion.joined.q, t=motion.joined.t) for name, motion in stages},
                }
                file = Path("/run-ws13/checked-hook.json")
                file.write_text(json.dumps(report, default=lambda arr: np.asarray(arr).tolist()))
            return plan

        open_door._hook_preflight = capture

    node.main()
