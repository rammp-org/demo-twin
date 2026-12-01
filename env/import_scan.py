"""Register the visual Gen1.5 chair scan using the deployment's original arm cut."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import re

import numpy as np
import trimesh


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=Path)
    parser.add_argument("deployment", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    digest = hashlib.sha256(args.scan.read_bytes()).hexdigest()
    if digest != "ffc09b0999f9346ef14cf382914011f804ce37a2df6a5bd0eecc7c059930cbae":
        parser.error(f"Unexpected Gen1.5 scan SHA-256 {digest}")
    settings = args.deployment / "december_2026/config/robots/gen_1_5/curobo/mebot_layers.yaml"
    line = next(line for line in settings.read_text().splitlines() if "--origin " in line)
    origin = np.fromstring(re.search(r"--origin ([\d. -]+?) --cut", line)[1], sep=" ")
    cuts = [np.fromstring(values, sep=" ") for values in re.findall(r"--cut ([\d. -]+?)(?= --)", line)]
    spec = importlib.util.spec_from_file_location("scan_to_boxes", args.deployment / "scripts/scan_to_boxes.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    chair = trimesh.load(args.scan, force="mesh")
    chair.update_faces(~module.arm_faces(chair, cuts))
    chair.remove_unreferenced_vertices()
    chair.vertices = (chair.vertices - origin)[:, [1, 0, 2]] * [-.001, .001, .001]
    chair.fill_holes()
    np.savez_compressed(args.output, vertices=chair.vertices.astype("f4"), faces=chair.faces.astype("u2"))
    print(chair.bounds)


if __name__ == "__main__":
    main()
