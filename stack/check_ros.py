#!/usr/bin/env python3
"""Verify both RGB-D feeds, stamped optical TF and the production driver state."""
import sys
import time

import rclpy
from rammp_curobo_interfaces.action import PlanToPose
from rammp_orchestrator_interfaces.action import ExecuteAction
from rammp_perception_interfaces.srv import Detect
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import CameraInfo, Image, JointState
from tf2_ros import Buffer, TransformException, TransformListener


def main():
    rclpy.init()
    node = rclpy.create_node("ws13_sim_check")
    buffer = Buffer(node=node)
    listener = TransformListener(buffer, node)
    samples = {}
    topics = {"/joint_states": JointState}
    for view in ("wrist", "scene"):
        for suffix, msg in (("color/image_raw", Image), ("color/camera_info", CameraInfo), ("depth/image_rect_raw", Image)):
            topics[f"/{view}_camera/{suffix}"] = msg
    for topic, msg in topics.items():
        node.create_subscription(msg, topic, lambda sample, name=topic: samples.update({name: sample}), qos_profile_sensor_data)
    endpoint = sys.argv[2] if len(sys.argv) > 2 else "/fridge/execute_action"
    endpoints = [ActionClient(node, ExecuteAction, endpoint)]
    if len(sys.argv) > 2:
        if endpoint not in ("/fridge/execute_action", "/microwave/execute_action"):
            endpoints.append(ActionClient(node, ExecuteAction, "/fridge/execute_action"))
        endpoints.append(ActionClient(node, PlanToPose, "/rammp_curobo/plan_to_pose"))
    detector = node.create_client(Detect, "/perception/sam3/detect")
    deadline = time.monotonic() + float(sys.argv[1])
    try:
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
            if not samples.keys() >= topics.keys() or not all(c.server_is_ready() for c in endpoints) or not detector.service_is_ready():
                continue
            for view in ("wrist", "scene"):
                info = samples[f"/{view}_camera/color/camera_info"]
                rgb = samples[f"/{view}_camera/color/image_raw"]
                depth = samples[f"/{view}_camera/depth/image_rect_raw"]
                if (info.width, info.height) != (rgb.width, rgb.height) or (rgb.width, rgb.height) != (depth.width, depth.height):
                    raise RuntimeError(f"{view} camera resolutions differ")
                try:
                    buffer.lookup_transform("arm_mount", info.header.frame_id, Time.from_msg(info.header.stamp))
                except TransformException:
                    break
            else:
                print(json_summary(samples, endpoint))
                return 0
        print(f"CPU smoke incomplete: got topics {sorted(samples)}, action readiness {[c.server_is_ready() for c in endpoints]}, Detect ready={detector.service_is_ready()}", file=sys.stderr)
        return 1
    finally:
        del listener
        node.destroy_node()
        rclpy.shutdown()


def json_summary(samples, endpoint):
    return {
        "action_ready": endpoint,
        "joints": list(samples["/joint_states"].name),
        **{
            view: {"size": [info.width, info.height], "k": list(info.k), "stamp_tf": True}
            for view in ("wrist", "scene") if (info := samples[f"/{view}_camera/color/camera_info"])
        },
    }


if __name__ == "__main__":
    raise SystemExit(main())
