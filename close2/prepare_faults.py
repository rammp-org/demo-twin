"""Stage fault inputs beside the original CLOSE1 grid without changing those cases."""

import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


def stage(root, name, physical, saved):
    target = root / name
    target.mkdir(exist_ok=True)
    for filename in ("kitchen.xml", "kitchen.json", "look.json"):
        (target / filename).unlink(missing_ok=True)
        (target / filename).symlink_to(physical / filename)
    for filename in ("start.json", "door.json"):
        (target / filename).write_bytes(((physical if filename == "start.json" else saved) / filename).read_bytes())
    return target


def measured_bay_registration(target, original, physical):
    """Reproduce a bay survey for a test of the same park at another setback.

    Keep the door and handle registration. Only the physical cabinet box
    centres move in case generation. The CAD world x axis points outward
    while the saved profile's depth coordinate points toward the fridge.
    """
    base_xml = ET.parse(original / "kitchen.xml")
    new_xml = ET.parse(physical / "kitchen.xml")
    door = json.loads((target / "door.json").read_text())
    for box in door["cabinet_bay"]:
        path = f".//geom[@name='{box['name']}']"
        before, after = base_xml.find(path), new_xml.find(path)
        if before is None or after is None:
            continue
        dx = float(after.get("pos").split()[0]) - float(before.get("pos").split()[0])
        box["position"][0] -= dx
    (target / "door.json").write_text(json.dumps(door, indent=2) + "\n")


def main(root):
    nominal = root / "d00-x+0-y+0-yaw+0-a94"
    shifted = root / "d00-x+3-y+0-yaw+0-a94"
    stage(root, "close2-shifted", shifted, nominal)
    wrong_angle = stage(root, "close2-wrong-angle", nominal, nominal)
    start = json.loads((wrong_angle / "start.json").read_text())
    start["door_deg"]["fridge_hinge"] -= 10
    (wrong_angle / "start.json").write_text(json.dumps(start) + "\n")

    for name, angle in (("blocked", 30.), ("ajar", 4.)):
        target = stage(root, f"close2-{name}", nominal, nominal)
        plant = ET.parse(target / "kitchen.xml")
        hinge = plant.find(".//joint[@name='fridge_hinge']")
        _, upper = hinge.attrib["range"].split()
        hinge.set("range", f"{math.radians(angle)} {upper}")
        # The XML's look keyframe starts with the door at zero. The
        # cyclic plant applies its own start.json before the first tick.
        (target / "kitchen.xml").unlink()
        plant.write(target / "kitchen.xml", encoding="unicode")


    for name in ("rebound", "occluder", "occluder-home", "seal-0.5", "seal-1.5", "capture-2", "friction-1.5"):
        target = stage(root, f"close2-{name}", nominal, nominal)
        plant = ET.parse(target / "kitchen.xml")
        custom = plant.find("custom")
        if custom is None:
            custom = ET.SubElement(plant.getroot(), "custom")
        ET.SubElement(custom, "text", name="close2_fault", data=name)
        if name in ("occluder", "occluder-home"):
            # The visual scene starts clear. This free body has no physical
            # contacts and is moved in front of the door after withdrawal.
            world = plant.find("worldbody")
            body = ET.SubElement(world, "body", name="close2_occluder", pos="0 0 -5", gravcomp="1")
            ET.SubElement(body, "freejoint", name="close2_occluder_free")
            ET.SubElement(body, "geom", name="close2_occluder", type="box", size=".008 .145 .24",
                          rgba=".4 .5 .7 1", group="2", contype="0", conaffinity="0", mass="1")
            for key in plant.findall("keyframe/key"):
                if "qpos" in key.attrib:
                    key.set("qpos", key.get("qpos") + " 0 0 -5 1 0 0 0")
                if "qvel" in key.attrib:
                    key.set("qvel", key.get("qvel") + " 0 0 0 0 0 0")
        (target / "kitchen.xml").unlink()
        plant.write(target / "kitchen.xml", encoding="unicode")

    for depth in (0, 2, 4):
        case = root / f"d{depth:02d}-x+0-y+0-yaw+0-a94"
        target = stage(root, f"close2-nominal-{depth}", case, case)
        measured_bay_registration(target, nominal, case)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    main(parser.parse_args().cases)
