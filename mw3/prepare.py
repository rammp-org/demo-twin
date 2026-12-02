"""Prepare an MW3 case from the corresponding MW2 generated plant."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mw1"))
from prepare import prepare


def stage(args):
    tree = ET.parse(args.source)
    mount = tree.find(".//body[@name='2f85_base_mount']")
    if mount.get("pos") != "0 0 -0.082525":
        raise ValueError(f"Expected the MW2 mount, found {mount.get('pos')}")
    # Match the kitchen.yaml change from GRIP1 for the already generated builds.
    mount.set("pos", "0 0 -0.071725")
    for asset in tree.findall("asset/*"):
        if "file" in asset.attrib:
            asset.set("file", str((args.source.parent / asset.get("file")).resolve()))
    with tempfile.TemporaryDirectory(dir=args.output.parent) as scratch:
        plant = Path(scratch) / "kitchen.xml"
        tree.write(plant)
        plant.with_suffix(".json").write_bytes(args.source.with_suffix(".json").read_bytes())
        prepare(plant, args.output, args.x, args.y, args.depth, args.target, 12, 5)

    profile = args.output / "params.yaml"
    params = yaml.safe_load(Path(__file__).with_name("hook.yaml").read_text())["/fridge"]["ros__parameters"]
    params.update(open_grasp_deeper_m=args.depth, open_hook_target_deg=args.target)
    profile.write_text(yaml.safe_dump(params))
    if args.contact_trial:
        from contact_trial import prepare as contact_trial

        model_data = args.output / "kitchen.json"
        manifest = json.loads(model_data.read_text())
        manifest["door_dynamics"]["driver"] = {}
        model_data.write_text(json.dumps(manifest))
        contact_trial(args.output, args.output / "contact", .30, True)
        # Microwave is a free hinge in both profiles. Set the friction on
        # both contact surfaces so the higher-priority geom cannot mask it.
        contact = args.output / "contact/kitchen.xml"
        tree = ET.parse(contact)
        for geom in tree.findall(".//geom"):
            name = geom.get("name", "")
            if ("2f85_" in name and "_pad" in name) or name == "microwave_handle_chrome":
                friction = geom.get("friction", ".3 .005 .0001").split()
                geom.set("friction", " ".join([".30", *friction[1:]]))
        tree.write(contact)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--x", type=float, required=True)
    parser.add_argument("--y", type=float, required=True)
    parser.add_argument("--depth", type=float, required=True)
    parser.add_argument("--target", type=float, required=True)
    parser.add_argument("--contact-trial", action="store_true")
    stage(parser.parse_args())


if __name__ == "__main__":
    main()
