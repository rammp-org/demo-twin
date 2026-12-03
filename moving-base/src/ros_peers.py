#!/usr/bin/env python3
"""ROS boundary for simulated RGB-D and the parked chair."""
import argparse
import json
import math
import mmap
import secrets
from pathlib import Path
import struct
import time

import numpy as np
import rclpy
from geometry_msgs.msg import TransformStamped
from nav_msgs.msg import Odometry
from rammp_base_interfaces.msg import DriveCommand, MibStatus, TwistSetpoint
from rammp_common_interfaces.msg import ControlStatus
from rammp_common_interfaces.srv import AcquireControl, ReleaseControl, RevokeControl
from rammp_perception_interfaces.msg import DetectedObject
from rammp_perception_interfaces.srv import Detect
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
from rclpy.time import Time
from scipy.spatial.transform import Rotation
from tf2_ros import Buffer, StaticTransformBroadcaster, TransformException, TransformListener
import yaml

from camera_wire import CAMERAS, FRAME_HEADER
from ros_camera_feed import CameraFeed, make_image


def transform(parent, child, matrix, stamp):
    message = TransformStamped()
    message.header.frame_id, message.child_frame_id = parent, child
    message.header.stamp = stamp
    v, q = message.transform.translation, message.transform.rotation
    v.x, v.y, v.z = matrix[:3, 3].tolist()
    q.x, q.y, q.z, q.w = Rotation.from_matrix(matrix[:3, :3]).as_quat().tolist()
    return message


def world_transforms(generated, config, feeds, stamp):
    # Keep base_link -> arm_mount from the chair deployment; align world -> odom to the simulated park.
    base = yaml.safe_load((config / "transforms/world.yaml").read_text())["mounts"]["ros__parameters"]["arm_mount"]
    base_to_mount = np.eye(4)
    base_to_mount[:3, :3] = Rotation.from_quat(base["quat_xyzw"]).as_matrix()
    base_to_mount[:3, 3] = base["xyz"]
    world_to_odom = np.asarray(generated["world_T_arm_mount"]) @ np.linalg.inv(base_to_mount)
    yield transform("world", "odom", world_to_odom, stamp)
    yield transform("odom", "base_link", np.eye(4), stamp)
    yield transform("base_link", "arm_mount", base_to_mount, stamp)
    for view, parent, key in (
        ("scene", "arm_mount", "arm_mount_T_scene_optical"),
        ("wrist", "arm_end_effector_link", "eef_T_wrist_optical"),
    ):
        feed = feeds[view]
        color = feed.model["color_frame"]
        depth = feed.model["depth_frame"]
        yield transform(parent, color, np.asarray(generated[key]), stamp)
        if color != depth:
            yield transform(color, depth, np.eye(4), stamp)


class ParkedBase:
    """Join orchestrator resource handoff while the simulated base stays at park."""

    def __init__(self, node):
        self.node = node
        self.token = bytes(16)
        self.owner = ""
        self.generation = 0
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.control = node.create_publisher(ControlStatus, "/base/control_status", latched)
        node.create_service(AcquireControl, "/base/acquire_control", self.acquire)
        node.create_service(ReleaseControl, "/base/release_control", self.release)
        node.create_service(RevokeControl, "/base/revoke_control", self.revoke)
        self.publish()

    def publish(self):
        msg = ControlStatus(arbitration_enabled=True, owned=bool(self.owner),
                            generation=self.generation, owner_id=self.owner)
        msg.header.stamp = self.node.get_clock().now().to_msg()
        self.control.publish(msg)

    def acquire(self, request, response):
        self.owner = request.owner_id
        requested = bytes(request.token)
        self.token = requested if any(requested) else secrets.token_bytes(16)
        self.generation += 1
        response.accepted, response.generation = True, self.generation
        response.token, response.message = list(self.token), "Granted parked simulation base"
        self.publish()
        return response

    def clear(self):
        self.owner = ""
        self.token = bytes(16)
        self.publish()

    def release(self, request, response):
        response.released = bool(self.owner) and secrets.compare_digest(bytes(request.token), self.token)
        if response.released:
            self.clear()
        response.message = "Released parked simulation base" if response.released else "Invalid token"
        return response

    def revoke(self, request, response):
        self.clear()
        response.revoked, response.message = True, "Revoked parked simulation base"
        return response


class RecordedLook:
    """Use an opt-in real mask only while the calibrated live wrist pose still matches."""

    def __init__(self, node, path, wrist_frame, camera):
        with np.load(path, allow_pickle=False) as packet:
            self.mask = packet["handle_mask"].astype(bool)
            self.pose = np.asarray(packet["base_T_cam"], dtype=float)
            k = np.asarray(packet["K"], dtype=float)
        width, height = camera["size"]
        if self.mask.shape != (height, width) or not np.allclose(k.reshape(3, 3), camera["K"], atol=.01):
            raise ValueError("recorded look dimensions or intrinsics do not match the live wrist")
        if self.pose.shape != (4, 4) or not self.mask.any():
            raise ValueError("recorded look needs a nonempty mask and arm_mount_T_cam")
        self.wrist_frame = wrist_frame
        self.buffer = Buffer(node=node)
        self.listener = TransformListener(self.buffer, node)

    def match(self):
        try:
            tf = self.buffer.lookup_transform("arm_mount", self.wrist_frame, Time()).transform
        except TransformException:
            return None
        t, q = tf.translation, tf.rotation
        position = [t.x, t.y, t.z]
        orientation = Rotation.from_quat([q.x, q.y, q.z, q.w])
        recorded = Rotation.from_matrix(self.pose[:3, :3])
        error_rot = (orientation.inv() * recorded).magnitude()
        if np.linalg.norm(position - self.pose[:3, 3]) > .010 or error_rot > np.deg2rad(1.5):
            return None
        return self.mask


def run(args):
    rclpy.init()
    node = rclpy.create_node("ws13_sim_peers")
    static = StaticTransformBroadcaster(node)
    parked = ParkedBase(node)
    odom = node.create_publisher(Odometry, "/base/odom", qos_profile_sensor_data)
    mib = node.create_publisher(MibStatus, "/rammp/mib/status", qos_profile_sensor_data)
    feeds = {view: CameraFeed(node, view) for view, _ in CAMERAS}
    generated = json.loads(args.generated.read_text())
    recorded = [RecordedLook(node, path, feeds["wrist"].model["color_frame"], generated["cameras"]["wrist"])
                for path in args.recorded_look]
    recorded_index = 0
    static.sendTransform(list(world_transforms(generated, args.config, feeds, node.get_clock().now().to_msg())))
    slots, latest = {}, {}
    mib_seq = 0

    # STUNE1 moving base: the device integrates the commanded twist (see calibrated_device.py).
    base_cmd, base_odom = struct.Struct("<4d"), struct.Struct("<7d")
    with (args.run / "base.bin").open("r+b") as file:
        base_file = mmap.mmap(file.fileno(), base_cmd.size + base_odom.size)
    mib_state = MibStatus.SYSTEM_STATE_IDLE

    def on_drive(msg):
        nonlocal mib_state
        mib_state = (MibStatus.SYSTEM_STATE_AUTONOMOUS if msg.request == DriveCommand.REQUEST_AUTONOMOUS
                     else MibStatus.SYSTEM_STATE_IDLE)
        if mib_state != MibStatus.SYSTEM_STATE_AUTONOMOUS:
            base_cmd.pack_into(base_file, 0, 0., 0., 0., time.time())
        mib_tick()

    def on_twist(msg):
        if mib_state == MibStatus.SYSTEM_STATE_AUTONOMOUS:
            t = msg.twist
            base_cmd.pack_into(base_file, 0, t.linear.x, t.linear.y, t.angular.z, time.time())

    best_effort = QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)
    node.create_subscription(DriveCommand, "/rammp/drive_command", on_drive, best_effort)
    node.create_subscription(TwistSetpoint, "/base/setpoint/twist", on_twist, best_effort)

    def base_tick():
        x, y, yaw, vx, vy, wz, _ = base_odom.unpack_from(base_file, base_cmd.size)
        stamp = node.get_clock().now().to_msg()
        msg = Odometry()
        msg.header.stamp, msg.header.frame_id, msg.child_frame_id = stamp, "odom", "base_link"
        msg.pose.pose.position.x, msg.pose.pose.position.y = x, y
        msg.pose.pose.orientation.z, msg.pose.pose.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
        msg.twist.twist.linear.x, msg.twist.twist.linear.y, msg.twist.twist.angular.z = vx, vy, wz
        odom.publish(msg)

    def mib_tick():
        nonlocal mib_seq
        mib_seq = (mib_seq + 1) % 256
        mib.publish(MibStatus(
            system_state=mib_state, active_profile=MibStatus.PROFILE_LOW,
            error_message="No error", epoch_s=int(time.time()), seq=mib_seq,
            status_text="Simulation: moving base",
        ))

    def publish(view):
        if view not in slots:
            path = args.run / f"render-{view}.bin"
            if not path.exists() or path.stat().st_size <= FRAME_HEADER.size:
                return
            with path.open("rb") as file:
                slots[view] = mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)
        slot = slots[view]
        counter = struct.unpack_from("<Q", slot)[0]
        if not counter or counter % 2 or (view in latest and counter == latest[view][0]):
            return
        frame = slot[:]
        seen, stamp, _, width, height, *k = FRAME_HEADER.unpack_from(frame)
        if counter != seen or counter != struct.unpack_from("<Q", slot)[0]:
            return
        pixels = width * height
        rgb = np.frombuffer(frame, dtype=np.uint8, offset=FRAME_HEADER.size, count=3*pixels).reshape(height, width, 3)
        depth = np.frombuffer(frame, dtype="<u2", offset=FRAME_HEADER.size + 3*pixels, count=pixels).reshape(height, width)
        mask = np.frombuffer(frame, dtype=np.bool_, offset=FRAME_HEADER.size + 5*pixels, count=pixels).reshape(height, width)
        captured = Time(nanoseconds=stamp, clock_type=node.get_clock().clock_type)
        info = feeds[view].publish(dict(rgb=rgb, depth_mm=depth, K=np.asarray(k).reshape(3, 3)), capture=captured, send_tf=False)
        if view not in latest:
            node.get_logger().info(f"live {view} RGB-D {width}x{height}, handle pixels {mask.sum()}")
        latest[view] = counter, stamp, info, mask

    def detect(request, response):
        nonlocal recorded_index
        view = "scene" if "/scene_camera/" in request.image_topic else "wrist"
        if view not in latest or time.time_ns() - latest[view][1] > 500_000_000:
            response.message = "no recent simulated frame"
            return response
        _, _, stamp, mask = latest[view]
        if recorded and view == "wrist":
            look = recorded[recorded_index % len(recorded)]
            mask = look.match()
            if mask is None:
                response.message = "live wrist pose differs from saved look (10 mm / 1.5 deg maximum)"
                return response
            recorded_index += 1
            node.get_logger().info(f"using recorded wrist look {recorded_index} with {mask.sum()} pixels")
        response.success = True
        response.detections.header.stamp = stamp
        if mask.any() and any("handle" in prompt.lower() for prompt in request.prompts):
            response.detections.objects.append(DetectedObject(mask_id=1, score=.99, perception_class="handle"))
        response.detections.label_image = make_image(mask.astype("<u2"), stamp, feeds[view].model["color_frame"], "16UC1")
        return response

    node.create_timer(.05, base_tick)
    node.create_timer(.1, mib_tick)
    for view, _ in CAMERAS:
        node.create_timer(.02, lambda view=view: publish(view))
    if args.geometric:
        node.create_service(Detect, "/perception/sam3/detect", detect)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("generated", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--geometric", action="store_true")
    parser.add_argument("--recorded-look", type=Path, action="append", default=[])
    run(parser.parse_args())
