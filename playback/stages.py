"""Recognize the fridge node's logged stage boundaries in both ROS and console logs."""
import re

MARKERS = (
    ("Look", r"OPEN: detect|\blook 1:"),
    ("Handle fit", r"detections agree|handle \(mean\)"),
    ("Hinge and world", r"^hinge: handle"),
    ("Plan", r"candidate rejected|tried first \(worked before\)|^plan:"),
    ("Approach", r"\bapproach: \d+ leg"),
    ("Grasp", r"\bgripper after close:"),
    ("Pull", r"\bswing(?:: \d+ leg| \d+ deg, to a stop)"),
    ("Release", r"released: gripper"),
    ("Push and withdraw", r"off the handle, round the door, push further open|\bpush-open: \d+ leg"),
    ("Done", r"PUSH-OPEN DONE"),
    ("Stopped", r"^stopped:"),
)


def stage(line):
    return next((label for label, pattern in MARKERS if re.search(pattern, line)), None)
