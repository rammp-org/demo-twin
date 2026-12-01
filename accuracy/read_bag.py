"""Extract synchronized camera samples and a stamped arm trajectory without starting ROS."""
import argparse
from bisect import bisect_left
import json
from pathlib import Path
import re
import sys

import cv2
import numpy as np
from scipy.spatial.transform import Rotation, Slerp

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ws11-fridge/real1"))
from bagio import reader

CAMERAS = ("scene_camera", "wrist_camera")
ARC_LOG = re.compile(r"hinge from the swing.s arc: \[([0-9.eE+ -]+)\], radius ([0-9.]+) m, ([0-9.]+) mm RMS over ([0-9.]+) deg")
TOPICS = {
    f"/{name}/{suffix}": (name, kind)
    for name in CAMERAS
    for suffix, kind in (
        ("color/image_raw", "rgb"), ("depth/image_rect_raw", "depth"), ("color/camera_info", "info")
    )
}
MARKS = {
    "approach": r"approach: \d+ leg",
    "close": r"gripper after close",
    "swing": r"swing: \d+ leg",
    "swing_done": r"swing: done",
    "released": r"released: gripper",
    "final": r"PUSH-OPEN DONE",
}


def stamp(header):
    return header.stamp.sec + header.stamp.nanosec * 1e-9


def transform(msg):
    p, q = msg.translation, msg.rotation
    result = np.eye(4)
    result[:3, :3] = Rotation.from_quat([q.x, q.y, q.z, q.w]).as_matrix()
    result[:3, 3] = [p.x, p.y, p.z]
    return result


def frame_pose(graph, frame, target, at):
    """Return target_T_frame, interpolating each dynamic edge at the image header time."""
    result = np.eye(4)
    visited = set()
    while frame != target:
        if frame in visited:
            raise ValueError(f"cycle in TF at {frame}")
        visited.add(frame)
        parent, static, times, matrices = graph[frame]
        index = bisect_left(times, at)
        if static:
            edge = matrices[0]
        elif index == 0 or index == len(times):
            nearest = min(index, len(times) - 1)
            if abs(times[nearest] - at) > 0.25:
                raise ValueError(f"TF {frame} unavailable at {at:.3f}")
            edge = matrices[nearest]
        else:
            pair = np.stack(matrices[index - 1:index + 1])
            t0, t1 = times[index - 1:index + 1]
            if t1 - t0 > 0.25:
                raise ValueError(f"TF gap for {frame} at {at:.3f}")
            edge = np.eye(4)
            edge[:3, :3] = Slerp([t0, t1], Rotation.from_matrix(pair[:, :3, :3]))([at]).as_matrix()[0]
            alpha = (at - t0) / (t1 - t0)
            edge[:3, 3] = (1 - alpha) * pair[0, :3, 3] + alpha * pair[1, :3, 3]
        result = edge @ result
        frame = parent
    return result


def image_array(msg):
    encodings = {
        "bgr8": (np.uint8, 3), "rgb8": (np.uint8, 3), "16UC1": (np.uint16, 1),
        "mono16": (np.uint16, 1), "32FC1": (np.float32, 1),
    }
    scalar, channels = encodings[msg.encoding]
    dtype = np.dtype(scalar).newbyteorder(">" if msg.is_bigendian else "<")
    array = np.frombuffer(msg.data, dtype=dtype).reshape(msg.height, msg.step // dtype.itemsize)
    array = array[:, :msg.width * channels].reshape(msg.height, msg.width, channels)
    if msg.encoding == "bgr8":
        array = array[..., ::-1]
    return array if channels == 3 else array[..., 0].astype(np.float32) * (1 if msg.encoding == "32FC1" else 0.001)


def closest(samples, when):
    return min(samples, key=lambda sample: abs(sample[0] - when))


def process_rosout(marks, text, time):
    for key, pattern in MARKS.items():
        if key not in marks and re.search(pattern, text):
            marks[key] = time
    match = ARC_LOG.search(text)
    if match:
        return dict(hinge_arm_xy_m=[float(v) for v in match[1].split()],
                    tool_radius_cm=float(match[2]) * 100, radial_rms_cm=float(match[3]) / 10,
                    angle_span_deg=float(match[4]))
    return None


def read_bag(bag, out, timeline=None, bag_name=None, select=None, run=None):
    info, marks, poses, frames = {}, {}, {}, {}
    got_images = {camera: {"rgb": [], "depth": []} for camera in CAMERAS}
    joints, ee = [], []
    node_arc = None
    with reader(bag) as stream:
        topics = set(TOPICS) | {"/tf", "/tf_static", "/rosout", "/joint_states"}
        connections = [c for c in stream.connections if c.topic in topics]
        for conn, receive_ns, raw in stream.messages(connections=connections):
            topic = conn.topic
            if topic in TOPICS and TOPICS[topic][1] in ("rgb", "depth"):
                sec, nsec = np.frombuffer(raw, "<u4" if raw[1] else ">u4", count=2, offset=4)
                name, kind = TOPICS[topic]
                got_images[name][kind].append((float(sec) + float(nsec) * 1e-9, receive_ns))
                continue
            msg = stream.deserialize(raw, conn.msgtype)
            if topic in ("/tf", "/tf_static"):
                for edge in msg.transforms:
                    parent, child = edge.header.frame_id, edge.child_frame_id
                    poses.setdefault(child, {})[stamp(edge.header)] = (parent, topic == "/tf_static", transform(edge.transform))
            elif topic == "/rosout" and msg.name.split(".")[-1] == "fridge":
                arc = process_rosout(marks, msg.msg, msg.stamp.sec + msg.stamp.nanosec * 1e-9)
                if node_arc is None:
                    node_arc = arc
            elif topic == "/joint_states":
                values = dict(zip(msg.name, msg.position))
                arm = [values.get(f"arm_joint_{i}", values.get(f"joint_{i}")) for i in range(1, 8)]
                if any(value is None for value in arm) and len(msg.position) >= 7:
                    arm = list(msg.position[:7])
                if all(value is not None for value in arm):
                    joints.append((stamp(msg.header), arm))
            elif topic in TOPICS:
                name = TOPICS[topic][0]
                info.setdefault(name, dict(K=np.asarray(msg.k).reshape(3, 3).tolist(),
                                           D=np.asarray(msg.d).tolist(), width=msg.width, height=msg.height,
                                           frame=msg.header.frame_id, distortion_model=msg.distortion_model))

        if timeline is not None:
            if not joints:
                signals = np.load(timeline / "signals.npz")
                joints = [(float(row[1]), row[2:9].tolist()) for row in signals["joints"]]
            if not marks:
                for line in (timeline / "rosout.jsonl").read_text().splitlines():
                    item = json.loads(line)
                    if item["node"].split(".")[-1] == "fridge":
                        arc = process_rosout(marks, item["msg"], item["stamp"])
                        if node_arc is None:
                            node_arc = arc
        if run is not None and not joints:
            with np.load(run / "arm.npz", allow_pickle=False) as arm:
                start = stream.start_time * 1e-9
                joints = [(start + float(t), q.tolist()) for t, q in zip(arm["t"], arm["joints"])]
        if not joints:
            raise ValueError("No joint states. Use a run folder with arm.npz or provide a full-rate timeline.")
        if not any(v["rgb"] and v["depth"] for v in got_images.values()):
            raise ValueError("The recording has no complete camera RGB/depth pair.")
        graph = {}
        for child, edges in poses.items():
            times = sorted(edges)
            parent, static, _ = edges[times[0]]
            if any(p != parent for p, _, _ in edges.values()):
                raise ValueError(f"TF changes parent for {child}")
            graph[child] = parent, static, times, [edges[time][2] for time in times]

        requests = {}
        for name in CAMERAS:
            camera = got_images[name]
            if not camera["rgb"] or not camera["depth"]:
                continue
            start = camera["rgb"][0][0]
            samples = {"look": start + 0.75}
            if "approach" in marks and "close" in marks:
                lo, hi = marks["approach"], marks["close"]
                samples.update(approach_early=lo + 0.25 * (hi - lo), approach_mid=lo + 0.50 * (hi - lo),
                               approach_late=lo + 0.8 * (hi - lo))
            if name == "scene_camera" and "final" in marks:
                samples["open"] = min(marks["final"] + 0.5, camera["rgb"][-1][0])
            prefix = name.removesuffix("_camera") + "_"
            if select:
                samples = {label.removeprefix(prefix): frame["stamp"]
                           for label, frame in select["frames"].items() if label.startswith(prefix)}
            for phase, when in samples.items():
                label = prefix + phase
                color_stamp, color_receive = closest(camera["rgb"], when)
                depth_stamp, depth_receive = closest(camera["depth"], color_stamp)
                if abs(depth_stamp - color_stamp) > 0.03:
                    print(f"{label}: synchronized depth unavailable")
                    continue
                optical = info[name]["frame"]
                pose = frame_pose(graph, optical, "arm_mount", color_stamp)
                wrist_pose = frame_pose(graph, "arm_end_effector_link", "arm_mount", color_stamp)
                joint_stamp, joint = closest(joints, color_stamp)
                frames[label] = dict(camera=name, stamp=color_stamp, depth_stamp=depth_stamp, joints=joint,
                                     joint_stamp=joint_stamp, arm_mount_T_optical=pose.tolist(),
                                     arm_mount_T_eef=wrist_pose.tolist())
                for kind, receive in (("rgb", color_receive), ("depth", depth_receive)):
                    requests.setdefault((name, kind, receive), []).append(label)

        images = {key: {} for key in frames}
        for name, kind, receive in requests:
            conns = [c for c in connections if TOPICS.get(c.topic) == (name, kind)]
            for conn, at, raw in stream.messages(connections=conns, start=receive, stop=receive + 1):
                for label in requests[(name, kind, at)]:
                    images[label][kind] = image_array(stream.deserialize(raw, conn.msgtype))

        for when, _ in joints:
            if not ("swing" in marks and "swing_done" in marks and marks["swing"] <= when <= marks["swing_done"]):
                continue
            try:
                xyz = frame_pose(graph, "arm_tool_frame", "arm_mount", when)[:3, 3]
            except ValueError:
                continue
            ee.append([when, *xyz])

        mounts = {
            child: frame_pose(graph, child, parent, float(joints[0][0])).tolist()
            for child, parent in (("scene_camera", "arm_mount"), ("wrist_camera", "arm_end_effector_link"))
            if child in graph
        }
    out.mkdir(exist_ok=True, parents=True)
    (out / "samples.json").write_text(json.dumps(dict(bag=bag_name or bag.name, cameras=info, frames=frames, marks=marks,
                                                       camera_body_mounts=mounts, node_arc=node_arc), indent=2) + "\n")
    np.savez_compressed(out / "tool_arc.npz", samples=ee)
    for label, payload in images.items():
        if set(payload) != {"rgb", "depth"}:
            raise ValueError(f"missing image payload for {label}")
        cv2.imwrite(str(out / (label + ".jpg")), payload["rgb"][..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 94])
        np.save(out / (label + "_depth_m.npy"), payload["depth"])
    print(f"Extracted {len(frames)} frames and {len(ee)} swing samples to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bag", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--name", help="Name for the recording within the output metadata")
    parser.add_argument("--timeline", type=Path, help="REAL1 signals.npz and rosout.jsonl for a bag without these topics")
    parser.add_argument("--run", type=Path, help="Node run folder containing arm.npz")
    parser.add_argument("--select", type=Path, help="Read specific image timestamps from an existing annotation JSON")
    args = parser.parse_args()
    select = json.loads(args.select.read_text()) if args.select else None
    read_bag(args.bag, args.out, args.timeline, args.name or (select["bag"] if select else None), select, args.run)
