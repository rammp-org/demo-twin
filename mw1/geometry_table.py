"""Export one row per geometry scenario with clearance and joint limit bands."""

import argparse
import csv
import json
from pathlib import Path
import sys


def export(source, output):
    fields = ["park_x_m", "park_y_m", "park_z_m", "depth_mm", "height_mm",
              "ik_deg", "clear_deg", "joint_margin_deg", "limit", "band_deg",
              "face_closed_mm", "face_min_mm", "counter_min_mm", "case_min_mm",
              "fridge_case_min_mm", "shell_min_mm", "chair_min_mm"]
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(fields)
    for row in json.loads(source.read_text()):
        clear = row.get("clear") or {}
        angle = row.get("clear_angle")
        band = max((k for k in (60, 75, 85) if angle is not None and angle >= k), default="")
        writer.writerow([
            *row["park"], 1000 * row["depth"], 1000 * row["height"], row["angle"], angle,
            round(row["margin"], 2) if row["margin"] is not None else None, row["limit"], band,
            row.get("closed", {}).get("face"), *(clear.get(k) for k in
                ("face", "counter", "countercase", "fridgecase", "shell", "chair"))
        ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    export(args.results, sys.stdout)
