"""Generate the kitchen twin, load it, and drive the fridge door and the arm (no rendering)."""
import subprocess
import sys
from pathlib import Path

import mujoco as mj
import numpy as np
import pytest
import yaml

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


def test_default_has_no_food_container(model):
    assert mj.mj_name2id(model, mj.mjtObj.mjOBJ_BODY, "food_container") == -1
    assert (model.nq, model.nbody, model.ngeom) == (17, 32, 205)


@pytest.mark.parametrize(("placement", "support"), [
    ("counter", "countertop"),
    ("microwave", "microwave_turntable"),
    ("fridge", "body_liner_5"),
])
def test_food_container(placement, support, tmp_path):
    subprocess.run([sys.executable, str(REPO / "env/generate.py"), "--out", str(tmp_path),
                    "--food-container", placement], check=True)
    model = mj.MjModel.from_xml_path(str(tmp_path / "kitchen.xml"))
    data = mj.MjData(model)
    body = model.body("food_container")
    joint = model.joint("food_container_free")
    assert model.nq == 24
    assert joint.qposadr[0] == 17
    assert model.nkey > 0
    for key in range(model.nkey):
        mj.mj_resetDataKeyframe(model, data, key)
        mj.mj_forward(model, data)
        assert np.all(np.isfinite(data.qpos))
        np.testing.assert_allclose(data.joint(joint.id).qpos, model.qpos0[-7:])

    initial_pos = data.body(body.id).xpos.copy()
    surface = model.geom(support)
    top = data.geom(surface.id).xpos[2] + surface.size[
        1 if surface.type[0] == mj.mjtGeom.mjGEOM_CYLINDER else 2]
    assert initial_pos[2] == pytest.approx(top, abs=1e-6)
    corners = []
    for index in range(body.geomadr[0], body.geomadr[0] + body.geomnum[0]):
        geom = model.geom(index)
        if geom.name.startswith("food_container_brim_") and geom.contype[0]:
            assert geom.type[0] == mj.mjtGeom.mjGEOM_BOX
            signs = np.array(np.meshgrid(*[[-1, 1]] * 3)).reshape(3, -1).T
            pose = data.geom(index)
            corners.extend(pose.xpos + (signs * geom.size) @ pose.xmat.reshape(3, 3).T)
    corners = np.array(corners)
    radius = np.linalg.norm(corners[:, :2] - initial_pos[:2], axis=1).max()
    height = corners[:, 2].max() - top
    assert radius == pytest.approx(.0843, abs=.001)
    assert height == pytest.approx(.055, abs=.002)

    data = settle(model, seconds=2.)
    mj.mj_forward(model, data)
    displacement = np.linalg.norm(data.body(body.id).xpos - initial_pos)
    tilt = np.degrees(np.arccos(np.clip(data.body(body.id).xmat[8], -1, 1)))
    print(f"{placement}: radius={radius:.6f} m height={height:.6f} m "
          f"displacement={displacement:.6f} m tilt={tilt:.6f} deg")
    assert displacement < .005
    assert tilt < 2.
    base = model.geom("food_container_base").id
    assert any({contact.geom1, contact.geom2} == {base, surface.id} for contact in data.contact)


def test_food_container_without_lid_from_config(tmp_path):
    config = yaml.safe_load((REPO / "env/kitchen.yaml").read_text())
    config["cad_bay"] = str(REPO / "env" / config["cad_bay"])
    config["food_container"].update(placement="counter", lid=False)
    config_path = tmp_path / "kitchen.yaml"
    config_path.write_text(yaml.safe_dump(config))
    subprocess.run([sys.executable, str(REPO / "env/generate.py"), "--out", str(tmp_path),
                    "--config", str(config_path)], check=True)
    model = mj.MjModel.from_xml_path(str(tmp_path / "kitchen.xml"))
    model.body("food_container")
    for name in ("food_container_lid", "food_container_lid_visual"):
        assert mj.mj_name2id(model, mj.mjtObj.mjOBJ_GEOM, name) == -1
