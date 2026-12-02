"""Locate physical hand-to-slab contacts in the rotating panel frame."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

import mujoco as mj
import numpy as np


def measure(run):
    model = mj.MjModel.from_xml_path((run / "model.path").read_text().strip())
    data = mj.MjData(model)
    slab = model.geom("door_slab").id
    panel = int(model.geom_bodyid[slab])
    hands = {
        i: model.geom(i).name or model.body(model.geom_bodyid[i]).name
        for i in range(model.ngeom)
        if (model.geom(i).name or model.body(model.geom_bodyid[i]).name).startswith("2f85")
    }
    rows = defaultdict(list)
    with np.load(run / "trace.npz") as source:
        trace, qpos = source["trace"], source["qpos"]
    for state, joints in zip(trace, qpos, strict=True):
        data.qpos[:] = joints
        mj.mj_fwdPosition(model, data)
        for contact in data.contact:
            a, b = map(int, contact.geom)
            if b == slab:
                a, b = b, a
            if a != slab or b not in hands or contact.dist > 0:
                continue
            local = data.xmat[panel].reshape(3, 3).T @ (contact.pos - data.xpos[panel])
            rows[hands[b]].append((float(state[32]), *local[1:] * 1000.))
    result = {}
    for name, positions in sorted(rows.items()):
        positions = np.array(positions)
        result[name] = dict(
            contact_points=len(positions),
            angle_deg=[float(positions[:, 0].min()), float(positions[:, 0].max())],
            hinge_u_mm=np.quantile(positions[:, 1], [0., .5, 1.]).tolist(),
            height_mm=np.quantile(positions[:, 2], [0., .5, 1.]).tolist(),
        )
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run", type=Path)
    print(json.dumps(measure(ap.parse_args().run), indent=2))
