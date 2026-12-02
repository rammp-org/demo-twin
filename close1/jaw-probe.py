"""Replay the grasp from the recorded round-trip start, moving the twin jaws only."""

import json
import math
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

run = Path(sys.argv[1])
real_grasp = json.loads(Path(sys.argv[2]).read_text())
sys.path.insert(0, str(run))
from calibrated_device import Device  # noqa: E402

episode = json.loads((run / "episode.json").read_text())["episode"]
model = Path((run / "model.path").read_text().strip())
episode["start_state"]["arm_joints_rad"] = real_grasp["position"][:7]
device = Device(model, episode, run)
log = np.load(run / "trace.npz")["trace"]
observed = log[np.flatnonzero(log[:, 33] >= 0.1)[0], 4:11]
zeros = np.zeros(7)
modes = np.zeros(7, dtype=int)
for source, q in (("round-trip", observed), ("chair-run-126", real_grasp["position"][:7])):
    for dx in (0, -4, -8, -12, -16, -20, -24, 4):
        mj.mj_resetDataKeyframe(device.model, device.data, device.model.key("look").id)
        device.grip_target = 0.
        device.data.qpos[device.qpos] = q
        mj.mj_forward(device.model, device.data)
        site = device.data.site("arm_tool_frame")
        axis = site.xmat.reshape(3, 3)[:, 2]
        target = site.xpos.copy() + axis * dx / 1000
        jac = np.zeros((6, device.model.nv))
        keep = device.dofs
        for _ in range(10):
            mj.mj_jacSite(device.model, device.data, jac[:3], jac[3:], site.id)
            j = jac[:, keep]
            error = np.r_[target - site.xpos, [0., 0., 0.]]
            device.data.qpos[device.qpos] += j.T @ np.linalg.solve(j @ j.T + 1e-5 * np.eye(6), error)
            mj.mj_forward(device.model, device.data)
        joints = device.data.qpos[device.qpos].copy()
        for _ in range(1500):
            device.step(modes, joints, zeros, zeros, (True, 1., .5, .5))
        print(source, dx, round(device.gripper.closure, 4),
              round(math.degrees(device.data.qpos[device.hinge_qpos]), 3),
              round(device.grip_current, 3), flush=True)
