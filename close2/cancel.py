"""Cancel one fridge phase in the isolated twin, then try checked recovery."""

import argparse
import json
from pathlib import Path
import time

import rclpy
from action_msgs.msg import GoalStatus
from rammp_orchestrator_interfaces.action import ExecuteAction
from rclpy.action import ActionClient

PHASES = (
    "outside the open door",
    "enter the outer face",
    "press the outer face to shut",
    "straight off the closed face",
    "back to the starting joints",
)


def wait(node, future, timeout):
    rclpy.spin_until_future_complete(node, future, timeout_sec=timeout)
    if not future.done():
        raise TimeoutError("action request timed out")
    return future.result()


def submit(node, client, params, *, action="close"):
    payload = ExecuteAction.Goal(engine_id="fridge", action_id=action, params_json=json.dumps(params))
    handle = wait(node, client.send_goal_async(payload), 10.)
    if not handle.accepted:
        raise RuntimeError("goal refused")
    return handle, handle.get_result_async()


def record(result):
    task = result.result.result
    return dict(ros_status=result.status, error_code=task.error_code, payload_json=task.payload_json)


def run(directory, phase, delay):
    rclpy.init()
    node = rclpy.create_node("ws13_close2_cancel")
    try:
        client = ActionClient(node, ExecuteAction, "/fridge/execute_action")
        if not client.wait_for_server(timeout_sec=20.):
            raise RuntimeError("Fridge action server is missing")
        params = dict(execute=True, parked_face_push=True, drive_base=False, chair_back=0, speed=.3, close_to_deg=0)
        handle, result = submit(node, client, params)
        deadline = time.monotonic() + 160.
        marker = f"{PHASES[phase]}: 1 leg(s),"
        sent_ns = None
        while not result.done() and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.025)
            if marker in (directory / "fridge.log").read_text():
                end = time.monotonic() + delay
                while not result.done() and time.monotonic() < end:
                    rclpy.spin_once(node, timeout_sec=.02)
                sent_ns = time.time_ns()
                wait(node, handle.cancel_goal_async(), 5.)
                break
        if not result.done():
            first = wait(node, result, 8.)
        else:
            first = result.result()
        info = {
            "phase": PHASES[phase],
            "cancel_wall_ns": sent_ns,
            "terminal_wall_ns": time.time_ns(),
            "cancellation": record(first),
        }
        if first.status == GoalStatus.STATUS_CANCELED:
            time.sleep(.7)
            for label, action, goal in (
                ("plain_close", "close", {**params, "parked_face_push": False}),
                ("plain_open", "open", dict(execute=True, drive_base=False, base_moves=False, profile="hook")),
                ("recovery", "close", {**params, "close_recover": True}),
            ):
                _, response = submit(node, client, goal, action=action)
                info[label] = record(wait(node, response, 120.))
        (directory / "cancel-result.json").write_text(json.dumps(info, indent=2) + "\n")
        return first.status == GoalStatus.STATUS_CANCELED
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("phase", type=int, choices=range(5))
    parser.add_argument("--delay", type=float, default=1.)
    args = parser.parse_args()
    raise SystemExit(0 if run(args.run, args.phase, args.delay) else 1)
