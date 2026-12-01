"""Measure physical arm-to-cabinet clearance and front-plane clearance in the twin."""

import argparse
import json
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

WS13 = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(WS13 / "env"), str(WS13 / "playback")]
from jaw import Jaw
from state import ARM_JOINTS


def nearest_extent(model, data, geom, direction):
    """Nearest collider support along the cabinet face normal."""
    axis = direction @ data.geom_xmat[geom].reshape(3, 3)
    size = model.geom_size[geom]
    kind = model.geom_type[geom]
    if kind == mj.mjtGeom.mjGEOM_MESH:
        mesh = model.geom_dataid[geom]
        first = model.mesh_vertadr[mesh]
        vertices = model.mesh_vert[first:first + model.mesh_vertnum[mesh]]
        return float((vertices @ axis).min())
    if kind == mj.mjtGeom.mjGEOM_BOX:
        return -float(np.abs(axis) @ size)
    if kind == mj.mjtGeom.mjGEOM_SPHERE:
        return -float(size[0])
    if kind == mj.mjtGeom.mjGEOM_CAPSULE:
        return -float(size[0] + abs(axis[2]) * size[1])
    if kind == mj.mjtGeom.mjGEOM_CYLINDER:
        return -float(size[0] * np.linalg.norm(axis[:2]) + abs(axis[2]) * size[1])
    raise ValueError(f"Unsupported arm collider type {kind}")


def route_metrics(model_path, run_path, planned):
    model = mj.MjModel.from_xml_path(str(model_path))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    mj.mj_forward(model, data)
    names = [model.geom(i).name or model.body(model.geom_bodyid[i]).name for i in range(model.ngeom)]
    cabinet = [i for i, name in enumerate(names) if model.geom_contype[i]
               and name.startswith(("fridge_case_", "taped_", "counter"))]
    arm_bodies = {model.body("arm_mount").id}
    for body, parent in enumerate(model.body_parentid):
        if parent in arm_bodies and body != parent:
            arm_bodies.add(body)
    arm = [i for i, body in enumerate(model.geom_bodyid)
           if body in arm_bodies and (model.geom_contype[i] or model.geom_conaffinity[i])]
    assert len(cabinet) == 23 and arm
    right_strip = next(i for i in cabinet if names[i].startswith("taped_right_front_stile"))
    direction = data.geom_xmat[right_strip].reshape(3, 3)[:, 0].copy()
    if direction[0] < 0:
        direction *= -1
    front = direction @ data.geom_xpos[right_strip] + model.geom_size[right_strip, 0]
    arms = np.repeat(arm, len(cabinet))
    cabinets = np.tile(cabinet, len(arm))
    radial_sum = model.geom_rbound[arms] + model.geom_rbound[cabinets]
    jaw = Jaw(model)
    arm_q = [model.joint(name).qposadr[0] for name in ARM_JOINTS]

    release = {}

    def samples():
        if not planned:
            with np.load(run_path) as trace:
                device_log = trace["trace"]
                # Closure crosses below 0.2 after releasing the bar. A prior
                # empty-grasp retry is excluded while the hinge is still shut.
                opened = np.flatnonzero(
                    (device_log[:-1, 33] >= 0.2) & (device_log[1:, 33] < 0.2) & (device_log[1:, 32] > 30)
                )
                if opened.size:
                    t, angle = device_log[opened[0] + 1, [0, 32]]
                    release.update(t_s=float(t), hinge_deg=float(angle))
                for row, qpos in zip(device_log, trace["qpos"], strict=True):
                    data.qpos[:] = qpos
                    t = float(row[0])
                    phase = "after_release" if release and t >= release["t_s"] else "before_release"
                    yield phase, t
            return
        with np.load(run_path) as trace:
            for phase in ("approach", "swing", "after_motion"):
                for t, q in zip(trace[f"{phase}_t"], trace[f"{phase}_q"], strict=True):
                    data.qpos[arm_q] = q
                    jaw.apply(data, 0.0 if phase != "swing" else 0.55)
                    yield phase, float(t)

    results = {}
    for phase, t in samples():
        mj.mj_fwdPosition(model, data)
        result = results.setdefault(phase, dict(samples=0, minimum=None, front=None, first_contact=None))
        result["samples"] += 1
        # Collision manifolds give the signed penetration when shapes overlap.
        contacting = {}
        for contact in data.contact:
            a, b = map(int, contact.geom)
            if a in cabinet:
                a, b = b, a
            if a in arm and b in cabinet and contact.dist <= 0:
                pair = (a, b)
                contacting[pair] = min(contacting.get(pair, 0), float(contact.dist))
                if result["first_contact"] is None:
                    result["first_contact"] = dict(t_s=t, arm=names[a], cabinet=names[b])
        previous = result["minimum"]
        limit = previous["distance_mm"] / 1000 if previous else 10.0
        # A bounding sphere enclosing each shape gives a lower bound on
        # separation, so distant pairs cannot improve the current minimum.
        bounds = np.linalg.norm(data.geom_xpos[arms] - data.geom_xpos[cabinets], axis=1) - radial_sum
        for i in np.flatnonzero(bounds < max(limit, 0.0)):
            a, b = int(arms[i]), int(cabinets[i])
            if (a, b) in contacting:
                dist = contacting[a, b]
            elif limit <= 0 or bounds[i] >= limit:
                continue
            else:
                dist = mj.mj_geomDistance(model, data, a, b, limit, None)
            if dist < limit:
                limit = dist
                result["minimum"] = dict(distance_mm=1000 * dist, t_s=t, arm=names[a], cabinet=names[b])
        plane, nearest = min(
            (direction @ data.geom_xpos[i] + nearest_extent(model, data, i, direction) - front, i) for i in arm
        )
        if result["front"] is None or 1000 * plane < result["front"]["distance_mm"]:
            result["front"] = dict(distance_mm=1000 * plane, t_s=t, arm=names[nearest])
    if not planned:
        phases = list(results.values())
        results["executed"] = dict(
            samples=sum(v["samples"] for v in phases),
            minimum=min((v["minimum"] for v in phases), key=lambda v: v["distance_mm"]),
            front=min((v["front"] for v in phases), key=lambda v: v["distance_mm"]),
            first_contact=next((v["first_contact"] for v in phases if v["first_contact"]), None),
        )
    return dict(arm_colliders=len(arm), cabinet_colliders=len(cabinet), release=release or None, phases=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--planned", action="store_true", help="use stage_plan.npz in place of the powered trace")
    args = parser.parse_args()
    print(json.dumps(route_metrics(args.model, args.trace, args.planned), indent=2))
