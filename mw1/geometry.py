"""Sample the microwave hook in the twin without driving the arm or hinge."""

import argparse
import itertools
import json
from pathlib import Path
import sys

import mujoco as mj
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "playback"))
from jaw import Jaw


def collider_groups(model):
    def descendant(body, root):
        while body and body != root:
            body = model.body_parentid[body]
        return body == root

    groups = {key: [] for key in ("arm", "fingers", "counter", "countercase", "fridgecase",
                                  "face", "shell", "chair")}
    for i in range(model.ngeom):
        if not (model.geom_contype[i] or model.geom_conaffinity[i]):
            continue
        body = model.geom_bodyid[i]
        name = model.geom(i).name or model.body(body).name
        if descendant(body, model.body("arm_mount").id):
            groups["arm"].append(i)
            if "2f85_" in model.body(body).name:
                groups["fingers"].append(i)
        for prefix, group in (("countertop", "counter"), ("counter_case", "countercase"),
                              ("fridge_case", "fridgecase"), ("taped_", "fridgecase"),
                              ("microwave_door_frame", "face"), ("microwave_shell", "shell"),
                              ("chair_", "chair")):
            if name.startswith(prefix):
                groups[group].append(i)
    return groups


def run(path, depths, heights, lag, target, guard, xmin, xmax, ymin, ymax, step, include_path=False):
    model = mj.MjModel.from_xml_path(str(path))
    data = mj.MjData(model)
    mj.mj_resetDataKeyframe(model, data, model.key("look").id)
    tool = model.site("arm_tool_frame").id
    chair = model.body("chair").id
    hinge = model.joint("microwave_hinge")
    hinge_q = hinge.qposadr[0]
    qids = [model.joint(f"joint_{j}").qposadr[0] for j in range(1, 8)]
    dids = [model.joint(f"joint_{j}").dofadr[0] for j in range(1, 8)]
    bounded = np.array([1, 3, 5])
    limits = np.full(7, 4 * np.pi)
    for j in bounded:
        limits[j] = model.joint(f"joint_{j+1}").range[1] - np.radians(guard)
    jaw = Jaw(model)
    jaw.apply(data, .75)
    mj.mj_forward(model, data)
    park_z = model.body_pos[chair, 2]
    bar = data.site("microwave_handle_site").xpos.copy()
    pivot = data.xanchor[hinge.id].copy()
    front = bar + [.009, 0, 0]
    initial = data.qpos[qids].copy()
    initial_rot = Rotation.from_matrix([[0, 0, -1], [-1, 0, 0], [0, 1, 0]])
    initial_rot *= Rotation.from_euler("x", 5, degrees=True)
    dst = collider_groups(model)
    assert all(dst.values()), dst
    jacp, jacr = (np.zeros((3, model.nv)) for _ in range(2))

    def solve(pos, rot, seed):
        def residual(q):
            data.qpos[qids] = q
            mj.mj_kinematics(model, data)
            mj.mj_comPos(model, data)
            actual = Rotation.from_matrix(data.site_xmat[tool].reshape(3, 3))
            return np.r_[data.site_xpos[tool] - pos, .15 * (actual * rot.inv()).as_rotvec()]

        def jacobian(_):
            mj.mj_jacSite(model, data, jacp, jacr, tool)
            return np.vstack((jacp[:, dids], .15 * jacr[:, dids]))

        fit = least_squares(residual, np.clip(seed, -limits, limits), jac=jacobian,
                            bounds=(-limits, limits), gtol=1e-7, max_nfev=35)
        if np.linalg.norm(fit.fun[:3]) < .001 and np.linalg.norm(fit.fun[3:]) < .002:
            data.qpos[qids] = fit.x
            return fit.x, None
        nearest = np.argmin(limits[bounded] - abs(fit.x[bounded]))
        j = bounded[nearest]
        reason = f"J{j+1}" if limits[j] - abs(fit.x[j]) <= np.radians(.3) else "pose residual"
        return None, reason

    def clearances():
        mj.mj_fwdPosition(model, data)
        values = {}
        for group in ("counter", "countercase", "fridgecase", "face", "shell", "chair"):
            a = np.repeat(dst["fingers" if group == "face" else "arm"], len(dst[group]))
            b = np.tile(dst[group], len(a) // len(dst[group]))
            lower = np.linalg.norm(data.geom_xpos[a] - data.geom_xpos[b], axis=1)
            lower -= model.geom_rbound[a] + model.geom_rbound[b]
            best = .3
            for k in np.argsort(lower):
                if lower[k] > max(best, 0.):
                    break
                best = min(best, mj.mj_geomDistance(model, data, int(a[k]), int(b[k]), .3, None))
            values[group] = round(best * 1000, 2)
        return values

    rows = []
    rng = np.random.default_rng(20261201)
    seeds = [initial, np.zeros(7), *rng.uniform(-2.8, 2.8, (15, 7))]
    for x, y, depth, height in itertools.product(np.arange(xmin, xmax + step/2, step),
                                                 np.arange(ymin, ymax + step/2, step), depths, heights):
        model.body_pos[chair] = [front[0] + x, front[1] + y, park_z]
        target_bar = bar + [0, 0, height]
        tool_at = target_bar + [.042 - depth, 0, 0]
        tool_at += (np.array([-1, 0, 0]) - initial_rot.as_matrix()[:, 2]) * .042
        outcomes = []
        for seed in seeds:
            result = dict(angle=None, clear_angle=None, clear=None, margin=None, limit=None, q0=None)
            q = seed
            if include_path:
                result["poses"] = []
            for angle in [*range(0, target, 2), target]:
                door_rot = Rotation.from_euler("z", -angle, degrees=True)
                behind = lag * max(0., angle - 8) / (target - 8)
                hand_rot = Rotation.from_euler("z", behind - angle, degrees=True)
                position = pivot + door_rot.apply(target_bar - pivot) + hand_rot.apply(tool_at - target_bar)
                data.qpos[hinge_q] = np.radians(angle)
                q, reason = solve(position, hand_rot * initial_rot, q)
                if q is None:
                    result["limit"] = reason
                    break
                if include_path:
                    result["poses"].append([angle, *q.tolist()])
                this_clear = clearances()
                if result["clear"] is None:
                    result["q0"] = q.tolist()
                    result["clear"] = this_clear
                    result["closed"] = this_clear.copy()
                    result["margin"] = 180.
                else:
                    result["clear"] = {k: min(v, this_clear[k]) for k, v in result["clear"].items()}
                result["angle"] = angle
                margin = np.degrees(np.min(limits[bounded] - abs(q[bounded]))) + guard
                result["margin"] = min(result["margin"], margin)
                if min(result["clear"].values()) > 0:
                    result["clear_angle"] = angle
            outcomes.append(result)
            if result["clear_angle"] == target:
                break
        def score(row):
            clearance = min(row["clear"].values()) if row["clear"] else -np.inf
            return (row["clear_angle"] if row["clear_angle"] is not None else -1,
                    row["angle"] if row["angle"] is not None else -1, clearance)

        best = max(outcomes, key=score)
        if include_path and best["q0"] is not None:
            data.qpos[hinge_q] = 0.
            for shift in (.08, .12, .16):
                q_lineup, why = solve(tool_at + [shift, 0., 0.], initial_rot, best["q0"])
                if q_lineup is not None:
                    best.setdefault("lineups", {})[shift] = dict(joints=q_lineup.tolist(), clear=clearances())
        rows.append(dict(park=[round(float(v), 4) for v in (x, y, front[2] - park_z)],
                         depth=depth, height=height, **best))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--depth", nargs="+", type=float, default=[0., .008, .020])
    parser.add_argument("--height", nargs="+", type=float, default=[0., .035])
    parser.add_argument("--lag", type=float, default=65.)
    parser.add_argument("--target", type=int, default=94)
    parser.add_argument("--guard", type=float, default=6.)
    parser.add_argument("--xmin", type=float, default=.45)
    parser.add_argument("--xmax", type=float, default=.75)
    parser.add_argument("--ymin", type=float, default=-.2)
    parser.add_argument("--ymax", type=float, default=.2)
    parser.add_argument("--step", type=float, default=.05)
    parser.add_argument("--include-path", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(args.model, args.depth, args.height, args.lag, args.target, args.guard,
                         args.xmin, args.xmax, args.ymin, args.ymax, args.step, args.include_path), indent=2))
