#!/usr/bin/env python3
"""Submit a chair ExecuteAction JSON request in the isolated sim graph."""
import argparse
import json
import time
from pathlib import Path

import rclpy
from action_msgs.msg import GoalStatus
from rammp_orchestrator_interfaces.action import ExecuteAction
from rclpy.action import ActionClient


def run(args):
    source = args.goal.read_text()
    goal = json.loads(source)
    if "args" in goal and "what" in goal:  # capability run.json artifact
        goal = {"engine_id": "fridge", "action_id": goal["what"], "params_json": goal["args"]}
    elif "params_json" not in goal:
        goal = {"engine_id": "fridge", "action_id": "open", "params_json": source}
    params = goal["params_json"]
    if not isinstance(params, str):
        params = json.dumps(params)
    parsed = json.loads(params)
    if parsed.get("drive_base") or parsed.get("base_moves", True):
        raise ValueError('The simulated base is parked. Set "drive_base" and "base_moves" to false.')
    payload = ExecuteAction.Goal(engine_id=goal["engine_id"], action_id=goal["action_id"], params_json=params)
    if "token" in goal:
        payload.token = goal["token"]
    rclpy.init()
    node = rclpy.create_node("ws13_sim_goal")
    try:
        client = ActionClient(node, ExecuteAction, args.endpoint)
        if not client.wait_for_server(timeout_sec=30):
            raise RuntimeError(f"{args.endpoint} is unavailable")
        started = time.monotonic()
        pending = client.send_goal_async(payload)
        rclpy.spin_until_future_complete(node, pending, timeout_sec=15)
        if not pending.done() or not pending.result().accepted:
            raise RuntimeError("goal refused")
        handle = pending.result()
        result = handle.get_result_async()
        rclpy.spin_until_future_complete(node, result, timeout_sec=args.timeout)
        if not result.done():
            cancel = handle.cancel_goal_async()
            rclpy.spin_until_future_complete(node, cancel, timeout_sec=5)
            raise TimeoutError("goal timed out")
        outcome = result.result()
        detail = outcome.result.result
        record = dict(action_wall_s=round(time.monotonic() - started, 3), ros_status=outcome.status, result_status=detail.status, error_code=detail.error_code,
                      recoverable=detail.recoverable, suggestions=list(detail.suggestions), payload_json=detail.payload_json)
        args.goal.with_name("goal-result.json").write_text(json.dumps(record, indent=2) + "\n")
        print({name: value for name, value in record.items() if name != "payload_json"})
        return 0 if outcome.status == GoalStatus.STATUS_SUCCEEDED and detail.status == detail.STATUS_SUCCESS else 1
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("goal", type=Path)
    parser.add_argument("--endpoint", default="/fridge/execute_action")
    parser.add_argument("--timeout", type=float, default=240.)
    raise SystemExit(run(parser.parse_args()))
