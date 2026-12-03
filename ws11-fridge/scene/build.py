#!/usr/bin/env python3
"""Regenerate a station from its YAML: build.py fridge_cabinet | microwave_counter | all.

Writes <station>.xml (MJCF, same geometry as RAMMS) beside this file, and the GLB meshes,
textures and manifest.json for the Unreal import under /mnt/data/ws11-fridge-scene/build/<station>/.
"""
import math
from pathlib import Path
import sys

import numpy as np
import yaml

from stationlib import Station, bounds, box, circle, cylinder, extrude, fillet, label, merge, rrect, sweep

HERE = Path(__file__).resolve().parent
BUILD = Path("/mnt/data/ws11-fridge-scene/build")
CONTENT = "/Game/WS11Scene"
Y, Z = (0, 1, 0), (0, 0, 1)


def room_floor(s):
    """Concrete floor and a plain painted room around the station (the room is render-only)."""
    half, high = s.config["room"]["half_size_m"], s.config["room"]["height_m"]
    s.add("floor", "fixed", "concrete", box((-half, -half, -.05), (half, half, 0), grain=0))
    walls = [box((-half - .1, -half, 0), (-half, half, high)), box((half, -half, 0), (half + .1, half, high)),
             box((-half, -half - .1, 0), (half, -half, high)), box((-half, half, 0), (half, half + .1, high)),
             box((-half, -half, high), (half, half, high + .1))]
    for index, wall in enumerate(walls):  # one mesh per wall: Lumen lights a closed room wrongly as a single mesh
        s.add(f"room_{index}", "fixed", "wall_paint", wall, geoms=None)


def fridge_cabinet(config):
    t = {**config["estimated"], **config["taped"]}
    s = Station("fridge", config, "fridge_door", "fridge_hinge")
    face = t["hinge_pin_behind_front_face_m"]  # x of the closed door's front face
    y1 = t["hinge_pin_to_bar_centre_m"] + t["bar_centre_from_free_edge_m"]  # free edge
    y0 = y1 - t["door_width_m"]  # hinge-side edge
    stand = t["stand_height_m"]
    bottom = stand + t["door_bottom_above_stand_m"]
    top = stand + t["fridge_height_m"]
    door_top = top - t["door_top_below_fridge_top_m"]
    trim = door_top - t["trim_height_m"]
    back = face - t["door_slab_thickness_m"]

    # door
    s.add("door_slab", "door", "door_black", box((back, y0, bottom), (face, y1, trim)))
    s.add("door_trim", "door", "trim_black", box((back, y0, trim), (face + .004, y1, door_top)))
    liner = back - t["door_liner_thickness_m"]
    s.add("door_liner", "door", "liner", box((liner, y0 + .048, bottom + .06), (back, y1 - .048, door_top - .06)))
    bins = face - t["door_depth_with_bins_m"]
    s.add("door_bins", "door", "liner", merge(*(box((bins, y0 + .055, z), (liner, y1 - .055, z + .07))
                                                for z in (bottom + .09, bottom + .33, bottom + .56))))
    size = t["badge_size_m"]
    centre = (face + .0015, y1 - t["badge_from_free_edge_m"] - size / 2, trim - t["badge_below_trim_m"] - size / 2)
    s.add("badge", "door", "badge", label(centre, Y, Z, size, size), geoms=None)

    # handle: back plate, U-shaped bar, four bolts
    bar_y, bar_z = t["hinge_pin_to_bar_centre_m"], t["floor_to_bar_middle_m"]
    plate = face + t["handle_plate_thickness_m"]
    width, height = t["handle_plate_width_m"], t["handle_plate_height_m"]
    plate_y1 = min(bar_y + width / 2, y1)
    outline = rrect((plate_y1 - width, bar_z - height / 2), (plate_y1, bar_z + height / 2), .008)
    s.add("handle_plate", "door", "handle_black", extrude(outline, face, plate, axes=(1, 2, 0)))
    thickness, radius = t["bar_thickness_m"], t["handle_corner_radius_m"]
    bar_x = face + t["door_face_to_bar_front_m"] - thickness / 2
    reach = t["handle_straight_length_m"] / 2 + radius
    path = fillet([(plate, bar_y, bar_z + reach), (bar_x, bar_y, bar_z + reach),
                   (bar_x, bar_y, bar_z - reach), (plate, bar_y, bar_z - reach)], radius)
    section = rrect((-t["bar_width_m"] / 2, -thickness / 2), (t["bar_width_m"] / 2, thickness / 2), .004, n=4)
    half = np.array([thickness, t["bar_width_m"], 0]) / 2
    legs = [dict(type="box", pos=((plate + bar_x) / 2, bar_y, bar_z + sign * reach),
                 size=((bar_x - plate) / 2 + thickness / 2, half[1], thickness / 2)) for sign in (1, -1)]
    s.add("handle_bar", "door", "handle_black", sweep(path, section, side=Y),
          geoms=[dict(type="box", pos=(bar_x, bar_y, bar_z), size=half + (0, 0, reach))] + legs)
    s.sites["handle_site"] = ("door", (bar_x, bar_y, bar_z))
    bolts = [cylinder((plate, plate_y1 - width / 2 + sy * (width / 2 - .012), bar_z + sz * (height / 2 - .014)),
                      (plate + .003, plate_y1 - width / 2 + sy * (width / 2 - .012), bar_z + sz * (height / 2 - .014)), .0045, 12)
             for sy in (-1, 1) for sz in (-1, 1)]
    s.add("handle_bolts", "door", "bolt", merge(*bolts), geoms=None)

    # fridge body: black shell, white liner, feet
    front, rear = back - .006, back - t["body_depth_without_door_m"]
    low, wall = stand + t["body_foot_height_m"], .04
    shell = [box((rear, y0, low), (front, y0 + wall, top)), box((rear, y1 - wall, low), (front, y1, top)),
             box((rear, y0 + wall, low), (front, y1 - wall, low + wall)), box((rear, y0 + wall, top - wall), (front, y1 - wall, top)),
             box((rear, y0 + wall, low + wall), (rear + wall, y1 - wall, top - wall))]
    s.add("carcass", "fixed", "fridge_black", merge(*shell), geoms=[
        dict(type="box", pos=(lo + hi) / 2, size=(hi - lo) / 2) for lo, hi in map(bounds, shell)])
    a, b, c, d = y0 + wall, y1 - wall, low + wall, top - wall
    skin = .003
    lining = [box((rear + wall, a, c), (front, a + skin, d)), box((rear + wall, b - skin, c), (front, b, d)),
              box((rear + wall, a, c), (front, b, c + skin)), box((rear + wall, a, d - skin), (front, b, d)),
              box((rear + wall, a, c), (rear + wall + skin, b, d)),
              box((rear + wall, a, c + .30), (bins - .01, b, c + .306)), box((rear + wall, a, c + .52), (bins - .01, b, c + .526))]
    for index, sheet in enumerate(lining):  # separate meshes, for the same Lumen reason as the room
        s.add(f"body_liner_{index}", "fixed", "liner", sheet, geoms=None)
    feet = [cylinder((x, y, stand), (x, y, low), .016, 16) for x in (rear + .04, front - .04) for y in (y0 + .04, y1 - .04)]
    s.add("feet", "fixed", "fridge_black", merge(*feet), geoms=None)

    # cabinet
    wood, half_cavity, middle = t["cabinet_wall_thickness_m"], t["cabinet_cavity_width_m"] / 2, (y0 + y1) / 2
    c0, c1 = middle - half_cavity, middle + half_cavity
    cab_front = face + t["door_inset_m"]
    cab_rear, cab_top = cab_front - t["cabinet_depth_m"], t["cabinet_height_m"]
    inner_rear = cab_rear + t["cabinet_back_thickness_m"]
    s.add("cabinet_left", "fixed", "stained_wood", box((cab_rear, c0 - wood, 0), (cab_front, c0, cab_top)))
    s.add("cabinet_right", "fixed", "stained_wood", box((cab_rear, c1, 0), (cab_front, c1 + wood, cab_top)))
    rail = top + t["gap_above_fridge_m"]
    for name, upper in (("cabinet_bottom_shelf", t["bottom_shelf_top_m"]), ("support", stand),
                        ("cabinet_rail", rail + wood), ("cabinet_top", cab_top)):
        s.add(name, "fixed", "stained_wood", box((inner_rear, c0, upper - wood), (cab_front, c1, upper), grain=1))
    s.add("cabinet_back", "fixed", "stained_wood", box((cab_rear, c0, t["bottom_shelf_top_m"] - wood), (inner_rear, c1, cab_top)))
    room_floor(s)
    return s


def microwave_counter(config):
    t = {**config["placeholder"], **config["taped"]}
    s = Station("microwave", config, "microwave_door", "microwave_hinge")
    face = t["hinge_pin_behind_front_face_m"]
    y0 = -t["hinge_pin_from_left_edge_m"]
    y1 = y0 + t["body_width_m"]
    split = y1 - t["panel_width_m"]  # door | control panel
    counter = t["counter_height_m"]
    low = counter + t["foot_height_m"]
    top = low + t["body_height_m"]
    back = face - t["door_thickness_m"]  # door back = front of the cavity fascia
    rear = face - t["body_depth_m"]
    r = t["body_corner_radius_m"]
    front_view = (1, 2, 0)  # loops drawn in (y, z), extruded along x

    # door: enamel frame with the window opening, bezel, glass, inner frame and screen, handle, logo
    door_y1 = min(y0 + t["door_width_m"], split - .001) if "door_width_m" in t else split - .0015
    outer = rrect((y0, low), (door_y1, top), (r, .004, .004, r))
    w_lo = (y0 + t["window_left_m"], low + t["window_bottom_m"])
    w_hi = (door_y1 - t["window_right_m"], top - t["window_top_m"])
    wr, bezel = t["window_corner_radius_m"], t["bezel_width_m"]
    window = rrect(w_lo, w_hi, wr)
    glass = rrect(np.add(w_lo, bezel), np.subtract(w_hi, bezel), wr - bezel)
    s.add("door_frame", "door", "enamel", extrude(outer, back + .004, face, front_view, hole=window))
    s.add("door_bezel", "door", "bezel", extrude(window, face - .012, face - .004, front_view, hole=glass), geoms=None)
    s.add("door_glass", "door", "window_glass", extrude(glass, face - .012, face - .008, front_view), geoms=None)
    s.add("door_inner", "door", "door_inner", extrude(rrect((y0 + .004, low + .004), (door_y1 - .004, top - .004), .004, n=8),
                                                    back - .006, back + .004, front_view, hole=rrect(np.add(w_lo, .012), np.subtract(w_hi, .012), .004, n=8)),
          geoms=None)
    s.add("door_screen", "door", "screen", box((back - .003, w_lo[0], w_lo[1]), (back - .002, w_hi[0], w_hi[1])), geoms=None)
    bar_y, bar_r = door_y1 - t["handle_from_door_right_edge_m"], t["handle_bar_diameter_m"] / 2
    bar_x, cap = face + t["handle_face_to_bar_front_m"] - bar_r, t["handle_end_cap_m"]
    z_hi, z_lo = top - t["handle_top_below_door_top_m"], low + t["handle_bottom_above_door_bottom_m"]
    posts = [cylinder((face, bar_y, z), (bar_x, bar_y, z), t["handle_standoff_diameter_m"] / 2, 16) for z in (z_hi - .02, z_lo + .02)]
    rod = dict(type="cylinder", fromto=(bar_x, bar_y, z_hi, bar_x, bar_y, z_lo), size=(bar_r,))
    s.add("handle_chrome", "door", "chrome", merge(cylinder((bar_x, bar_y, z_hi), (bar_x, bar_y, z_lo), bar_r, 24), *posts), geoms=[rod])
    sleeve = [(bar_x, bar_y, z_hi - cap), (bar_x, bar_y, z_lo + cap)]  # black tape, uniform over the straight bar
    s.add("handle_tape", "door", "tape_black", cylinder(*sleeve, bar_r + .0009, 24), geoms=None)
    s.sites["microwave_handle_site"] = ("door", (bar_x, bar_y, (sleeve[0][2] + sleeve[1][2]) / 2))
    s.add("logo", "door", "logo_grey", label((face + .0015, (w_lo[0] + w_hi[0]) / 2, low + t["window_bottom_m"] * .45), Y, Z, .060, .015), geoms=None)

    # body: enamel shell, back, white fascia and cavity, turntable, feet
    body = rrect((y0, low), (y1, top), r)
    s.add("shell", "fixed", "enamel", merge(extrude(body, rear + .002, back, front_view, hole=rrect((y0 + .0015, low + .0015), (y1 - .0015, top - .0015), r - .0015)),
                                            extrude(body, rear, rear + .002, front_view)))
    c_lo = (y0 + t["cavity_margin_left_m"], low + t["cavity_margin_bottom_m"])
    c_hi = (split - t["cavity_margin_right_m"], top - t["cavity_margin_top_m"])
    square = dict(radius=1e-4, n=1)
    s.add("fascia", "fixed", "cavity_white", extrude(rrect((y0 + .002, low + .002), (y1 - .002, top - .002), **square), back - .002, back, front_view,
                                                    hole=rrect(c_lo, c_hi, **square)), geoms=None)
    deep, skin = back - t["cavity_depth_m"], .002
    walls = [box((deep, c_lo[0] - skin, c_lo[1]), (back, c_lo[0], c_hi[1])), box((deep, c_hi[0], c_lo[1]), (back, c_hi[0] + skin, c_hi[1])),
             box((deep, c_lo[0], c_lo[1] - skin), (back, c_hi[0], c_lo[1])), box((deep, c_lo[0], c_hi[1]), (back, c_hi[0], c_hi[1] + skin)),
             box((deep - skin, c_lo[0], c_lo[1]), (deep, c_hi[0], c_hi[1]))]
    for index, wall in enumerate(walls):  # separate meshes, for the same Lumen reason as the room
        s.add(f"cavity_{index}", "fixed", "cavity_white", wall, geoms=None)
    centre = ((deep + back) / 2, (c_lo[0] + c_hi[0]) / 2)
    turntable = t["turntable_diameter_m"] / 2
    s.add("turntable", "fixed", "turntable_glass", merge(
        extrude(circle(centre, turntable), c_lo[1] + .012, c_lo[1] + .017, (0, 1, 2)),
        extrude(circle(centre, turntable), c_lo[1] + .017, c_lo[1] + .024, (0, 1, 2), hole=circle(centre, turntable - .006))), geoms=None)
    s.add("turntable_ring", "fixed", "cavity_white", extrude(circle(centre, turntable * .62), c_lo[1], c_lo[1] + .010, (0, 1, 2),
                                                           hole=circle(centre, turntable * .62 - .006)), geoms=None)
    s.add("warning", "fixed", "warning", label((back + .0015, (c_lo[0] + c_hi[0]) / 2 + .02, (c_hi[1] + top) / 2 + .001), Y, Z, .26, .028), geoms=None)
    feet = [cylinder((x, y, counter), (x, y, low + .004), .014, 16) for x in (rear + .05, back - .03) for y in (y0 + .05, y1 - .05)]
    s.add("feet", "fixed", "foot_black", merge(*feet), geoms=None)
    s.add("top_panel", "fixed", "enamel", extrude(rrect((rear + .03, y0 + .03), (back - .012, y1 - .03), .02), top - .0005, top + .0015, (0, 1, 2)), geoms=None)
    s.add("lock_sticker", "fixed", "lock_sticker", label(((rear + back) / 2 + .01, y1 - .14, top + .002), Y, (-1, 0, 0), .19, .11), geoms=None)

    # control panel
    panel_w, panel_h, layout = y1 - split, top - low, config["panel"]
    at = lambda u, v: (split + u * panel_w, top - v * panel_h)
    s.add("panel", "fixed", "enamel", extrude(rrect((split, low), (y1, top), (.004, r, r, .004)), back, face, front_view))
    disc = lambda name, material, centre, radius, depth, hole=None, n=40: s.add(
        name, "fixed", material, extrude(circle(centre, radius, n), face, face + depth, front_view,
                                         hole=None if hole is None else circle(centre, hole, n)), geoms=None)
    display = layout["display"]
    display_r = display["diameter"] * panel_w / 2
    disc("display", "display_black", at(display["u"], display["v"]), display_r, .002)
    disc("display_ring", "chrome", at(display["u"], display["v"]), display_r + .004, .005, hole=display_r)
    knob = layout["knob"]
    knob_r = knob["diameter"] * panel_w / 2
    disc("knob_ring", "chrome", at(knob["u"], knob["v"]), knob_r + .003, .007)
    disc("knob", "enamel", at(knob["u"], knob["v"]), knob_r, .022)
    button_r = layout["button_diameter"] * panel_w / 2
    s.add("buttons", "fixed", "chrome", merge(*(extrude(circle(at(u, v), button_r, 20), face, face + .005, front_view)
                                                for u, v in layout["buttons"])), geoms=None)
    key = layout["door_key"]
    ky, kz = at(key["u"], key["v"])
    kw, kh = key["width"] * panel_w / 2, key["height"] * panel_w / 2
    s.add("door_key", "fixed", "key_white", extrude(rrect((ky - kw, kz - kh), (ky + kw, kz + kh), kh * .9), face, face + .002, front_view), geoms=None)
    s.materials["panel_ink"]["picture_spec"] = dict(size=(512, int(512 * panel_h / panel_w)), texts=layout["texts"])
    s.add("panel_text", "fixed", "panel_ink", label((face + .0015, (split + y1) / 2, (low + top) / 2), Y, Z, panel_w, panel_h), geoms=None)

    # counter, frame, shelf, backsplash
    post, cw = t["frame_post_m"], t["counter_width_m"]
    front = face + t["counter_front_to_door_face_m"]
    behind = front - t["counter_depth_m"]
    left = y0 - t["counter_left_to_microwave_m"]
    right = left + cw
    under = counter - t["counter_thickness_m"]
    s.add("counter", "fixed", "butcher_block", box((behind, left, under), (front, right, counter), grain=1))
    posts = [box((x, y, 0), (x + post, y + post, z)) for x, y, z in (
        (front - .03 - post, left + .02, under), (front - .03 - post, right - .02 - post, under),
        (behind, left + .02, under), (behind, right - .02 - post, under))]
    shelf = t["lower_shelf_top_m"]
    rails = [box((x, left + .02 + post, z - .07), (x + post, right - .02 - post, z), grain=1)
             for x in (front - .03 - post, behind) for z in (under, shelf - .018)]
    rails += [box((behind + post, y, z - .07), (front - .03 - post, y + post, z), grain=0)
              for y in (left + .02, right - .02 - post) for z in (under, shelf - .018)]
    s.add("counter_frame", "fixed", "stained_wood", merge(*posts, *rails), geoms=[
        dict(type="box", pos=((behind + front - .03) / 2, (left + right) / 2, under / 2), size=((front - .03 - behind) / 2, cw / 2 - .02, under / 2))])
    s.add("lower_shelf", "fixed", "plywood", box((behind, left + .02, shelf - .018), (front - .03, right - .02, shelf), grain=1), geoms=None)
    tall = t["frame_height_m"]
    s.add("frame_left", "fixed", "stained_wood", box((behind, left - .02, 0), (front, left, tall)))
    s.add("frame_right", "fixed", "stained_wood", merge(box((behind, right, 0), (behind + .09, right + post, tall)),
                                                        box((front - .09, right, 0), (front, right + post, tall))), geoms=None)
    s.add("backsplash", "fixed", "marble_tile", box((behind - .012, left - .02, counter - .02), (behind, right + post, counter + t["backsplash_height_m"])))
    room_floor(s)
    return s


BUILDERS = dict(fridge_cabinet=fridge_cabinet, microwave_counter=microwave_counter)


def check(station, xml):
    """Load the MJCF, report the handle site, and sweep the door for the first contact with the fixed parts."""
    import mujoco as mj
    model = mj.MjModel.from_xml_string(xml)
    data = mj.MjData(model)
    door = model.body(station.door_body).id
    moving = [g for g in range(model.ngeom) if model.geom_bodyid[g] == door]
    fixed = [g for g in range(model.ngeom) if model.geom_bodyid[g] != door and model.geom(g).name != "floor"]
    site = next(iter(station.sites))
    report = dict(geoms=model.ngeom)
    closest = {}
    for degrees in range(0, 121, 2):
        data.qpos[0] = math.radians(degrees)
        mj.mj_forward(model, data)
        if degrees == 0:
            report[site + "_closed"] = data.site(site).xpos.round(4).tolist()
        gap, pair = min((mj.mj_geomDistance(model, data, a, b, 1., None), (model.geom(a).name, model.geom(b).name))
                        for a in moving for b in fixed)
        closest[degrees] = (round(gap, 4), pair)
    report["closed_gap_m"] = closest[0]
    hit = next((d for d in closest if closest[d][0] <= 0), None)
    report["first_contact_deg"] = hit if hit is None else (hit, closest[hit][1])
    report["min_gap_m"] = min(closest.values())
    for prefix in ("cabinet", "carcass"):  # the door against the cabinet and against the fridge body, separately
        group = [g for g in fixed if model.geom(g).name.startswith(prefix)]
        gaps = {}
        for degrees in range(0, 121, 2):
            data.qpos[0] = math.radians(degrees)
            mj.mj_forward(model, data)
            gaps[degrees] = min((mj.mj_geomDistance(model, data, a, b, 1., None) for a in moving for b in group), default=1.)
        if group:
            worst = min(gaps, key=gaps.get)
            report[f"door_vs_{prefix}"] = dict(min_gap_m=round(gaps[worst], 4), at_deg=worst)
    return report


def main(names):
    for name in BUILDERS if names == ["all"] else names:
        config = yaml.safe_load((HERE / f"{name}.yaml").read_text())
        station = BUILDERS[name](config)
        xml = station.mjcf()
        (HERE / f"{name}.xml").write_text(xml)
        manifest = station.export(BUILD / name, f"{CONTENT}/{name}")
        lo = np.min([p["lo"] for p in manifest["parts"] if p["name"] != "floor"], 0)
        hi = np.max([p["hi"] for p in manifest["parts"] if p["name"] != "floor"], 0)
        print(name, f"{len(manifest['parts'])} parts, extent {lo.round(3).tolist()} .. {hi.round(3).tolist()}")
        print(" ", check(station, xml))


if __name__ == "__main__":
    main(sys.argv[1:] or ["all"])
