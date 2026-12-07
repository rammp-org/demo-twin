#!/usr/bin/env python3
"""Compose the WS11 station geometry with the deployed Gen1.5 kinematic frames."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parent  # this repo; WS11 inputs are vendored under ws11-fridge/
sys.path.insert(0, str(REPO / "ws11-fridge/scene"))
from build import BUILDERS, room_floor
from cad.bay_geometry import closed_door_depth, fixed_panels, handle_relative_profile
from stationlib import Station, bounds, box, cylinder, mesh, srgb, texture

GL_FROM_OPTICAL = np.diag([1, -1, -1])
FOOD_CONTAINER_PLACEMENTS = ("counter", "microwave", "fridge")


def fmt(values):
    return " ".join(f"{x:.12g}" for x in np.atleast_1d(values))


def quat(rotation):
    return fmt(np.roll(Rotation.from_matrix(rotation).as_quat(), 1))


def transform(xyz, rotation):
    result = np.eye(4)
    result[:3, :3] = rotation
    result[:3, 3] = xyz
    return result


def rpy(values):
    return Rotation.from_euler("xyz", values, degrees=True).as_matrix()


def read(path):
    return yaml.safe_load(Path(path).read_text())


def printed_handle(station, path, hull_directory):
    """Use the printed CAD and the bench contact hulls at the taped dimensions."""
    original = trimesh.load_mesh(path)
    lo, hi = original.bounds[:, [2, 1, 0]] / 1000.0
    taped = station.config["taped"]
    face = taped["hinge_pin_behind_front_face_m"]
    plate = taped["handle_plate_thickness_m"]
    front = taped["door_face_to_bar_front_m"]
    # At mid-height the bar and mounting plate are disjoint. Keep the printed
    # bar's front at the registered surface and use the taped front-to-back
    # thickness before rescaling the air gap and the mounting plate.
    section = trimesh.intersections.mesh_plane(
        original, plane_origin=[(lo[2] + hi[2]) * 500, 0, 0], plane_normal=[1, 0, 0]
    )
    depths = np.sort(section[:, :, 2].ravel() / 1000.0)
    bar_back = depths[np.argmax(np.diff(depths))]
    bar_thickness = taped["bar_thickness_m"]
    source_depth = [lo[0], bar_back, hi[0] - .00635, hi[0]]
    station_depth = [face + front, face + front - bar_thickness, face + plate, face]

    def in_station(source):
        vertices = source[:, [2, 1, 0]].copy() / 1000.0
        vertices[:, 0] = np.interp(vertices[:, 0], source_depth, station_depth)
        vertices[:, 1] += taped["hinge_pin_to_bar_centre_m"] - (lo[1] + hi[1]) / 2
        vertices[:, 2] += taped["floor_to_bar_middle_m"] - (lo[2] + hi[2]) / 2
        return vertices

    # Swapping X/Z and reversing depth gives a proper rotation before scaling.
    shaped = trimesh.Trimesh(vertices=in_station(original.vertices), faces=original.faces, process=False)
    positions = shaped.triangles.reshape(-1, 3)
    normals = np.repeat(shaped.face_normals, 3, axis=0)
    faces = np.arange(len(positions)).reshape(-1, 3)
    part = next(part for part in station.parts if part["name"] == "handle_bar")
    part["mesh"] = mesh(positions, normals, positions[:, 1:], faces)
    plate_part = next(part for part in station.parts if part["name"] == "handle_plate")
    plate_part["render"] = False

    if hull_directory:
        hulls = sorted(hull_directory.glob("*.obj"))
        if not hulls:
            raise ValueError(f"No REPLAY1 contact hulls at {hull_directory}")
        plate_part["geoms"] = []
        part["geoms"] = []
        part["collision_meshes"] = {}
        for path in hulls:
            name = f"handle_hull_{path.stem}"
            hull = trimesh.load_mesh(path)
            part["collision_meshes"][name] = (in_station(hull.vertices), hull.faces)
            part["geoms"].append(dict(type="mesh", mesh=name, friction=(.35, .005, .0001)))


def poses(config, fridge):
    height = fridge["taped"]["floor_to_bar_middle_m"]
    bar_front = [fridge["taped"]["hinge_pin_behind_front_face_m"] + fridge["taped"]["door_face_to_bar_front_m"],
                 fridge["taped"]["hinge_pin_to_bar_centre_m"], height]
    park = config["chair"]["park"]
    # +X in arm_mount points toward the fridge, with the same vertical as world.
    rotation = rpy([0, 0, 180 + park["door_normal_arm_mount_yaw_deg"]])
    xyz = bar_front - rotation @ park["bar_front_in_arm_mount_m"]
    xyz[2] = park.get("arm_mount_height_m", xyz[2])
    park_matrix = transform(xyz, rotation)
    mounts = read(REPO / config["cameras"]["mounts"])["mounts"]["ros__parameters"]
    camera_matrices = {}
    for name in ("scene", "wrist"):
        mount = mounts[name + "_camera"]
        camera_matrices[name] = transform(
            mount["xyz"], Rotation.from_quat(mount["quat_xyzw"]).as_matrix() @ rpy(config["cameras"]["optical_rpy_deg"]))
    return park_matrix, camera_matrices


def model_camera(parent, name, pose, spec):
    size, K = spec["size"], np.asarray(spec["K"])
    # MuJoCo's principalpixel is an offset from the middle of the sensor.
    ET.SubElement(parent, "camera", name=name, pos=fmt(pose[:3, 3]),
                  quat=quat(pose[:3, :3] @ GL_FROM_OPTICAL), resolution=fmt(size),
                  sensorsize=fmt(size), focalpixel=fmt([K[0, 0], K[1, 1]]),
                  principalpixel=fmt(np.asarray(size) / 2 - K[:2, 2]))


def part_groups(station, body, motion_body, assets, directory):
    texture_dir = directory / "textures"
    texture_dir.mkdir(parents=True, exist_ok=True)
    materials = {}
    directory.mkdir(parents=True, exist_ok=True)
    for part in station.parts:
        name = part["name"]
        parent = motion_body if part["body"] == "door" else body
        material = station.materials[part["material"]]
        rgba = fmt([*srgb(material["srgb"]), material.get("opacity", 1)])
        mesh = part["mesh"]
        if part.get("render", True) and np.linalg.matrix_rank(mesh["v"] - mesh["v"].mean(axis=0), tol=1e-6) == 3:
            key = part["material"]
            if "texture" in material and key not in materials:
                name_material = station.name + "_" + key
                file = texture_dir / (name_material + ".png")
                texture(material["texture"], material["srgb"], file)
                ET.SubElement(assets, "texture", type="2d", name=name_material, file=str(file))
                ET.SubElement(assets, "material", name=name_material, texture=name_material,
                              specular=".15", shininess=".15", texuniform="false")
                materials[key] = name_material
            # Separate exact surface mesh from convex approximations used by physics.
            obj = directory / (name + ".obj")
            with obj.open("w") as stream:
                stream.writelines("v " + fmt(v) + "\n" for v in mesh["v"])
                stream.writelines("vt " + fmt(uv) + "\n" for uv in mesh["uv"] / material.get("tile_m", 1))
                stream.writelines("vn " + fmt(normal) + "\n" for normal in mesh["n"])
                stream.writelines("f " + " ".join(f"{i}/{i}/{i}" for i in f + 1) + "\n" for f in mesh["f"])
            ET.SubElement(assets, "mesh", name=name + "_visual", file=str(obj))
            visual_finish = {"material": materials[key]} if key in materials else {"rgba": rgba}
            ET.SubElement(parent, "geom", name=name + "_visual", mesh=name + "_visual", type="mesh",
                          contype="0", conaffinity="0", mass="0", group="4" if station.name == "chair" else "2",
                          **visual_finish)
        for name_mesh, (vertices, faces) in part.get("collision_meshes", {}).items():
            ET.SubElement(assets, "mesh", name=name_mesh, vertex=fmt(vertices.ravel()),
                          face=" ".join(str(int(i)) for i in faces.ravel()))
        for index, geom in enumerate(part["geoms"]):
            suffix = "" if len(part["geoms"]) == 1 else f"_{index}"
            ET.SubElement(parent, "geom", name=name + suffix, rgba=rgba, group="3",
                          **{key: value if isinstance(value, str) else fmt(value) for key, value in geom.items()})


def material_for(station, model, geom_id):
    material_id = model.geom_matid[geom_id]
    color = model.geom_rgba[geom_id] if material_id < 0 else model.mat_rgba[material_id]
    srgb_hex = "#" + "".join(f"{int(round(channel * 255)):02X}" for channel in color[:3])
    material = srgb_hex[1:]
    station.materials.setdefault(material, {"srgb": srgb_hex, "roughness": .40, "opacity": float(color[3])})
    return material


def compiled_shape(model, data, geom_id, xyz, axes):
    """Convert a compiled geom to the requested local frame."""
    position = axes.T @ (data.geom_xpos[geom_id] - xyz)
    rotation = axes.T @ data.geom_xmat[geom_id].reshape(3, 3)
    mesh_id = model.geom_dataid[geom_id]
    if mesh_id >= 0 and model.geom_type[geom_id] == mj.mjtGeom.mjGEOM_MESH:
        va, vn = model.mesh_vertadr[mesh_id], model.mesh_vertnum[mesh_id]
        fa, fn = model.mesh_faceadr[mesh_id], model.mesh_facenum[mesh_id]
        na, nn = model.mesh_normaladr[mesh_id], model.mesh_normalnum[mesh_id]
        faces = model.mesh_face[fa:fa + fn]
        coords = model.mesh_vert[va:va + vn][faces].reshape(-1, 3)
        normals = model.mesh_normal[na:na + nn][model.mesh_facenormal[fa:fa + fn]].reshape(-1, 3)
        local_faces = np.arange(len(coords)).reshape(-1, 3)
        if np.linalg.det(axes) < 0:
            local_faces = local_faces[:, ::-1]
        return mesh(coords @ rotation.T + position, normals @ rotation.T,
                    np.zeros((len(coords), 2)), local_faces)
    radius, half_length = model.geom_size[geom_id, :2]
    half = rotation[:, 2] * half_length
    return cylinder(position - half, position + half, radius, 32)


def arm_visuals(model):
    robot = Station("arm", {"materials": {}}, None, None)
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    for geom_id in range(model.ngeom):
        body_id = model.geom_bodyid[geom_id]
        body_name = model.body(body_id).name
        if model.geom_group[geom_id] != 4 or body_name == "chair":
            continue
        shape = compiled_shape(model, data, geom_id, data.xpos[body_id], data.xmat[body_id].reshape(3, 3))
        robot.add(f"arm_{geom_id}_{body_name}", body_name, material_for(robot, model, geom_id), shape, geoms=None)
    return robot


def chair_visuals(proxy, config, park):
    """Attach the registered Gen1.5 scan. Stretch only the below-mount region to the floor."""
    import trimesh

    scan = REPO / config["chair"]["visual_scan"]
    with np.load(scan, allow_pickle=False) as data:
        chair = trimesh.Trimesh(vertices=data["vertices"], faces=data["faces"], process=False)
    centres = chair.triangles_center
    x, y, z = centres.T
    wheels = []
    for file in config["chair"]["collision_layers"]:
        layer = read(REPO / file)
        if layer["layer"] == "platform":
            wheels = [item for item in layer["obstacles"] if "wheel" in item["name"]]
    rubber = np.zeros(len(centres), dtype=bool)
    for wheel in wheels:
        rubber |= np.all(np.abs(centres - wheel["position"]) < np.asarray(wheel["dims"]) / 2 + .008, axis=1)
    upholstery = ((x < -.431) & (y > -.55) & (y < -.02) & (z > .055)) | (
        (x > -.43) & (x < .09) & (y > -.56) & (y < -.06) & (z > .06) & (z < .15))
    hardware = ((y > -.04) & (z > .21) & (z < .34)) | ((y > -.65) & (y < -.52) & (z > .24))
    groups = np.select([upholstery, rubber, hardware], ["seat", "rubber", "hardware"], default="platform")
    vertices = chair.vertices.copy()
    low = vertices[:, 2] < 0
    vertices[low, 2] *= -park[2, 3] / vertices[:, 2].min()
    chair.vertices = vertices
    for key in np.unique(groups):
        triangles = chair.faces[groups == key]
        indices, faces = np.unique(triangles, return_inverse=True)
        coords, normals = chair.vertices[indices], chair.vertex_normals[indices]
        shape = mesh(coords, normals, np.zeros((len(coords), 2)), faces)
        proxy.add("scan_" + key, "fixed", "chair_" + key, shape, geoms=None)


def add_station(root, station, directory, pose, dynamics):
    source = ET.fromstring(station.mjcf()).find("worldbody/body")
    source.set("pos", fmt(pose[:3, 3]))
    source.set("quat", quat(pose[:3, :3]))
    root.find("worldbody").append(source)
    door = source.find("body")
    for collider in source.findall("geom") + door.findall("geom"):
        (source if collider in source else door).remove(collider)
    door.find("joint").attrib.update({name: fmt(value) for name, value in dynamics.get("hinge", {}).items()})
    part_groups(station, source, door, root.find("asset"), directory)
    if station.name == "fridge":
        # The simplified shell boxes have no hinge relief and otherwise bind
        # against their own door around 9.46 degrees. Keep the shell collidable
        # for the hand, and keep door-to-stand/cabinet collision enabled.
        shell = ET.SubElement(source, "body", name="fridge_shell_collision")
        for geom in source.findall("geom"):
            if geom.get("group") == "3" and geom.get("name").startswith("carcass_"):
                source.remove(geom)
                shell.append(geom)
        ET.SubElement(root.find("contact"), "exclude", body1=station.door_body, body2="fridge_shell_collision")
    if "effective_door_mass_kg" in dynamics:
        for geom in door.findall("geom"):
            mass = dynamics["effective_door_mass_kg"] if geom.get("name") == "door_slab" else 0.
            geom.set("mass", fmt(mass))


def robot_model(config, arm_model, park, cameras):
    root = ET.parse(arm_model).getroot()
    root.set("model", "ws13_kitchen")
    for tag in ("keyframe", "size"):
        section = root.find(tag)
        if section is not None:
            root.remove(section)
    for mesh in root.findall("asset/mesh"):
        mesh.set("file", str(arm_model.parent / mesh.get("file")))
    chair_config = config["chair"]
    root.find("option").set("timestep", fmt(chair_config["timestep_s"]))
    world = root.find("worldbody")
    arm = world.find("body")
    world.remove(arm)
    chair = ET.SubElement(world, "body", name="chair", pos=fmt(park[:3, 3]), quat=quat(park[:3, :3]))
    mount = ET.SubElement(chair, "body", name="arm_mount")
    mount.append(arm)
    arm.set("quat", quat(rpy(chair_config["arm_base_rpy_deg"])))
    model_camera(mount, "scene_camera", cameras["scene"], config["cameras"]["scene"])

    wrist = arm.find(".//body[@name='bracelet_link']")
    for camera in wrist.findall("camera"):
        wrist.remove(camera)
    flange = ET.SubElement(wrist, "body", name="arm_end_effector_link",
                           pos=fmt(chair_config["flange_from_bracelet_xyz_m"]),
                           quat=quat(rpy(chair_config["flange_from_bracelet_rpy_deg"])))
    model_camera(flange, "wrist_camera", cameras["wrist"], config["cameras"]["wrist"])
    ET.SubElement(flange, "site", name="arm_tool_frame", pos=fmt(chair_config["tool_from_flange_xyz_m"]), rgba="0 0 0 0")
    puck = chair_config["puck_length_m"] / 2
    ET.SubElement(flange, "geom", name="puck_proxy", type="cylinder", pos=fmt([0, 0, puck]),
                  size=fmt([chair_config["puck_radius_m"], puck]), rgba=".16 .16 .17 1", contype="0", conaffinity="0")
    for default in root.findall(".//default"):
        if default.get("class") in {"visual", "2f85_visual"}:
            default.find("geom").set("group", "4")
    flange.find("geom").set("group", "4")
    wrist.find("body[@name='2f85_base_mount']").set("pos", fmt(chair_config["gripper_mount_in_bracelet_m"]))
    actuators = root.find("actuator")
    for number, max_effort in enumerate(chair_config["effort_nm"], 1):
        joint = f"joint_{number}"
        actuators.remove(actuators.find(f"general[@name='{joint}']"))
        ET.SubElement(actuators, "motor", name=joint, joint=joint, forcerange=fmt([-max_effort, max_effort]))
    return root, chair


def chair_proxy(config, park):
    proxy = Station("chair", {"materials": config["appearance"]}, None, None)
    for name in config["chair"]["collision_layers"]:
        layer = read(REPO / name)
        kind = layer["layer"]
        obstacles = layer["obstacles"]
        offset_z = 0
        if kind == "platform" and config["chair"]["park"]["platform_floor_registration"]:
            lowest = min(item["position"][2] - item["dims"][2] / 2 for item in obstacles)
            offset_z = -park[2, 3] - lowest
        for item in obstacles:
            xyz = np.asarray(item["position"]) + [0, 0, offset_z]
            half = np.asarray(item["dims"]) / 2
            proxy.add(f"chair_{kind}_{item['name']}", "fixed", f"chair_{kind}", box(xyz - half, xyz + half))
            proxy.parts[-1]["render"] = False
    return proxy


def look_at(eye, target):
    forward = np.subtract(target, eye, dtype=float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 0, 1.])
    right /= np.linalg.norm(right)
    return transform(eye, np.column_stack([right, np.cross(forward, right), forward]))


def add_view(world, name, spec, station_pose):
    pose = station_pose @ look_at(spec["eye"], spec["target"])
    width, height = spec["size"]
    fovy = np.degrees(2 * np.arctan(height / width * np.tan(np.radians(spec["fov_deg"]) / 2)))
    ET.SubElement(world, "camera", name=name, pos=fmt(pose[:3, 3]),
                  quat=quat(pose[:3, :3] @ GL_FROM_OPTICAL), fovy=fmt(fovy))


def station_geometry(config, config_path):
    """Register both station builds to the one fridge-centered CAD bay."""
    bay = read(config_path.parent / config["cad_bay"])
    panels = fixed_panels(bay)
    registration = bay["registration"]
    countertop = panels["countertop"]
    stations = {}
    for name, builder in (("fridge", "fridge_cabinet"), ("microwave", "microwave_counter")):
        spec = read(REPO / config["stations"][name]["spec"])
        if name == "fridge":
            spec["estimated"]["bar_centre_from_free_edge_m"] = (
                registration["door_width"] - registration["handle_to_hinge_side_edge"])
            spec["taped"]["stand_height_m"] = panels["fridge_case_shelf_2"]["high"][2]
        else:
            counter_height = countertop["high"][2]
            dz = counter_height - spec["placeholder"]["counter_height_m"]
            spec["placeholder"]["counter_height_m"] = counter_height
            for view in spec["views"].values():
                view["eye"][2] += dz
                view["target"][2] += dz
        handle = config["stations"]["fridge"].get("printed_handle") if name == "fridge" else None
        if handle:
            spec["estimated"].update(handle["contact_dimensions_m"])
        station = BUILDERS[builder](spec)
        if handle:
            hull_dir = REPO / handle["collision_hulls"] if "collision_hulls" in handle else None
            printed_handle(station, REPO / handle["stl"], hull_dir)
        obsolete = {
            "fridge": {"support"},
            "microwave": {"counter", "counter_frame", "lower_shelf", "frame_left", "frame_right", "backsplash"},
        }[name]
        station.parts = [part for part in station.parts
                         if part["name"] not in obsolete | {"floor"}
                         and not part["name"].startswith(("room_", "cabinet_"))]
        if name == "microwave":
            for part in station.parts:
                part["name"] = "microwave_" + part["name"]
        stations[name] = station

    fridge = stations["fridge"].config["taped"]
    front = fridge["hinge_pin_behind_front_face_m"] + closed_door_depth(bay)
    centre = fridge["hinge_pin_to_bar_centre_m"] - (
        registration["handle_to_hinge_side_edge"] - registration["door_width"] / 2)
    microwave = {**stations["microwave"].config["placeholder"], **stations["microwave"].config["taped"]}
    placement = config["stations"]["microwave"]["placement_estimate"]
    microwave_xyz = np.array([
        front - countertop["low"][0] - placement["behind_counter_front_m"]
        - microwave["hinge_pin_behind_front_face_m"],
        centre + countertop["low"][1] + placement["from_counter_left_m"]
        + microwave["hinge_pin_from_left_edge_m"],
        0.,
    ])
    for name, panel in panels.items():
        d0, y0, z0 = panel["low"]
        d1, y1, z1 = panel["high"]
        on_counter = name.startswith("counter")
        offset = microwave_xyz if on_counter else np.zeros(3)
        material = "butcher_block" if name == "countertop" else "stained_wood"
        stations["microwave" if on_counter else "fridge"].add(
            name, "fixed", material,
            box(np.array([front - d1, centre + y0, z0]) - offset,
                np.array([front - d0, centre + y1, z1]) - offset,
                grain=1 if name == "countertop" else 0))
    back = panels["counter_case_back"]["low"]
    tile_low = np.array([front - back[0], centre + back[1], countertop["high"][2]]) - microwave_xyz
    tile_high = np.array([front - back[0] + .001, centre + panels["counter_case_back"]["high"][1],
                          panels["counter_case_upper_top"]["low"][2]]) - microwave_xyz
    stations["microwave"].add("backsplash_finish", "fixed", "marble_tile", box(tile_low, tile_high), geoms=None)
    return stations, {"fridge": np.eye(4), "microwave": transform(microwave_xyz, np.eye(3))}, bay


def food_container_support(placement, stations, poses):
    station_name = "fridge" if placement == "fridge" else "microwave"
    parts = {part["name"]: part for part in stations[station_name].parts}
    if placement == "counter":
        low, high = bounds(parts["countertop"]["mesh"])
        shell_low, _ = bounds(parts["microwave_shell"]["mesh"])
        xyz = [(low[0] + high[0]) / 2, (low[1] + shell_low[1]) / 2, high[2]]
    elif placement == "microwave":
        # The default shell collider fills the cavity. Use the existing cavity
        # panels as colliders and support the jar on the flat turntable centre.
        parts["microwave_shell"]["geoms"] = []
        for index in range(5):
            wall = parts[f"microwave_cavity_{index}"]
            low, high = bounds(wall["mesh"])
            wall["geoms"] = [dict(type="box", pos=(low + high) / 2, size=(high - low) / 2)]
        table = parts["microwave_turntable"]
        low, high = bounds(table["mesh"])
        x, y = ((low + high) / 2)[:2]
        top = low[2] + .005  # the outer lip extends another 7 mm
        table["geoms"] = [dict(type="cylinder", pos=(x, y, (low[2] + top) / 2),
                               size=((high[0] - low[0]) / 2, (top - low[2]) / 2))]
        xyz = [x, y, top]
    else:
        shelf = parts["body_liner_5"]
        low, high = bounds(shelf["mesh"])
        shelf["geoms"] = [dict(type="box", pos=(low + high) / 2, size=(high - low) / 2)]
        xyz = [*((low + high) / 2)[:2], high[2]]
    return (poses[station_name] @ [*xyz, 1])[:3]


def add_food_container(root, xyz, spec):
    assets = root.find("asset")
    body = ET.SubElement(root.find("worldbody"), "body", name="food_container", pos=fmt(xyz))
    ET.SubElement(body, "freejoint", name="food_container_free")
    mass = spec["mass_kg"]
    lid = spec["lid"]
    # Approximate inertia with a solid cylinder of the jar's size.
    height = .1011 if lid else .0865
    axial = mass * .055**2 / 2
    transverse = axial / 2 + mass * height**2 / 12
    ET.SubElement(body, "inertial", pos=fmt([0, 0, height / 2]), mass=fmt(mass),
                  diaginertia=fmt([transverse, transverse, axial]))

    for part, color in (("jar", ".83 .94 .98 .4"), ("brim", ".21 .53 .82 1"),
                        ("sleeve", ".18 .42 .74 1"), ("lid", ".89 .67 .73 1")):
        if part == "lid" and not lid:
            continue
        name = "food_container_" + part + "_visual"
        file = HERE / "assets/food_container" / (part + ".obj")
        ET.SubElement(assets, "mesh", name=name, file=str(file))
        ET.SubElement(body, "geom", name=name, type="mesh", mesh=name, rgba=color, group="2",
                      mass="0", contype="0", conaffinity="0")

    contact = dict(group="3", rgba="0 0 0 0", friction=fmt(spec["friction"]), condim="4")
    ET.SubElement(body, "geom", name="food_container_base", type="cylinder",
                  pos="0 0 .0018", size=".047 .0018", **contact)
    count = 24
    for part, inner, radius, z, half_height in (
            ("wall", .049, .054, .04505, .04145), ("brim", .0533, .0843, .053, .002)):
        # Put the outer box corners on the target circle, with adjoining outer edges.
        outer = radius * np.cos(np.pi / count)
        tangent = radius * np.sin(np.pi / count)
        for index in range(count):
            angle = index * 2 * np.pi / count
            radial = np.array([np.cos(angle), np.sin(angle)])
            ET.SubElement(body, "geom", name=f"food_container_{part}_{index}", type="box",
                          pos=fmt([*(radial * (inner + outer) / 2), z]),
                          quat=fmt([np.cos(angle / 2), 0, 0, np.sin(angle / 2)]),
                          size=fmt([(outer - inner) / 2, tangent, half_height]), **contact)
    if lid:
        ET.SubElement(body, "geom", name="food_container_lid", type="cylinder",
                      pos="0 0 .0904", size=".057 .0051", **contact)


def build(config_path, output, arm_asset_root, look=None, registration_variant=None, food_container=None):
    config = read(config_path)
    output.mkdir(parents=True, exist_ok=True)
    stations, station_poses, bay = station_geometry(config, config_path)
    container = config.get("food_container") or {}
    placement = food_container if food_container is not None else container.get("placement")
    if placement is not None:
        if placement not in FOOD_CONTAINER_PLACEMENTS:
            raise ValueError(f"Unknown food container placement: {placement}")
        container = {**read(HERE / "kitchen.yaml")["food_container"], **container}
        container_xyz = food_container_support(placement, stations, station_poses)
    fridge = stations["fridge"]
    if look == "today":
        look = bay["registration"]["today_look"]
    if look is not None:
        park_config = config["chair"]["park"]
        park_config["bar_front_in_arm_mount_m"] = look["handle_arm_mount"]
        park_config["door_normal_arm_mount_yaw_deg"] = -look["inward_yaw_deg"]
        park_config["arm_mount_height_m"] = bay["registration"]["handle_height"] - look["handle_arm_mount"][2]
    if registration_variant is not None:
        if look is None:
            raise ValueError("A registration variant requires a recorded look")
        shift = np.asarray(registration_variant["translation_arm_mount_mm"]) / 1000
        park_config["bar_front_in_arm_mount_m"] = np.asarray(look["handle_arm_mount"]) + shift
        park_config["door_normal_arm_mount_yaw_deg"] -= registration_variant["inward_yaw_delta_deg"]
        park_config["arm_mount_height_m"] -= shift[2]
    park, cameras = poses(config, fridge.config)
    root, chair = robot_model(config, arm_asset_root / config["chair"]["arm_model"], park, cameras)
    world, assets = root.find("worldbody"), root.find("asset")
    visual = ET.SubElement(root, "visual")
    ET.SubElement(visual, "global", offwidth="1280", offheight="1200")
    ET.SubElement(visual, "map", znear=".005", zfar="10")

    room_config = {key: fridge.config[key] for key in ("materials", "room")}
    room = Station("room", room_config, None, None)
    room_floor(room)
    room_body = ET.SubElement(world, "body", name="room")
    part_groups(room, room_body, None, assets, output / "mesh")
    ET.SubElement(visual, "headlight", ambient=".32 .32 .32", diffuse=".2 .2 .2", specular=".01 .01 .01")
    ET.SubElement(world, "light", pos=fmt(room_config["room"]["fill"][:3]), dir="-1 0 -.6",
                  directional="true", castshadow="false", diffuse=".5 .5 .5", specular=".08 .08 .08")
    proxy = chair_proxy(config, park)
    chair_visuals(proxy, config, park)
    part_groups(proxy, chair, None, assets, output / "mesh")
    proxy.parts = [part for part in proxy.parts if part.get("render", True)]

    for name, station in stations.items():
        params = config["stations"]["fridge_dynamics"] if name == "fridge" else {}
        add_station(root, station, output / "mesh", station_poses[name], params)
        for view, spec in station.config["views"].items():
            add_view(world, view, spec, station_poses[name])
    add_view(world, "whole", config["whole_view"], np.eye(4))

    if placement is not None:
        add_food_container(root, container_xyz, container)

    output_xml = output / "kitchen.xml"
    ET.indent(root)
    xml = ET.tostring(root, encoding="unicode")
    model = mj.MjModel.from_xml_string(xml)
    # The optional free body is last, so qpos0 already ends in its seven pose values.
    qpos = model.qpos0.copy()
    for i, angle in enumerate(config["chair"]["park"]["look_joints_rad"], 1):
        qpos[model.joint(f"joint_{i}").qposadr[0]] = angle
    ET.SubElement(ET.SubElement(root, "keyframe"), "key", name="look", qpos=fmt(qpos))
    ET.indent(root)
    output_xml.write_text(ET.tostring(root, encoding="unicode") + "\n")

    manifests = {}
    for name, station in {**stations, "room": room, "chair": proxy, "arm": arm_visuals(model)}.items():
        station.parts = [part for part in station.parts if part.get("render", True)]
        station.export(output / "ramms" / name, "/Game/WS13Kitchen/" + name)
        manifests[name] = str(output / "ramms" / name / "manifest.json")
    profile = dict(world_frame="fridge_hinge_floor", world_T_arm_mount=park.tolist(),
                   arm_mount_T_scene_optical=cameras["scene"].tolist(), eef_T_wrist_optical=cameras["wrist"].tolist(),
                   cameras={key: config["cameras"][key] for key in cameras}, look_joints_rad=config["chair"]["park"]["look_joints_rad"],
                   stations={name: pose.tolist() for name, pose in station_poses.items()},
                   whole_view=config["whole_view"], door_dynamics=config["stations"]["fridge_dynamics"],
                   manifests=manifests, room=room_config["room"], fridge_taped=fridge.config["taped"])
    if registration_variant is not None:
        profile["registration_variant"] = registration_variant
    (output / "kitchen.json").write_text(json.dumps(profile, indent=2) + "\n")
    (output / "cabinet-world.json").write_text(json.dumps(handle_relative_profile(bay), indent=2) + "\n")
    if look is not None:
        (output / "observation.json").write_text(json.dumps(look, indent=2) + "\n")
    print(output_xml)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=HERE / "kitchen.yaml")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm-assets", type=Path, default=REPO / "third_party",
                        help="directory holding gen3_2f85/ (env/fetch_arm.sh, or a RAMMS mujoco/ checkout)")
    parser.add_argument("--look", help="today or a JSON file with handle_arm_mount and inward_yaw_deg")
    parser.add_argument("--registration-variant", type=Path, help="Optional experimental arm-to-bay registration")
    parser.add_argument("--food-container", choices=FOOD_CONTAINER_PLACEMENTS,
                        help="enable the food container at this placement")
    args = parser.parse_args()
    look = args.look if args.look in (None, "today") else read(args.look)
    variant = read(args.registration_variant) if args.registration_variant else None
    build(args.config, args.out.resolve(), args.arm_assets.resolve(), look, variant, args.food_container)


if __name__ == "__main__":
    main()
