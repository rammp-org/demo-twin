"""Evaluate arm-to-cabinet contacts at the executed positions and velocities."""
import argparse
import json
from pathlib import Path
import sys

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "playback"))
from jaw import Jaw
from state import ARM_JOINTS


def replay(path, run, *, shift=(0, 0, 0), yaw=0, strip_shift=(0, 0, 0), window=None):
    model = mj.MjModel.from_xml_path(str(path))
    # Perturb the measured registration around the same closed bar point.
    # Shift is the displacement of the bay (arm_mount axes, mm), so move the robot oppositely.
    chair = model.body("chair")
    park_rotation = Rotation.from_quat(np.roll(chair.quat, -1))
    corrected = Rotation.from_euler("z", -yaw, degrees=True) * park_rotation
    tool_anchor = json.loads(path.with_suffix(".json").read_text())["fridge_taped"]
    anchor = [tool_anchor["hinge_pin_behind_front_face_m"] + tool_anchor["door_face_to_bar_front_m"],
              tool_anchor["hinge_pin_to_bar_centre_m"], tool_anchor["floor_to_bar_middle_m"]]
    chair.pos[:] = anchor - corrected.apply(park_rotation.inv().apply(anchor - chair.pos) + np.asarray(shift) / 1000)
    chair.quat[:] = np.roll(corrected.as_quat(), 1)
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    jaw = Jaw(model)
    with np.load(run / "arm.npz") as archive:
        t, q, ee, fingers = (archive[key] for key in ("t", "joints", "ee", "gripper"))
    metadata = json.loads((run / "run.json").read_text())
    release = next(event["t"] for event in metadata["events"]
                   if event["kind"] == "gripper" and event["cmd"] == 0)
    arm_q = [model.joint(name).qposadr[0] for name in ARM_JOINTS]
    arm_v = [model.joint(name).dofadr[0] for name in ARM_JOINTS]
    qd = np.gradient(np.unwrap(q, axis=0), t, axis=0)
    geom_names = [model.geom(i).name or model.body(model.geom_bodyid[i]).name for i in range(model.ngeom)]
    cabinet = {i for i, name in enumerate(geom_names)
               if model.geom_contype[i] and name.startswith(("fridge_case_", "taped_", "counter"))}
    arm_ids = {model.body("arm_mount").id}
    for body, parent in enumerate(model.body_parentid):
        if parent in arm_ids and body != parent:
            arm_ids.add(body)
    arm = {i for i, body in enumerate(model.geom_bodyid) if body in arm_ids}
    # Door opening is absent from the recorded joint stream. Isolate the fixed
    # cabinetry replay from the unspecified moving door contact constraints.
    for name in ("fridge_hinge", "microwave_hinge"):
        moving_body = model.jnt_bodyid[model.joint(name).id]
        moving = model.geom_bodyid == moving_body
        model.geom_contype[moving] = model.geom_conaffinity[moving] = 0
    for i in cabinet:
        if geom_names[i].startswith("taped_"):
            model.geom_pos[i] += park_rotation.apply(np.asarray(strip_shift) / 1000)
    if len(cabinet) != 23:
        raise ValueError(f"Expected 23 CAD panel and strip colliders, found {len(cabinet)}")

    results = {}
    force = np.zeros(6)
    fk_errors = []
    for i in (range(len(t)) if window is None else np.flatnonzero((t >= window[0]) & (t <= window[1]))):
        timestamp = t[i]
        data.qpos[arm_q], data.qvel[arm_v] = q[i], qd[i]
        jaw.apply(data, fingers[i])
        mount = data.body("arm_mount")
        rotation = mount.xmat.reshape(3, 3)
        tool = (data.site("arm_tool_frame").xpos - mount.xpos) @ rotation
        fk_errors.append(float(np.linalg.norm(tool - ee[i, :3])))
        for j, contact in enumerate(data.contact):
            a, b = contact.geom
            if b in cabinet:
                a, b = b, a
            if a not in cabinet or b not in arm or contact.dist > 0:
                continue
            mj.mj_contactForce(model, data, j, force)
            point = (contact.pos - mount.xpos) @ rotation
            entry = dict(t_s=float(timestamp), after_release_s=float(timestamp - release),
                         arm_geom=geom_names[b], tool_m=tool.tolist(),
                         from_logged_stop_mm=float(1000 * np.linalg.norm(tool - ee[-1, :3])),
                         point_m=point.tolist(), penetration_mm=float(-1000 * contact.dist),
                         normal_force_n=float(force[0]))
            summary = results.setdefault(geom_names[a], dict(first=entry, deepest=entry, peak=entry))
            if entry["penetration_mm"] > summary["deepest"]["penetration_mm"]:
                summary["deepest"] = entry
            if entry["normal_force_n"] > summary["peak"]["normal_force_n"]:
                summary["peak"] = entry
            if i == len(t) - 1:
                if "terminal" not in summary or entry["penetration_mm"] > summary["terminal"]["penetration_mm"]:
                    summary["terminal"] = entry
    return dict(samples=len(t), release_s=release, end_s=float(t[-1]), end_tool_m=ee[-1, :3].tolist(),
                max_fk_error_mm=1000 * max(fk_errors), cabinet_contacts=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--shift-mm", type=float, nargs=3, default=(0, 0, 0), metavar=("X", "Y", "Z"),
                        help="displace the bay along arm_mount axes for a registration sensitivity check")
    parser.add_argument("--yaw-change-deg", type=float, default=0,
                        help="change the inward yaw about the closed handle")
    parser.add_argument("--strip-shift-mm", type=float, nargs=3, default=(0, 0, 0),
                        metavar=("X", "Y", "Z"), help="displace just the tape-derived strip colliders")
    args = parser.parse_args()
    print(json.dumps(replay(args.model, args.run, shift=args.shift_mm, yaw=args.yaw_change_deg, strip_shift=args.strip_shift_mm), indent=2))
