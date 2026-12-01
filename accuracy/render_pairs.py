"""Render real/MuJoCo RGB and optical-depth pairs at each recorded closed-door pose."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "env"))
from camera import Cameras, mj
from state import apply


def depth_image(depth_m, upper=1.6):
    # Keep the same scale in both halves. White is near, black is missing or beyond the scale.
    value = np.where(depth_m > 0, 1 - depth_m / upper, 0)
    return Image.fromarray(np.uint8(255 * value.clip(0, 1))).convert("RGB")


def comparison(out, left, right, title_left, title_right):
    width, height = left.size
    canvas = Image.new("RGB", (2 * width, height + 34), (28, 28, 28))
    canvas.paste(left, (0, 34))
    canvas.paste(right, (width, 34))
    draw = ImageDraw.Draw(canvas)
    draw.text((10, 12), title_left, fill=(240, 240, 240))
    draw.text((width + 10, 12), title_right, fill=(240, 240, 240))
    canvas.save(out, quality=88)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("samples", type=Path)
    p.add_argument("--build", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--labels", nargs="*", help="Render only the listed sample labels")
    args = p.parse_args()
    profile = json.loads((args.build / "kitchen.json").read_text())
    frame_data = json.loads((args.samples / "samples.json").read_text())
    model = mj.MjModel.from_xml_path(str(args.build / "kitchen.xml"))
    data = mj.MjData(model)
    args.out.mkdir(exist_ok=True, parents=True)
    comparisons = {}
    with Cameras(model, profile) as cameras:
        for label, frame in frame_data["frames"].items():
            if "open" in label or args.labels is not None and label not in args.labels:
                continue
            name = frame["camera"].removesuffix("_camera")
            apply(model, data, dict(arm_joints_rad=frame["joints"]))
            rgb, depth = cameras.frame(data, name)
            real = Image.open(args.samples / (label + ".jpg")).convert("RGB")
            if real.size != (rgb.shape[1], rgb.shape[0]):
                raise ValueError(f"{label}: Recorded and simulated camera sizes disagree")
            comparison(args.out / (label + "_rgb.jpg"), real, Image.fromarray(rgb),
                       f"Recorded {name} RGB", f"MuJoCo {name} RGB | recorded joints")
            z_real = np.load(args.samples / (label + "_depth_m.npy"))
            comparison(args.out / (label + "_depth.jpg"), depth_image(z_real), depth_image(depth / 1000),
                       f"Recorded {name} depth | 0-1.6 m", f"MuJoCo {name} optical depth | 0-1.6 m")
            virtual = data.camera(frame["camera"])
            mount = np.asarray(profile["world_T_arm_mount"])
            recorded = mount @ np.asarray(frame["arm_mount_T_optical"])
            optical_rotation = virtual.xmat.reshape(3, 3) @ np.diag([1, -1, -1])
            delta = recorded[:3, :3].T @ optical_rotation
            world_T_optical = np.eye(4)
            world_T_optical[:3, :3] = optical_rotation
            world_T_optical[:3, 3] = virtual.xpos
            np.savez_compressed(args.out / (label + "_sim.npz"), rgb=rgb, depth_mm=depth,
                                arm_T_optical=np.linalg.inv(mount) @ world_T_optical)
            comparisons[label] = dict(
                rigid_pose_difference_mm=float(np.linalg.norm(virtual.xpos - recorded[:3, 3]) * 1000),
                rigid_pose_difference_deg=float(np.degrees(Rotation.from_matrix(delta).magnitude())),
            )
    (args.out / "camera_fk_vs_recorded_tf.json").write_text(json.dumps(comparisons, indent=2) + "\n")


if __name__ == "__main__":
    main()
