"""Run the production fridge node with the archived open observation in the twin."""
import json
from pathlib import Path

import numpy as np

from door_common import open_door, perception
import viz_node


def read_observation(path):
    observation = json.loads(path.read_text())
    handle = np.array(observation["handle_arm_mount"], dtype=float)
    yaw = np.deg2rad(observation["inward_yaw_deg"])
    normal = np.array([-np.cos(yaw), -np.sin(yaw), 0.])
    if handle.shape != (3,) or not np.all(np.isfinite(handle)) or not np.isfinite(yaw):
        raise ValueError(f"Invalid recorded look in {path}")
    return handle, perception.HANDLE_QUAT, normal, None, None, None


if __name__ == "__main__":
    fixture = Path("/run-ws13/observation.json")
    observation = read_observation(fixture)

    def recorded_open_observation():
        open_door.say(f"GRIP1 archived look: handle {observation[0]}, normal {observation[2]}")
        return observation

    open_door.detect_handle = recorded_open_observation
    viz_node.node._base_topics = viz_node.recording_topics
    viz_node.node.main()
