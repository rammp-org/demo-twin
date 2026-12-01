"""Inspect the parked chair, both articulated appliances and the calibrated cameras."""
import argparse
import json
from pathlib import Path
import time

import mujoco as mj
import mujoco.viewer

from state import apply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml", type=Path)
    parser.add_argument("--state", type=Path)
    args = parser.parse_args()
    model = mj.MjModel.from_xml_path(str(args.xml))
    data = mj.MjData(model)
    apply(model, data, json.loads(args.state.read_text()) if args.state else None)
    with mujoco.viewer.launch_passive(model, data) as viewer:
        with viewer.lock():
            viewer.cam.type = mj.mjtCamera.mjCAMERA_FIXED
            viewer.cam.fixedcamid = model.camera("whole").id
            viewer.opt.geomgroup[3] = 0
            viewer.opt.geomgroup[4] = 1
            viewer.opt.sitegroup[:] = 0
        while viewer.is_running():
            viewer.sync()
            time.sleep(.03)


if __name__ == "__main__":
    main()
