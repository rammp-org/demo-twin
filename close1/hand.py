"""Inspect the gripper collision shapes in the tool frame at the open jaw state."""

import argparse
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

WS13 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WS13 / "env"), str(WS13 / "accuracy" / "sim5")]
from clearance import nearest_extent
from state import apply


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    args = parser.parse_args()
    model = mj.MjModel.from_xml_path(str(args.model))
    data = mj.MjData(model)
    apply(model, data, None)
    site = data.site("arm_tool_frame")
    axes = site.xmat.reshape(3, 3).T
    for i in range(model.ngeom):
        name = model.geom(i).name or model.body(model.geom_bodyid[i]).name
        if not name.startswith("2f85") or not model.geom_contype[i]:
            continue
        centre = axes @ (data.geom_xpos[i] - site.xpos)
        lo = [c + nearest_extent(model, data, i, axis) for c, axis in zip(centre, axes)]
        hi = [c - nearest_extent(model, data, i, -axis) for c, axis in zip(centre, axes)]
        print(name, np.round(lo, 4), np.round(hi, 4))
