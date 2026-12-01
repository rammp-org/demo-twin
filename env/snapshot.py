#!/usr/bin/env python3
"""Render calibrated camera RGB-D and overview stills from a generated scene."""
import argparse
import json
import math
from pathlib import Path

from camera import Cameras, mj
from PIL import Image
from state import apply


def snapshot(build, output, state=None):
    profile = json.loads((build / "kitchen.json").read_text())
    model = mj.MjModel.from_xml_path(str(build / "kitchen.xml"))
    data = mj.MjData(model)
    apply(model, data, state)
    output.mkdir(parents=True, exist_ok=True)
    with Cameras(model, profile) as cameras:
        for name in profile["cameras"]:
            rgb, depth = cameras.frame(data, name)
            Image.fromarray(rgb).save(output / (name + "_rgb.png"))
            Image.fromarray(depth).save(output / (name + "_depth_mm.png"))
        views = {"whole": ((profile.get("whole_view") or profile["room_layout_placeholder"]["whole_view"]), None)}
        for station in ("fridge", "microwave"):
            manifest = json.loads(Path(profile["manifests"][station]).read_text())
            views.update({name: (spec, manifest["hinge_joint"])
                          for name, spec in manifest["views"].items()})
        for name, (spec, hinge) in views.items():
            if hinge and state is None:
                for joint in ("fridge_hinge", "microwave_hinge"):
                    data.joint(joint).qpos[:] = math.radians(spec["door_deg"] if joint == hinge else 0)
                mj.mj_forward(model, data)
            renderer = cameras.renderer(spec["size"])
            # Hide the chair from the station-specific reference photographs.
            options = cameras.options
            options.geomgroup[4] = int(name == "whole")
            renderer.update_scene(data, camera=name, scene_option=options)
            Image.fromarray(renderer.render()).save(output / (name + ".jpg"), quality=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--state", type=Path)
    args = parser.parse_args()
    snapshot(args.build, args.out, json.loads(args.state.read_text()) if args.state else None)


if __name__ == "__main__":
    main()
