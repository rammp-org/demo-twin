"""Generate the kitchen twin, load it, and drive the fridge door and the arm (no rendering)."""
import subprocess
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
ARM = REPO / "third_party/gen3_2f85/gen3_2f85_fixed.xml"


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    assert ARM.exists(), "run env/fetch_arm.sh first"
    out = tmp_path_factory.mktemp("build")
    subprocess.run([sys.executable, str(REPO / "env/generate.py"), "--out", str(out)], check=True)
    return mj.MjModel.from_xml_path(str(out / "kitchen.xml"))


def settle(model, door_torque=0., joint_1_torque=0., seconds=1.0):
    """Hold the arm with gravity compensation from the look pose, plus the given torques."""
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    arm = [model.joint(f"joint_{i}").dofadr[0] for i in range(1, 8)]
    hinge = model.joint("fridge_hinge").dofadr[0]
    for _ in range(round(seconds / model.opt.timestep)):
        mj.mj_forward(model, data)
        for i, dof in enumerate(arm, 1):
            data.actuator(f"joint_{i}").ctrl = data.qfrc_bias[dof] + (joint_1_torque if i == 1 else 0.)
        data.qfrc_applied[hinge] = door_torque
        mj.mj_step(model, data)
    assert np.all(np.isfinite(data.qpos))
    return data


def test_named_parts(model):
    for joint in ["fridge_hinge", "microwave_hinge"] + [f"joint_{i}" for i in range(1, 8)]:
        model.joint(joint)
    for body in ("chair", "arm_mount"):
        model.body(body)
    for camera in ("scene_camera", "wrist_camera", "whole"):
        model.camera(camera)


def test_fridge_door_opens(model):
    assert abs(settle(model).joint("fridge_hinge").qpos[0]) < np.radians(1)
    assert settle(model, door_torque=8.).joint("fridge_hinge").qpos[0] > np.radians(20)


def test_arm_holds_and_moves_under_torque(model):
    look = model.key("look").qpos[model.joint("joint_1").qposadr[0]]
    rest = settle(model, seconds=.5).joint("joint_1").qpos[0]
    pushed = settle(model, joint_1_torque=5., seconds=.5).joint("joint_1").qpos[0]
    assert abs(rest - look) < np.radians(1)
    assert pushed - rest > np.radians(2)
