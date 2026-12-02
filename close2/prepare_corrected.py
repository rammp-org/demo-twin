"""Stage corrected-hand cases while keeping the CLOSE2 sweep inputs immutable."""

import argparse
from pathlib import Path
import shutil

import yaml


def prepare(cases, defaults):
    correction = yaml.safe_load(defaults.read_text())["chair"]["gripper_mount_in_bracelet_m"]
    for key, depth in (("nominal-0", 0), ("nominal-2", 2), ("nominal-4", 4), ("blocked", 0)):
        source = cases / f"close2-{key}"
        target = cases / f"close2-grip1-{key}"
        target.mkdir(exist_ok=True)
        for name in ("start.json", "door.json", "look.json"):
            shutil.copyfile(source / name, target / name)
        cfg = yaml.safe_load((cases / f"kitchen-{depth:02d}.yaml").read_text())
        cfg["chair"]["gripper_mount_in_bracelet_m"] = correction
        path = target / "config.yaml"
        path.write_text(yaml.safe_dump(cfg))
        (target / "kitchen.config").write_text(f"{path.resolve()}\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cases", type=Path)
    ap.add_argument("defaults", type=Path)
    args = ap.parse_args()
    prepare(args.cases.resolve(), args.defaults)
