"""Check simulator geometry, exact camera projection, and FK against recorded TF."""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

from camera import Cameras, mj, np
from scipy.spatial.transform import Rotation
from state import ARM_JOINTS, apply


def projection_error(profile):
    """Render marker centroids at known pixels, including off-centre positions."""
    from generate import model_camera

    results = {}
    for name, spec in profile["cameras"].items():
        root = ET.Element("mujoco")
        visual = ET.SubElement(root, "visual")
        ET.SubElement(visual, "global", offwidth="800", offheight="600")
        world = ET.SubElement(root, "worldbody")
        model_camera(world, name + "_camera", np.eye(4), spec)
        width, height = spec["size"]
        K = np.asarray(spec["K"])
        expected = [(round(width * x), round(height * y)) for x, y in [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)]]
        for u, v in expected:
            position = np.linalg.solve(K, [u + .5, v + .5, 1])
            ET.SubElement(world, "geom", pos=" ".join(map(str, position)), type="sphere", size=".014", rgba="1 1 1 1")
        model = mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        data = mj.MjData(model)
        mj.mj_forward(model, data)
        with Cameras(model, profile) as cameras:
            _, depth = cameras.frame(data, name)
        errors = []
        for u, v in expected:
            sl = depth[v - 22:v + 23, u - 22:u + 23]
            y, x = np.nonzero((sl > 950) & (sl < 1000))
            if not len(x):
                raise RuntimeError(f"{name} projected test marker missing near {(u, v)}")
            errors.append(float(np.hypot(x.mean() - 22, y.mean() - 22)))
        results[name] = dict(marker_centroid_error_px=errors)
    return results


def camera_fk(model, data, signals, profile):
    world_T_arm = np.asarray(profile["world_T_arm_mount"])
    arm_T_world = np.linalg.inv(world_T_arm)
    links, link_time = signals["links"], signals["links_t"]
    index = list(signals["link_names"]).index("arm_end_effector_link")
    positions, rotations, samples = [], [], 0
    joints = signals["joints"]
    for i in np.linspace(0, len(links) - 1, 100, dtype=int):
        # Interpolate angles at received TF time and compare only samples with nearby JointState.
        t = link_time[i]
        j = np.searchsorted(joints[:, 0], t)
        if j == 0 or j == len(joints) or joints[j, 0] - joints[j - 1, 0] > .06:
            continue
        before, after = joints[j - 1:j + 1, 2:9]
        f = (t - joints[j - 1, 0]) / (joints[j, 0] - joints[j - 1, 0])
        delta = (after - before + np.pi) % (2 * np.pi) - np.pi
        for name, angle in zip(ARM_JOINTS, before + f * delta):
            data.joint(name).qpos[:] = angle
        mj.mj_forward(model, data)
        flange = data.body("arm_end_effector_link")
        sim_pos = arm_T_world[:3, :3] @ flange.xpos + arm_T_world[:3, 3]
        sim_rot = arm_T_world[:3, :3] @ flange.xmat.reshape(3, 3)
        ref = links[i, index]
        positions.append(np.linalg.norm(ref[:, 3] - sim_pos))
        rotations.append(Rotation.from_matrix(ref[:, :3] @ sim_rot.T).magnitude())
        samples += 1
    return dict(samples=samples, median_position_mm=float(np.median(positions) * 1000),
                median_rotation_deg=float(np.degrees(np.median(rotations))),
                p95_position_mm=float(np.percentile(positions, 95) * 1000),
                p95_rotation_deg=float(np.degrees(np.percentile(rotations, 95))))


def clearance(model, data):
    hinge_ids = {joint: model.joint(joint).id for joint in ("fridge_hinge", "microwave_hinge")}
    doors = {joint: np.where((model.geom_bodyid == model.jnt_bodyid[joint_id]) & (model.geom_contype != 0))[0]
             for joint, joint_id in hinge_ids.items()}
    fixtures = {"fridge_hinge": ("fridge_case_", "taped_", "cabinet_"),
                "microwave_hinge": ("counter_case_", "countertop", "microwave_frame_")}
    results = {}
    for joint, door_geoms in doors.items():
        contacts = [i for i in range(model.ngeom) if model.geom(i).name.startswith(fixtures[joint]) and model.geom_contype[i]]
        section = []
        physical_contact = None
        door_set = set(door_geoms)
        for degrees in range(0, 121, 2):
            data.joint(joint).qpos[:] = math.radians(degrees)
            mj.mj_forward(model, data)
            gap = min(mj.mj_geomDistance(model, data, a, b, 1, None) for a in door_geoms for b in contacts)
            section.append((gap, degrees))
            if physical_contact is None:
                for contact in data.contact:
                    a, b = contact.geom
                    if contact.dist < -1e-5 and (a in door_set) != (b in door_set):
                        physical_contact = dict(at_deg=degrees, geoms=[model.geom(a).name, model.geom(b).name])
                        break
        results[joint] = dict(min_clearance_mm=float(min(section)[0] * 1000), at_deg=min(section)[1],
                              first_contact_deg=next((angle for gap, angle in section if gap <= 0), None),
                              first_enabled_physics_contact=physical_contact)
        data.joint(joint).qpos[:] = 0.
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--signals", type=Path, help="Optional REAL1 signals.npz to check Kinova FK")
    args = parser.parse_args()
    profile = json.loads((args.build / "kitchen.json").read_text())
    model = mj.MjModel.from_xml_path(str(args.build / "kitchen.xml"))
    data = mj.MjData(model)
    apply(model, data)
    result = dict(cameras=projection_error(profile), clearance=clearance(model, data))
    if args.signals:
        with np.load(args.signals) as signals:
            result["flange_fk"] = camera_fk(model, data, signals, profile)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
