"""RAMMS editor script template. prepare.py supplies JOB, the generated bundle path."""
import array
import json
import runpy
import traceback

import unreal

TAG = "WS13_KITCHEN_CAPTURE"


def tagged(actor):
    if actor is None:
        raise RuntimeError("RAMMS failed to spawn an actor")
    actor.tags = [TAG]
    return actor


def pose(values):
    xyz = unreal.Vector(*values[:3])
    rotation = unreal.Quat(*values[3:]).rotator()
    return unreal.Transform(xyz, rotation, unreal.Vector(1, 1, 1))


def projection(K, width, height):
    # Infinite-far reverse-Z, with image axes right and down. Unreal units are cm.
    fx, fy = K[0][0], K[1][1]
    cx, cy = K[0][2], K[1][2]
    plane = unreal.Plane
    return unreal.Matrix(x_plane=plane(2 * fx / width, 0, 0, 0),
                         y_plane=plane(0, 2 * fy / height, 0, 0),
                         z_plane=plane(2 * cx / width - 1, 1 - 2 * cy / height, 0, 1),
                         w_plane=plane(0, 0, 0.5, 0))


def make_lights(actors, lights):
    for spec in lights:
        light = tagged(actors.spawn_actor_from_class(unreal.RectLight, unreal.Vector(*spec["xyz"]),
                                                      unreal.Rotator(*spec["rpy"])))
        component = light.get_component_by_class(unreal.RectLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        for name, value in (("intensity_units", unreal.LightUnits.LUMENS), ("intensity", spec["lumens"]),
                            ("source_width", spec["size"][0]), ("source_height", spec["size"][1]),
                            ("attenuation_radius", 900.)):
            component.set_editor_property(name, value)


def capture(actors, world, spec, bias, mesh_actors):
    width, height = spec["size"]
    camera = tagged(actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector()))
    camera.set_actor_transform(pose(spec["pose"]), False, True)
    component = camera.get_component_by_class(unreal.SceneCaptureComponent2D)
    post = unreal.PostProcessSettings()
    for key, value in (("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
                       ("auto_exposure_apply_physical_camera_exposure", False),
                       ("auto_exposure_bias", bias), ("motion_blur_amount", 0.0)):
        post.set_editor_property(f"override_{key}", True)
        post.set_editor_property(key, value)
    for key, value in (("capture_every_frame", False), ("capture_on_movement", False),
                       ("always_persist_rendering_state", True), ("fov_angle", spec["fov_deg"]),
                       ("post_process_blend_weight", 1.), ("post_process_settings", post)):
        component.set_editor_property(key, value)
    if spec["K"]:
        component.set_editor_property("use_custom_projection_matrix", True)
        component.set_editor_property("custom_projection_matrix", projection(spec["K"], width, height))
    renderer = unreal.RenderingLibrary
    target = renderer.create_render_target2d(world, width, height, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    component.set_editor_property("texture_target", target)
    component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    for _ in range(32):
        component.capture_scene()
    renderer.export_render_target(world, target, str(JOB), spec["name"] + "_rgb.png")
    if animation := spec.get("animation"):
        folder = JOB / "frames"
        folder.mkdir(exist_ok=True)
        moving = [mesh_actors[i] for i in animation["moving_parts"]]
        for index, frame in enumerate(animation["frames"]):
            for actor, transform in zip(moving, frame, strict=True):
                actor.set_actor_transform(pose(transform), False, True)
            component.capture_scene()
            renderer.export_render_target(world, target, str(folder), f"{index:05d}.png")
    if spec["K"]:
        depth = renderer.create_render_target2d(world, width, height, unreal.TextureRenderTargetFormat.RTF_RGBA32F)
        component.set_editor_property("texture_target", depth)
        component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_SCENE_DEPTH)
        component.capture_scene()
        samples = renderer.read_render_target_raw(world, depth, False)
        if samples is None or len(samples) != width * height:
            raise RuntimeError(f"Scene depth readback failed for {spec['name']}")
        data = array.array("f", (value.r * 0.01 for value in samples))
        with (JOB / (spec["name"] + "_depth_m.f32")).open("wb") as file:
            data.tofile(file)


def main():
    job = json.loads((JOB / "capture.json").read_text())
    load_manifest = runpy.run_path(str(JOB / "import_materials.py"))["import_manifest"]
    if not job.get("preimported"):
        for file in job["manifests"].values():
            report = load_manifest(file)
            if report["errors"]:
                raise RuntimeError(report["errors"])
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    try:
        for view in job["captures"]:
            for actor in actors.get_all_level_actors():
                if TAG in map(str, actor.tags):
                    actors.destroy_actor(actor)
            make_lights(actors, job["lights"])
            mesh_actors = []
            for item in view["meshes"]:
                mesh = unreal.load_asset(item["asset"])
                actor = tagged(actors.spawn_actor_from_object(mesh, unreal.Vector(), unreal.Rotator()))
                actor.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                actor.set_actor_transform(pose(item["pose"]), False, True)
                mesh_actors.append(actor)
            capture(actors, world, view, job["exposure"], mesh_actors)
    finally:
        for actor in actors.get_all_level_actors():
            if TAG in map(str, actor.tags):
                actors.destroy_actor(actor)


try:
    main()
    (JOB / "done.json").write_text(json.dumps({"complete": True}))
except Exception:
    (JOB / "error.txt").write_text(traceback.format_exc())
    raise
