#!/usr/bin/env python3
"""Convert MuJoCo cyclic state into paired BGR, millimetre depth and handle labels."""
import argparse
import json
import mmap
from pathlib import Path
import signal
import struct
import time

import mujoco as mj
import numpy as np

from physics_device import STATE_HEADER

from camera_wire import CAMERAS, FRAME_HEADER
from camera import Cameras


def shared_frame(path, width, height):
    size = FRAME_HEADER.size + 6 * width * height
    with path.open("w+b") as file:
        file.truncate(size)
        return mmap.mmap(file.fileno(), size)


def run(args):
    model = mj.MjModel.from_xml_path(str(args.model))
    data = mj.MjData(model)
    name = f"{args.view}_camera"
    profile = json.loads((args.run / "kitchen.json").read_text())
    spec = profile["cameras"][args.view]
    width, height = spec["size"]
    model.vis.global_.offwidth = max(model.vis.global_.offwidth, width)
    model.vis.global_.offheight = max(model.vis.global_.offheight, height)
    k = np.asarray(spec["K"]).ravel()
    handles = [
        i for i in range(model.ngeom)
        if model.geom(i).name.startswith(("handle_bar", "fridge_handle_bar"))
    ]
    if not handles:
        raise ValueError("no fridge handle geom found for geometric Detect")
    state = args.run / "state.bin"
    while not state.exists() or state.stat().st_size < STATE_HEADER.size + data.qpos.nbytes:
        time.sleep(.02)
    hz = dict(CAMERAS)[args.view]
    counter = 0
    with state.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as src, \
            shared_frame(args.run / f"render-{args.view}.bin", width, height) as dst, \
            Cameras(model, profile) as cameras:
        print(f"{name}: {width}x{height}, up to {hz} Hz", flush=True)
        while True:
            now = time.monotonic()
            snapshot = src[:]
            seq, stamp, sim_seconds, _ = STATE_HEADER.unpack_from(snapshot)
            if not seq or seq % 2 or seq != struct.unpack_from("<Q", src)[0]:
                time.sleep(.005)
                continue
            # While stationary, the published image is a new capture of the held simulator state.
            stamp = time.time_ns()
            data.qpos[:] = np.frombuffer(snapshot, dtype="<f8", offset=STATE_HEADER.size)
            mj.mj_forward(model, data)
            rgb, depth = cameras.frame(data, args.view)
            rgb = rgb[..., ::-1]
            depth = depth.astype("<u2", copy=False)
            renderer = cameras.renderer((width, height))
            renderer.enable_segmentation_rendering()
            ids = renderer.render()
            renderer.disable_segmentation_rendering()
            mask = np.isin(ids[..., 0], handles) & (ids[..., 1] == mj.mjtObj.mjOBJ_GEOM)
            counter += 2
            FRAME_HEADER.pack_into(dst, 0, counter - 1, stamp, sim_seconds, width, height, *k)
            dst[FRAME_HEADER.size:] = rgb.tobytes() + depth.tobytes() + mask.tobytes()
            struct.pack_into("<Q", dst, 0, counter)
            time.sleep(max(0, now + 1 / hz - time.monotonic()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("view", choices=dict(CAMERAS))
    signal.signal(signal.SIGTERM, lambda *_: exit(0))
    run(parser.parse_args())
