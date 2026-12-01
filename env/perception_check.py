"""Run the current fridge depth fit with recorded SAM masks and simulated geometry masks."""
import argparse
import json
from pathlib import Path
import sys

from camera import Cameras, mj, np
from state import apply


def compare(build, capability, paths):
    sys.path[:0] = [str(capability / sub) for sub in ("shared/door_common", "capabilities/fridge")]
    from fridge.door_normal import DoorNormalError, measure_door_normal

    profile = json.loads((build / "kitchen.json").read_text())
    model = mj.MjModel.from_xml_path(str(build / "kitchen.xml"))
    data = mj.MjData(model)
    spec = profile["cameras"]["wrist"]
    K = np.asarray(spec["K"])
    arm_T_world = np.linalg.inv(profile["world_T_arm_mount"])
    arm_mount_to_optical = np.diag([1, -1, -1])
    handle_ids = [i for i in range(model.ngeom)
                  if model.geom(i).name.startswith("handle_") and model.geom(i).name.endswith("_visual")]
    rows = []

    def measure(depth, intrinsics, T, mask):
        try:
            result = measure_door_normal(depth, intrinsics, T, mask, door_standoff_m=profile["fridge_taped"]["door_face_to_bar_front_m"], hinge_direction=1)
        except DoorNormalError as error:
            return dict(error=str(error), mask_px=int(mask.sum()))
        return dict(position_m=result.position.tolist(), yaw_deg=result.yaw_deg,
                    fit_rms_mm=1000 * result.rms_m, inlier_fraction=result.inlier_fraction, mask_px=int(mask.sum()))

    with Cameras(model, profile) as cameras:
        for path in paths:
            with np.load(path, allow_pickle=False) as packet:
                apply(model, data, {"arm_joints_rad": np.asarray(packet["joints"]).reshape(-1)[:7]})
                archived_mask = packet["handle_mask"]
                real = measure(packet["depth_mm"], packet["K"], packet["base_T_cam"], archived_mask)
            pose = data.camera("wrist_camera")
            world_T_cam = np.eye(4)
            world_T_cam[:3, :3] = pose.xmat.reshape(3, 3) @ arm_mount_to_optical
            world_T_cam[:3, 3] = pose.xpos
            _, depth = cameras.frame(data, "wrist")
            renderer = cameras.renderer(spec["size"])
            renderer.enable_segmentation_rendering()
            try:
                segment = renderer.render()
            finally:
                renderer.disable_segmentation_rendering()
            mask = np.isin(segment[:, :, 0], handle_ids) & (segment[:, :, 1] == mj.mjtObj.mjOBJ_GEOM)
            simulated = measure(depth, K, arm_T_world @ world_T_cam, mask)
            with_archived_mask = measure(depth, K, arm_T_world @ world_T_cam, archived_mask)
            row = dict(packet=path.name, recorded_sam_mask=real, simulated_geometry_mask=simulated,
                       simulated_archived_mask=with_archived_mask)
            if "position_m" in real and "position_m" in simulated:
                row["delta_arm_mm"] = (1000 * (np.asarray(simulated["position_m"]) - real["position_m"])).tolist()
                row["delta_yaw_deg"] = simulated["yaw_deg"] - real["yaw_deg"]
            rows.append(row)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--capability", type=Path, required=True)
    parser.add_argument("packets", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.build, args.capability, args.packets), indent=2))


if __name__ == "__main__":
    main()
