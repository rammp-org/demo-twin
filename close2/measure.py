"""Replay cyclic plant states for phase-specific link clearance and contact force."""

import argparse
import json
from pathlib import Path
import re
import struct

import mujoco as mj
import numpy as np


PHASES = (
    "outside the open door",
    "enter the outer face",
    "press the outer face to shut",
    "straight off the closed face",
    "back to the starting joints",
    "withdraw from the stopped close",
    "return home after stopped close",
)
TIMESTAMP = re.compile(r"\[INFO\] \[(\d+\.\d+)\] \[fridge\]: (.+): 1 leg\(s\), (\d+\.\d+) s, one trajectory")
TERMINAL = re.compile(r"\[INFO\] \[(\d+\.\d+)\] \[fridge\]: (.+): (?:done, tool|STOPPED)")


def phase_windows(run, trace):
    # The render wire uses host wall time and simulation time in the same
    # packet. The trace's wall-time column follows the host monotonic clock.
    render = (run / "render-scene.bin").read_bytes()
    _, wall_ns, sim_t = struct.unpack_from("<QQd", render)
    idx = int(np.argmin(abs(trace[:, 0] - sim_t)))
    epoch = wall_ns / 1e9 - float(trace[idx, 1])
    log = (run / "fridge.log").read_text()
    completed = [(label, float(stamp) - epoch) for stamp, label in TERMINAL.findall(log)]
    windows = []
    for stamp, label, duration in TIMESTAMP.findall(log):
        if label in PHASES:
            start = float(stamp) - epoch
            end = next((t for phase, t in completed if phase == label and t > start), start + float(duration))
            windows.append((label, start, end))
    return windows


def measure(run, stride):
    model = mj.MjModel.from_xml_path((run / "model.path").read_text().strip())
    data = mj.MjData(model)
    names = [model.geom(i).name or model.body(model.geom_bodyid[i]).name for i in range(model.ngeom)]
    mount = model.body("arm_mount").id
    arm_bodies = {mount}
    for body in range(mount + 1, model.nbody):
        if model.body_parentid[body] in arm_bodies:
            arm_bodies.add(body)
    arm = [i for i in range(model.ngeom) if model.geom_bodyid[i] in arm_bodies and model.geom_contype[i]]
    slab = [i for i, name in enumerate(names) if name == "door_slab"]
    bar = [i for i, name in enumerate(names) if name.startswith("handle_") and model.geom_contype[i]]
    if not arm or not slab or not bar:
        raise ValueError("the model needs physical arm, slab and bar geoms")
    trace_file = np.load(run / "trace.npz")
    trace = trace_file["trace"]
    force = np.linalg.norm(np.load(run / "hand.npz")["contact_n"], axis=1)
    if len(force) != len(trace):
        raise ValueError("trace and force channels have different sample counts")
    result = {}
    for phase, start, end in phase_windows(run, trace):
        select = np.flatnonzero((trace[:, 1] >= start) & (trace[:, 1] <= end))
        if not len(select):
            continue
        distances = {i: np.full(2, np.inf) for i in arm}
        pos = trace_file["qpos"]
        for k in select[::stride]:
            data.qpos[:] = pos[k]
            mj.mj_fwdPosition(model, data)
            for j, obstacle in enumerate((slab, bar)):
                for i in arm:
                    gap = min(mj.mj_geomDistance(model, data, i, g, 2., None) for g in obstacle)
                    distances[i][j] = min(gap, distances[i][j])
        result[phase] = dict(
            clearance_mm={names[i]: [float(v) * 1000. for v in distances[i]] for i in arm},
            peak_hand_force_n=float(force[select].max()),
            measured_door_deg=[float(trace[select[0], 32]), float(trace[select[-1], 32])],
        )
    return dict(phases=result, peak_hand_force_n=float(force.max()), sample_stride=stride)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("--stride", type=int, default=5)
    args = cli.parse_args()
    print(json.dumps(measure(args.run, args.stride), indent=2))
