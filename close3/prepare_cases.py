"""Stage CLOSE3 cases beside the archived CLOSE2 inputs on the twin host."""

import argparse
from copy import deepcopy
from pathlib import Path
import xml.etree.ElementTree as ET

import yaml


SENSITIVITY = ("blocked", "ajar", "rebound", "occluder", "occluder-home", "seal-0.5", "seal-1.5", "capture-2", "friction-1.5")
KEEP_INPUT = ("door.json", "start.json", "look.json")
MODEL = ("kitchen.xml", "kitchen.json", "mesh", "ramms")


def links(target, source, names):
    target.mkdir(exist_ok=True)
    for name in names:
        destination = target / name
        if not destination.exists() and not destination.is_symlink():
            destination.symlink_to(source / name)


def stage_grid(cases, default):
    for depth in (0, 2, 4):
        cfg = yaml.safe_load((cases / f"kitchen-{depth:02d}.yaml").read_text())
        cfg["chair"]["gripper_mount_in_bracelet_m"] = default["chair"]["gripper_mount_in_bracelet_m"]
        (cases / f"close3-kitchen-{depth:02d}.yaml").write_text(yaml.safe_dump(cfg))
    for name in (cases / "matrix.txt").read_text().splitlines():
        target = cases / f"close3-grid-{name}"
        links(target, cases / name, KEEP_INPUT)
        depth = int(name[1:3])
        (target / "kitchen.config").write_text(f"{cases / f'close3-kitchen-{depth:02d}.yaml'}\n")


def stage_fixed(cases):
    for depth in (0, 2, 4):
        source = cases / f"close2-grip1-nominal-{depth}"
        links(cases / f"close3-nominal-{depth}", source, (*KEEP_INPUT, *MODEL))

    nominal = cases / "close2-grip1-nominal-0"
    links(cases / "close3-wrong-angle", nominal, MODEL)
    links(cases / "close3-wrong-angle", cases / "close2-wrong-angle", KEEP_INPUT)
    shifted = cases / "close3-shifted"
    links(shifted, cases / "close2-shifted", KEEP_INPUT)
    # Let the launcher generate this plant at the shifted look with GRIP1.
    (shifted / "kitchen.config").write_text(f"{cases / 'close3-kitchen-00.yaml'}\n")

    for fault in SENSITIVITY:
        reference = cases / f"close2-{fault}"
        target = cases / f"close3-{fault}"
        links(target, reference, KEEP_INPUT)
        links(target, nominal, ("kitchen.json", "mesh", "ramms"))
        original = ET.parse(reference / "kitchen.xml")
        plant = ET.parse(nominal / "kitchen.xml")
        joint = original.find(".//joint[@name='fridge_hinge']")
        plant.find(".//joint[@name='fridge_hinge']").set("range", joint.get("range"))
        injection = original.find(".//text[@name='close2_fault']")
        if injection is not None:
            custom = plant.find("custom")
            if custom is None:
                custom = ET.SubElement(plant.getroot(), "custom")
            custom.append(deepcopy(injection))
        occluder = original.find(".//body[@name='close2_occluder']")
        if occluder is not None:
            plant.find("worldbody").append(deepcopy(occluder))
            for key in plant.findall("keyframe/key"):
                if "qpos" in key.attrib:
                    key.set("qpos", key.get("qpos") + " 0 0 -5 1 0 0 0")
                if "qvel" in key.attrib:
                    key.set("qvel", key.get("qvel") + " 0 0 0 0 0 0")
        plant.write(target / "kitchen.xml", encoding="unicode")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("defaults", type=Path)
    args = parser.parse_args()
    cases = args.cases.resolve()
    stage_grid(cases, yaml.safe_load(args.defaults.read_text()))
    stage_fixed(cases)
