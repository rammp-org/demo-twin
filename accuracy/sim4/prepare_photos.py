"""Stage the archived shared scene/wrist look and two scene end JPEGs for sim check."""
import argparse
import json
from pathlib import Path
from shutil import copyfile
import sys

import mujoco as mj
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "env"))
from state import apply, from_arm_log


def stage(images, raw_arm, build, out):
    out.mkdir(parents=True, exist_ok=True)
    sources = {"shared_start": "scene-1149.jpg",
               "r1_end": "open-101/after-scene_camera.jpg",
               "r2_end": "open-102/after-scene_camera.jpg",
               "wrist_start": "look-1157-wrist.jpg"}
    labels = json.loads(Path(__file__).with_name("today-annotations.json").read_text())
    profile = json.loads((build / "kitchen.json").read_text())
    model = mj.MjModel.from_xml_path(str(build / "kitchen.xml"))
    data = mj.MjData(model)
    apply(model, data, from_arm_log(raw_arm))
    arm_pose, eef_pose = [data.body(name) for name in ("arm_mount", "arm_end_effector_link")]
    R = arm_pose.xmat.reshape(3, 3)
    arm_T_eef = np.eye(4)
    arm_T_eef[:3, :3] = R.T @ eef_pose.xmat.reshape(3, 3)
    arm_T_eef[:3, 3] = R.T @ (eef_pose.xpos - arm_pose.xpos)
    frames = {}
    for label, photo in sources.items():
        copyfile(images / photo, out / (label + ".jpg"))
        frame = dict(camera="scene_camera", stamp=labels["frames"][label]["stamp"])
        if label == "wrist_start":
            frame.update(camera="wrist_camera", arm_mount_T_eef=arm_T_eef.tolist())
        frames[label] = frame
    cameras = {name + "_camera": dict(K=spec["K"], D=[], distortion_model="plumb_bob")
               for name, spec in profile["cameras"].items()}
    (out / "samples.json").write_text(json.dumps(dict(bag=labels["bag"], cameras=cameras, frames=frames),
                                                 indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", type=Path)
    parser.add_argument("arm", type=Path)
    parser.add_argument("build", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    stage(args.photos, args.arm, args.build, args.out)
