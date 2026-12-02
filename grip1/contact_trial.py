"""Stage an opt-in contact sensitivity trial from a generated WS13 kitchen."""
import argparse
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET


def use_pad_cad(root):
    """Keep the two existing pad collision IDs and use the round-ended pad CAD."""
    import numpy as np
    import trimesh

    assets = root.find("asset")
    parts = [
        trimesh.load_mesh(assets.find(f"mesh[@name='2f85_{name}']").get("file"))
        for name in ("pad", "silicone_pad")
    ]
    split = 18.75  # Midpoint of the stock 37.5 mm pad, in the pad's CAD frame.
    cut = [
        trimesh.intersections.mesh_plane(part, [0, 0, 1], [0, 0, split]).reshape(-1, 3)
        for part in parts
    ]
    for index, sign in enumerate((1, -1), 1):
        vertices = [part.vertices[sign * (part.vertices[:, 2] - split) >= 0] for part in parts]
        points = np.unique(np.concatenate(vertices + cut), axis=0) * .001
        hull = trimesh.Trimesh(vertices=points, process=False).convex_hull
        name = f"grip1_pad_{index}"
        ET.SubElement(assets, "mesh", name=name, vertex=" ".join(map(str, hull.vertices.ravel())),
                      face=" ".join(map(str, hull.faces.ravel())))
        for side in ("left", "right"):
            geom = root.find(f".//geom[@name='2f85_{side}_pad{index}']")
            geom.attrib.pop("pos", None)
            geom.attrib.update(type="mesh", mesh=name)


def prepare(source, output, pad_mu, pad_cad=False):
    output.mkdir(parents=True, exist_ok=True)
    if source.resolve() == output.resolve():
        raise ValueError("Use a distinct output directory to preserve the baseline model.")
    # Generated MJCF and manifest paths are absolute and refer to this source's assets.
    tree = ET.parse(source / "kitchen.xml")
    for constraint in tree.findall("equality/*"):
        if any(constraint.get(attribute, "").startswith("2f85_") for attribute in ("body1", "joint1")):
            # The cyclic driver uses 1 ms steps. MuJoCo bounds this time constant
            # to at least two steps. These constraints close the rigid linkages.
            constraint.set("solref", ".002 1")
    if pad_cad:
        use_pad_cad(tree.getroot())
    tree.write(output / "kitchen.xml", encoding="unicode")

    profile = json.loads((source / "kitchen.json").read_text())
    profile["door_dynamics"]["driver"]["pad_mu"] = pad_mu
    (output / "kitchen.json").write_text(json.dumps(profile, indent=2) + "\n")
    for filename in ("observation.json", "cabinet-world.json"):
        if (source / filename).is_file():
            shutil.copyfile(source / filename, output / filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pad-mu", type=float, default=.30)
    parser.add_argument("--pad-cad", action="store_true", help="Use the stock round-ended pad CAD")
    args = parser.parse_args()
    if not 0 < args.pad_mu < float("inf"):
        parser.error("--pad-mu must be positive and finite")
    prepare(args.source, args.output, args.pad_mu, args.pad_cad)


if __name__ == "__main__":
    main()
