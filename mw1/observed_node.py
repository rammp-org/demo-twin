"""Run a stock node with the same exact closed-station observation in both routes."""

import json
import math
import os
from pathlib import Path

import numpy as np

from door_common import open_door as shared
from door_common.perception import HANDLE_QUAT


def observation():
    values = json.loads(Path("/run-ws13/microwave-observation.json").read_text())
    h = np.asarray(values["handle_arm_mount"], dtype=float)
    yaw = math.radians(values["inward_yaw_deg"])
    inward = np.array([math.cos(yaw), math.sin(yaw), 0.])
    along = np.cross(-inward, [0., 0., 1.])
    edge = h + .0381 * inward + .3429 * along
    return h, HANDLE_QUAT.copy(), -inward, h[2] + np.array([-.108, .146]), h[2], edge


if __name__ == "__main__":
    shared.detect_handle = observation
    if os.environ.get("WS13_MICROWAVE_CONTROL") == "1":
        from microwave import node, open_door

        # The comparison begins in front of the closed station with the same
        # joints and observation. Exercise the original approach/swing/push.
        open_door._view_step = lambda view_only, *_: view_only
        # A refusal at the tested park ends this trial. The stock placement
        # advice probes hypothetical neighbouring parks without moving.
        shared._placement_advice = lambda *_: ""
    else:
        from fridge import node

    node.main()
