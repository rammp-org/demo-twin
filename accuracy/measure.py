"""Score manually identified visible segments against the generated kitchen geometry."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


COLORS = dict(door=(242, 100, 45), bar=(33, 230, 250), cabinet=(38, 210, 80), strip=(0, 180, 240), body=(230, 90, 225))


def line_points(a, b, count=12):
    return np.linspace(a, b, count)


def edges(bounds, handle_straight_m):
    """Named geometric edges in the fridge frame. Coordinates are from generated mesh extents."""
    def front(b, x=None):
        lo, hi = b
        x = hi[0] if x is None else x
        return np.array([[x, lo[1], lo[2]], [x, hi[1], lo[2]], [x, hi[1], hi[2]], [x, lo[1], hi[2]]])

    def rect(name, corners):
        return {f"{name}.{side}": np.stack((corners[i], corners[(i + 1) % 4]))
                for i, side in enumerate(("bottom", "free", "top", "hinge"))}

    slab, trim = np.asarray(bounds["door_slab"]), np.asarray(bounds["door_trim"])
    outline = np.array((slab[0], trim[1]))
    lines = rect("door", front(outline, x=slab[1, 0]))
    lines["door.top"] = front(trim)[[2, 3]]
    substitutes = {
        "cabinet_left": "taped_left_front_stile",
        "cabinet_right": "taped_right_front_stile",
        "cabinet_rail": "taped_top_front_strip",
        "support": "taped_bottom_front_strip",
    }
    for legacy, cad in substitutes.items():
        visible_face = front(bounds[cad] if cad in bounds else bounds[legacy])
        lines.update(rect("cabinet." + legacy, visible_face))
        lines.update(rect("strip." + legacy, visible_face))
    for part_name in ("case_left_side", "case_right_side", "case_shelf_3"):
        if part_name in bounds:
            lines.update(rect("cabinet." + part_name, front(bounds[part_name])))
    if "case_shelf_3" not in bounds:
        lines.update(rect("cabinet.case_shelf_3", front(bounds["cabinet_rail"])))
    lines.update(rect("body", front(bounds["carcass"])))
    lo, hi = np.asarray(bounds["handle_bar"])
    centre = (lo + hi) / 2
    centre[0] = hi[0]
    dz = np.array([0, 0, handle_straight_m / 2])
    lines["bar.axis"] = np.stack((centre - dz, centre + dz))
    return lines


def project(points, T, K, D, distortion_model):
    transform = np.linalg.inv(T)
    p = np.asarray(points) @ transform[:3, :3].T + transform[:3, 3]
    zero = np.zeros(3)
    if not len(D) or not np.any(D):
        uvw = p @ K.T
        return uvw[:, :2] / uvw[:, 2, None], p[:, 2]
    if distortion_model == "equidistant":
        uv = cv2.fisheye.projectPoints(p[:, None, :], zero, zero, K, D)[0][:, 0]
    elif distortion_model in ("plumb_bob", "rational_polynomial"):
        uv = cv2.projectPoints(p, zero, zero, K, D)[0][:, 0]
    else:
        raise ValueError(f"Unsupported CameraInfo distortion model {distortion_model}")
    return uv, p[:, 2]


def registration(T, angles):
    """Yaw/pitch in optical coordinates. The optical centre and roll are held fixed."""
    corrected = T.copy()
    corrected[:3, :3] = T[:3, :3] @ Rotation.from_euler("yx", angles, degrees=True).as_matrix()
    return corrected


def project_edge(points, T, intrinsics):
    vertices = np.array(points, copy=True)
    z = (vertices - T[:3, 3]) @ T[:3, 2]
    near = 0.03
    if z.max() <= near:
        raise ValueError("model edge is behind the near plane")
    if z.min() < near:
        i = z.argmin()
        vertices[i] += (near - z[i]) / (z[1 - i] - z[i]) * (vertices[1 - i] - vertices[i])
    return project(line_points(*vertices, count=25), T, *intrinsics)


def line_errors(observed, projected, depth, K, endpoint_check=False):
    target = line_points(*observed)
    a, b = projected[:-1], projected[1:]
    d = b - a
    to_target = target[:, None, :] - a
    alpha = (to_target * d).sum(axis=-1) / (d * d).sum(axis=-1).clip(1e-10)
    foot = alpha.clip(0, 1) if endpoint_check else alpha
    error = to_target - d * foot[..., None]
    # Use the finite segment to choose the relevant local tangent (distortion can curve an edge).
    nearest = ((to_target - d * alpha.clip(0, 1)[..., None]) ** 2).sum(axis=-1).argmin(axis=1)
    i = np.arange(len(target))
    f = alpha[i, nearest].clip(0, 1)
    back_to_camera = 1 / ((1 - f) / depth[nearest] + f / depth[nearest + 1])
    diff = error[i, nearest]
    return np.linalg.norm(diff, axis=1), 100 * back_to_camera * np.linalg.norm(diff / [K[0, 0], K[1, 1]], axis=1)


def summary(residuals):
    return dict(n=len(residuals), mean=float(np.mean(residuals)), rms=float(np.sqrt(np.mean(np.square(residuals)))),
                p95=float(np.percentile(residuals, 95)))


def ray_box(rays, origin, lo, hi):
    with np.errstate(divide="ignore", invalid="ignore"):
        intersections1 = (lo - origin) / rays
        intersections2 = (hi - origin) / rays
    enter = np.maximum.reduce(np.minimum(intersections1, intersections2), axis=1)
    leave = np.minimum.reduce(np.maximum(intersections1, intersections2), axis=1)
    return np.where((leave >= enter) & (enter > 0.03), enter, np.inf)


def depth_metrics(raw, T, intrinsics, patches, bounds):
    """Compare only pixels in annotated regions to the named generated geometry.

    The camera ray uses unit optical z, so the predicted intersection parameter is the
    rectified optical depth in metres. Eroded rectangles should sit away from boundaries.
    """
    K, D, model = intrinsics
    inv_K = np.linalg.inv(K)
    result = {}
    for name, patch in patches.items():
        x0, y0, x1, y1 = patch["roi"]
        y, x = np.mgrid[y0:y1, x0:x1]
        p = np.column_stack((x.ravel(), y.ravel())).astype(float)
        if np.any(D):
            undistort = cv2.fisheye.undistortPoints if model == "equidistant" else cv2.undistortPoints
            norm = undistort(p[:, None, :], K, D)[:, 0]
            directions = np.column_stack((norm, np.ones(len(norm))))
        else:
            directions = np.column_stack((p, np.ones(len(p)))) @ inv_K.T
        rays = directions @ T[:3, :3].T
        predictions = []
        for part in patch["parts"]:
            lo, hi = bounds[part]
            predictions.append(ray_box(rays, T[:3, 3], lo, hi))
        z_model = np.min(predictions, axis=0)
        z_real = raw[y, x].ravel()
        hit = np.isfinite(z_model)
        valid_depth = np.isfinite(z_real) & (z_real > 0.18) & (z_real < 3.5)
        ok = hit & valid_depth
        row = dict(n=int(ok.sum()), roi_pixels=len(ok), model_hits=int(hit.sum()),
                   measured_in_range=int(valid_depth.sum()), considered_trustworthy=patch["trusted"])
        if np.any(hit):
            row["model_z_m_median"] = float(np.median(z_model[hit]))
        if np.any(ok):
            delta = 100 * (z_real[ok] - z_model[ok])
            row.update(dict(signed_median_cm=float(np.median(delta)), abs_p95_cm=float(np.percentile(abs(delta), 95)),
                            rmse_cm=float(np.sqrt(np.mean(delta * delta)))))
        result[name] = row
    return result


def arc_metrics(samples, world_T_arm, bar_axis, node_arc):
    if len(samples) < 15:
        return None
    t, positions = samples[:, 0], samples[:, 1:]
    xyz = positions @ world_T_arm[:3, :3].T + world_T_arm[:3, 3]
    xy = xyz[:, :2]
    angle = np.degrees(np.unwrap(np.arctan2(xy[:, 1], xy[:, 0])))
    arm_T_world = np.linalg.inv(world_T_arm)
    model_hinge_arm = (arm_T_world @ [0, 0, 0, 1])[:2]
    fits = {}
    for threshold in (0, 1, 3, 8):
        mask = (np.abs(angle - angle[0]) >= threshold) & (t < t[-1] - 0.1)
        use = xy[mask]
        if len(use) < 15:
            continue
        from_model = np.linalg.norm(use, axis=1)
        radius = np.median(from_model)

        def residual(params):
            return np.linalg.norm(use - params[:2], axis=1) - params[2]

        fit = least_squares(residual, [0., 0., radius], loss="soft_l1", f_scale=0.003).x
        arm_fit = arm_T_world @ [fit[0], fit[1], 0, 1]
        fits[threshold] = dict(
            n=int(mask.sum()), angle_span_deg=float(np.ptp(angle[mask])), fitted_hinge_arm_xy_m=arm_fit[:2].tolist(),
            pivot_delta_cm=float(100 * np.linalg.norm(fit[:2])),
            model_axis_tool_radius_cm=float(100 * radius), fitted_tool_radius_cm=float(100 * fit[2]),
            fixed_axis_radial_rms_cm=summary(100 * (from_model - radius))["rms"],
            fitted_axis_radial_rms_cm=summary(100 * residual(fit))["rms"],
            z_travel_cm=float(np.ptp(xyz[mask, 2]) * 100),
        )
    if node_arc:
        node_arc = {**node_arc, "pivot_delta_cm": float(100 * np.linalg.norm(
            np.asarray(node_arc["hinge_arm_xy_m"]) - model_hinge_arm))}
    return dict(model_hinge_arm_xy_m=model_hinge_arm.tolist(), fits_by_excluded_deg=fits, node_arc=node_arc,
                model_bar_front_radius_cm=float(100 * np.linalg.norm(bar_axis[0, :2])))


def color(key):
    return COLORS[key.split(".")[0]]


def panel(source, title):
    a = cv2.copyMakeBorder(source, 34, 0, 0, 0, cv2.BORDER_CONSTANT, value=(28, 28, 28))
    cv2.putText(a, title, (9, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (240, 240, 240), 1, cv2.LINE_AA)
    return a


def overlay(rgb, marked, views, output):
    observed = rgb.copy()
    for name, label in marked.items():
        cv2.line(observed, *np.round(label["pixels"]).astype(int), color(name), 2, cv2.LINE_AA)
    panels = [panel(observed, "Real RGB | annotated visible edges")]
    for name, render in views.items():
        image = np.full(rgb.shape, (35, 35, 35), dtype=np.uint8)
        for key, path in render.items():
            cv2.polylines(image, [np.round(path).astype(np.int32)], False, color(key), 2, cv2.LINE_AA)
        panels.append(panel(image, f"Projected model | {name}"))
    cv2.imwrite(str(output), cv2.hconcat(panels), [cv2.IMWRITE_JPEG_QUALITY, 87])


def compare(sample_dir, annotations, metadata, parts, out):
    sample = json.loads((sample_dir / "samples.json").read_text())
    mark = json.loads(annotations.read_text())
    if sample["bag"] != mark["bag"]:
        raise ValueError("Annotations are specific to the recorded bag and frame stamps")
    kitchen = json.loads(metadata.read_text())
    world_T_arm = np.asarray(kitchen["world_T_arm_mount"])
    manifest = json.loads(parts.read_text())
    bounds = {p["name"].removeprefix("fridge_"): (p["lo"], p["hi"]) for p in manifest["parts"]}
    for legacy, cad in (("cabinet_right", "taped_right_front_stile"),
                        ("cabinet_left", "taped_left_front_stile")):
        if cad in bounds:
            bounds[legacy] = bounds[cad]
    if "door_slab" not in bounds:
        raise ValueError("No fridge door_slab in generated manifest")
    lines = edges(bounds, kitchen["fridge_taped"]["handle_straight_length_m"])
    results = dict(bag=sample["bag"], views={})
    out.mkdir(parents=True, exist_ok=True)
    fitted_angles = None

    for label, checks in mark["frames"].items():
        frame = sample["frames"][label]
        if abs(frame["stamp"] - checks["stamp"]) > 0.002:
            raise ValueError(f"{label} differs from the annotation timestamp")
        name = frame["camera"]
        camera = sample["cameras"][name]
        K, D = [np.asarray(camera[k]) for k in ("K", "D")]
        intrinsics = K, D, camera["distortion_model"]
        bag_pose = (world_T_arm @ np.asarray(frame["arm_mount_T_optical"])
                    if "arm_mount_T_optical" in frame else None)
        if name == "scene_camera":
            configured_pose = world_T_arm @ np.asarray(kitchen["arm_mount_T_scene_optical"])
        else:
            configured_pose = world_T_arm @ np.asarray(frame["arm_mount_T_eef"]) @ np.asarray(kitchen["eef_T_wrist_optical"])
        edges_seen = checks["edges"]
        rgb = cv2.imread(str(sample_dir / (label + ".jpg")))
        z_real = np.load(sample_dir / (label + "_depth_m.npy")) if checks.get("depth") else None
        poses = {"calibrated": configured_pose}
        if checks.get("register"):
            # Fit only door line offsets on the reference frame. Keep handle, cabinet and body out of the fit.
            fitting = {key: val for key, val in edges_seen.items() if key.startswith("door.")}
            def cost(angles):
                pose = registration(configured_pose, angles)
                residuals = []
                for key, val in fitting.items():
                    projected, depth = project_edge(lines[key], pose, intrinsics)
                    residuals.extend(line_errors(val["pixels"], projected, depth, K, val.get("endpoints", False))[0])
                return residuals
            fitted_angles = least_squares(cost, [0., 0.], bounds=(-10., 10.), loss="soft_l1", f_scale=3.).x
            results["scene_yaw_pitch_fit_deg"] = fitted_angles.tolist()
        if checks.get("register") or (name == "scene_camera" and fitted_angles is not None):
            poses["door-registered"] = registration(configured_pose, fitted_angles)
        metrics, overlays = {}, {}
        for variant, pose in poses.items():
            by_feature, predictions, by_edge = {}, {}, {}
            for key, val in edges_seen.items():
                path, z = project_edge(lines[key], pose, intrinsics)
                predictions[key] = path
                pixels, cm = line_errors(val["pixels"], path, z, K, val.get("endpoints", False))
                by_edge[key] = dict(px=summary(pixels), cm=summary(cm))
                item = by_feature.setdefault(key.split(".")[0], ([], []))
                item[0].extend(pixels)
                item[1].extend(cm)
            metrics[variant] = dict(
                edges=by_edge,
                features={feature: dict(px=summary(pix), cm=summary(cm)) for feature, (pix, cm) in by_feature.items()},
                depth=depth_metrics(z_real, pose, intrinsics, checks["depth"], bounds) if z_real is not None else {},
            )
            if variant == "door-registered":
                ref = lines["bar.axis"].mean(axis=0)[None, :]
                old_uv, old_z = project(ref, configured_pose, *intrinsics)
                new_uv, _ = project(ref, pose, *intrinsics)
                delta = new_uv - old_uv
                metrics[variant]["shift_at_bar_px"] = float(np.linalg.norm(delta))
                metrics[variant]["shift_at_bar_cm"] = float(100 * old_z[0] * np.linalg.norm(delta / [K[0, 0], K[1, 1]]))
            overlays[variant] = predictions
        view = dict(stamp=frame["stamp"], variants=metrics)
        if bag_pose is not None:
            delta = np.linalg.inv(configured_pose) @ bag_pose
            view.update(joints=frame["joints"], sync_ms=1000 * (frame["depth_stamp"] - frame["stamp"]),
                        joint_offset_ms=1000 * (frame["joint_stamp"] - frame["stamp"]),
                        rotation_from_bag_deg=float(np.degrees(Rotation.from_matrix(delta[:3, :3]).magnitude())),
                        translation_from_bag_mm=float(np.linalg.norm(delta[:3, 3]) * 1000))
        results["views"][label] = view
        overlay(rgb, edges_seen, overlays, out / f"{label}_projection.jpg")
    if (sample_dir / "tool_arc.npz").is_file():
        results["tool_arc"] = arc_metrics(np.load(sample_dir / "tool_arc.npz")["samples"], world_T_arm,
                                          lines["bar.axis"], sample.get("node_arc"))
    (out / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    print(out / "metrics.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("samples", type=Path)
    p.add_argument("annotations", type=Path)
    p.add_argument("--kitchen", type=Path, required=True)
    p.add_argument("--parts", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    compare(args.samples, args.annotations, args.kitchen, args.parts, args.out)
