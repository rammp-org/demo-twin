"""Resolve STEP panels and tape-derived face-strip boxes in the common bay frame."""


def closed_door_depth(bay):
    """Distance behind the CAD case front, positive inward."""
    return (bay["face_strips"]["front_behind_carcass_m"]
            + bay["registration"]["door_face_behind_strips_front_m"])


def fixed_panels(bay):
    panels = dict(bay["boxes"])
    strips = bay["face_strips"]
    front = strips["front_behind_carcass_m"]
    case_left = panels["fridge_case_left_side"]["high"][1]
    case_right = panels["fridge_case_right_side"]["low"][1]
    left = panels["fridge_case_left_side"]
    case_height = left["high"][2]
    if inferred := bay.get("inferred_left_wall"):
        low, high = left["low"], left["high"]
        exterior = case_left - inferred["thickness_m"]
        if exterior < low[1]:
            panels["fridge_case_left_wall_allowance"] = dict(
                low=[low[0], exterior, low[2]], high=[high[0], low[1], high[2]],
                source=inferred["source"])
    for name, strip in strips["boxes"].items():
        if not strip.get("present", True):
            continue
        side = strip["side"]
        overhang = strip.get("overhang_into_opening_m", 0)
        if side == "left":
            y1 = case_left + overhang
            y0, z0, z1 = y1 - strip["width_m"], 0, case_height
        elif side == "right":
            y0 = case_right - overhang
            y1, z0, z1 = y0 + strip["width_m"], 0, case_height
        elif side == "shelf":
            y0, y1 = case_left, case_right
            z1 = panels[strip["panel"]]["high"][2] + strip.get("top_offset_m", 0)
            z0 = z1 - strip["face_height_m"]
        else:
            raise ValueError(f"Unknown face strip side {side!r}")
        start = front + strip.get("front_offset_m", 0)
        panels[name] = dict(low=[start, y0, z0],
                            high=[start + strip["front_to_back_thickness_m"], y1, z1],
                            source=strip["source"])
    return panels


def handle_relative_profile(bay):
    """Convert the common bay to the fixed obstacles expected by cabinet-world.patch."""
    registration = bay["registration"]
    height = registration["handle_height"]
    handle_lateral = registration["handle_to_hinge_side_edge"] - registration["door_width"] / 2
    origin = [registration["door_face_to_handle"] - closed_door_depth(bay), -handle_lateral, -height]
    boxes = []
    for name, panel in fixed_panels(bay).items():
        low, high = panel["low"], panel["high"]
        boxes.append(dict(name=name, position=[o + (lo + hi) / 2 for o, lo, hi in zip(origin, low, high)],
                          dims=[hi - lo for lo, hi in zip(low, high)]))
    return dict(handle_height_m=height, cabinet_bay=boxes)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    import yaml

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bay", type=Path)
    parser.add_argument("profile", type=Path)
    parser.add_argument(
        "--inflation-faces", type=int, choices=(0, 1), nargs=6,
        metavar=("DEPTH_MINUS", "DEPTH_PLUS", "LATERAL_MINUS", "LATERAL_PLUS", "Z_MINUS", "Z_PLUS"),
        help="enable additional arm-planner padding per face in depth, lateral and height order",
    )
    parser.add_argument("--push-settle-margin-deg", type=float, help="request a checked extension beyond 90 degrees")
    args = parser.parse_args()
    profile = handle_relative_profile(yaml.safe_load(args.bay.read_text()))
    if args.inflation_faces is not None:
        profile["inflation_faces"] = [args.inflation_faces[i:i + 2] for i in (0, 2, 4)]
    if args.push_settle_margin_deg is not None:
        profile["push_settle_margin_deg"] = args.push_settle_margin_deg
    args.profile.write_text(yaml.safe_dump(profile, sort_keys=False))
