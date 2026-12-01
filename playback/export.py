"""Build a seekable Foxglove recording with a CPU-rendered twin on the same clock."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import cv2
from mcap.writer import Writer
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "env"), str(ROOT / "accuracy"), str(ROOT.parent / "ws11-fridge/real1")]
from alignment import align_arm_log
from bagio import reader, typestore
from camera import Cameras, mj
from jaw import Jaw, KNUCKLE
from read_bag import image_array
from state import ARM_JOINTS, apply
from stages import stage
from viz import align_sidecar

IMAGE = "sensor_msgs/msg/CompressedImage"
JOINTS = "sensor_msgs/msg/JointState"
LOG = "rcl_interfaces/msg/Log"
STRING = "std_msgs/msg/String"
VIEWS = {f"/{name}_camera/color/image_raw": name for name in ("wrist", "scene")}
LOG_LINE = re.compile(r"(\d\d:\d\d:\d\d) (DEBUG|INFO|WARNING|ERROR|CRITICAL) (.*)")
LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40, "CRITICAL": 50}


class Recording:
    def __init__(self, file):
        self.writer = Writer(file)
        self.writer.start(profile="ros2")
        self.types = typestore()
        self.channels = {}
        self.schemas = {}
        self.counts = Counter()
        self.stage = None

    def time(self, ns):
        return self.types.types["builtin_interfaces/msg/Time"](*divmod(int(ns), 10**9))

    def header(self, ns, frame=""):
        return self.types.types["std_msgs/msg/Header"](self.time(ns), frame)

    def add(self, topic, kind, ns, msg=None, raw=None, schema=None):
        if topic not in self.channels:
            if schema is None:
                definition, _ = self.types.generate_msgdef(kind, ros_version=2)
                description = ("ros2msg", definition.encode())
            else:
                description = (schema.encoding, schema.data)
            key = (kind, *description)
            if key not in self.schemas:
                self.schemas[key] = self.writer.register_schema(kind, *description)
            self.channels[topic] = self.writer.register_channel(topic, "cdr", self.schemas[key])
        if raw is None:
            raw = self.types.serialize_cdr(msg, kind)
        self.writer.add_message(self.channels[topic], int(ns), bytes(raw), int(ns))
        self.counts[topic] += 1

    def log(self, at, message, raw=None):
        self.add("/rosout", LOG, at, msg=message, raw=raw)
        label = stage(message.msg.strip())
        if label is not None and label != self.stage:
            self.add("/ws13/stage", STRING, at, self.types.types[STRING](label))
            self.stage = label

    def image(self, topic, at, header, rgb):
        ok, jpg = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR),
                               [cv2.IMWRITE_JPEG_QUALITY, 88])
        if not ok:
            raise ValueError(f"JPEG encode failed for {topic}")
        self.add(topic, IMAGE, at, self.types.types[IMAGE](header, "jpeg", jpg.ravel()))


def stamp(header):
    return header.stamp.sec * 10**9 + header.stamp.nanosec


def load_arm(bag, run, recording):
    conn = [c for c in bag.connections if c.topic == "/joint_states"]
    samples = []
    if conn:
        for c, at, raw in bag.messages(connections=conn):
            msg = bag.deserialize(raw, c.msgtype)
            values = dict(zip(msg.name, msg.position))
            angles = [values.get("arm_" + name, values.get(name)) for name in ARM_JOINTS]
            if None not in angles:
                jaw = values.get(KNUCKLE, values.get("finger_joint", 0.))
                samples.append((stamp(msg.header) or at, *angles, jaw))
            recording.add("/joint_states", JOINTS, at, raw=raw)
    elif run and (run / "arm.npz").is_file():
        with np.load(run / "arm.npz") as arm:
            times = arm["t"].astype(np.float64)
            if times[0] < 10**9:
                times += align_arm_log(bag, times, arm["ee"][:, :3])
            for t, angles, jaw in zip(times, arm["joints"], arm["gripper"]):
                at = round(t * 10**9)
                samples.append((at, *angles, jaw))
                msg = recording.types.types[JOINTS](
                    recording.header(at), [*ARM_JOINTS, KNUCKLE],
                    np.asarray([*angles, jaw], dtype=np.float64), np.empty(0), np.empty(0))
                recording.add("/joint_states", JOINTS, at, msg=msg)
    if not samples:
        raise ValueError("Missing arm samples. Use a full bag or a node bag beside arm.npz.")
    data = np.asarray(sorted(samples))
    return data[:, 0], np.unwrap(data[:, 1:8], axis=0), data[:, 8]


def console_log(run, bag, recording):
    if not run or not (run / "console.log").is_file():
        return
    start = datetime.fromtimestamp(bag.start_time // 10**9, timezone.utc)
    for line in (run / "console.log").read_text().splitlines():
        match = LOG_LINE.fullmatch(line)
        if match:
            h, m, s = map(int, match[1].split(":"))
            ts = int(start.replace(hour=h, minute=m, second=s).timestamp())
            diff = ts - bag.start_time // 10**9
            ts -= round(diff / 86400) * 86400
            ns = ts * 10**9
            msg = recording.types.types[LOG](recording.time(ns), LEVELS[match[2]],
                                             "fridge", match[3], "", "", 0)
            recording.log(ns, msg)


def export(args):
    profile = json.loads(args.model.with_suffix(".json").read_text())
    model = mj.MjModel.from_xml_path(str(args.model))
    data = mj.MjData(model)
    jaw_model = Jaw(model)
    with args.output.open("wb") as file, reader(args.bag) as bag, Cameras(model, profile) as cameras:
        recording = Recording(file)
        times, angles, jaw = load_arm(bag, args.run, recording)
        topics = set(VIEWS) | {"/ee_state", "/rosout", "/tf", "/tf_static"}
        connections = [c for c in bag.connections if c.topic in topics or c.topic.startswith("/fridge/stage/")]
        if args.stages:
            align_sidecar(recording, args.stages, bag)
        if not any(c.topic == "/rosout" for c in connections):
            console_log(args.run, bag, recording)
        for c, at, raw in bag.messages(connections=connections):
            if c.topic in VIEWS:
                view = VIEWS[c.topic]
                msg = bag.deserialize(raw, c.msgtype)
                recording.image(f"/recorded/{view}", at, msg.header, image_array(msg))
                when = stamp(msg.header) or at
                joints = [np.interp(when, times, joint) for joint in angles.T]
                apply(model, data, {"arm_joints_rad": joints})
                jaw_model.apply(data, np.interp(when, times, jaw))
                rgb, _ = cameras.frame(data, view)
                recording.image(f"/twin/{view}", at, msg.header, rgb)
            elif c.topic == "/rosout":
                message = bag.deserialize(raw, c.msgtype)
                if message.name.split(".")[-1] == "fridge":
                    recording.log(at, message, raw=raw)
            else:
                recording.add(c.topic, c.msgtype, at, raw=raw)
        recording.writer.finish()
        print(dict(recording.counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--run", type=Path)
    parser.add_argument("--stages", type=Path)
    export(parser.parse_args())
