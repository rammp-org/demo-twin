"""Import the WS11 glTF and material manifest into the active RAMMS editor.

The material and GLB import is shared with the WS11 station workflow.
"""
import json
from pathlib import Path

import unreal

tools = unreal.AssetToolsHelpers.get_asset_tools()
library = unreal.EditorAssetLibrary
graph = unreal.MaterialEditingLibrary


def bring(file, folder, name):
    task = unreal.AssetImportTask()
    for key, value in (("filename", file), ("destination_path", folder), ("destination_name", name),
                       ("automated", True), ("replace_existing", True), ("save", True)):
        task.set_editor_property(key, value)
    tools.import_asset_tasks([task])
    return unreal.load_asset(f"{folder}/{name}")


def constant(material, value, target, row):
    node = graph.create_material_expression(material, unreal.MaterialExpressionConstant, -300, row)
    node.set_editor_property("r", value)
    graph.connect_material_property(node, "", target)


def make_material(name, spec):
    folder, leaf = spec["asset"].rsplit("/", 1)
    material = unreal.load_asset(spec["asset"]) if library.does_asset_exist(spec["asset"]) else \
        tools.create_asset(leaf, folder, unreal.Material, unreal.MaterialFactoryNew())
    graph.delete_all_material_expressions(material)
    colour = graph.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -300, -200)
    colour.set_editor_property("constant", unreal.LinearColor(*spec["base"], 1))
    picture = None
    if "texture" in spec:
        asset = bring(spec["texture"], *spec["texture_asset"].rsplit("/", 1))
        picture = graph.create_material_expression(material, unreal.MaterialExpressionTextureSample, -300, -500)
        picture.set_editor_property("texture", asset)
        if spec["kind"] == "masked":  # keep thin lettering
            material.set_editor_property("opacity_mask_clip_value", .2)
    kind = spec["kind"]
    material.set_editor_property("blend_mode", {"masked": unreal.BlendMode.BLEND_MASKED,
                                                "glass": unreal.BlendMode.BLEND_TRANSLUCENT}.get(kind, unreal.BlendMode.BLEND_OPAQUE))
    if kind == "masked":  # the picture is a stencil; the ink colour comes from the YAML
        graph.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        graph.connect_material_property(picture, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    elif picture:
        graph.connect_material_property(picture, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    else:
        graph.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if kind == "glass":
        material.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)
        constant(material, spec["opacity"], unreal.MaterialProperty.MP_OPACITY, 300)
    if spec["reflect"]:
        # The replay renderer's captures show no Lumen scene reflections, so mirror-like surfaces get a
        # stand-in: emissive from the reflection vector's height (bright ceiling, dark floor), tinted by the base colour.
        make = lambda kind, column: graph.create_material_expression(material, kind, column, 500)
        ray, up, ramp, curve, gain, tint = (make(kind, -1100 + 150 * i) for i, kind in enumerate((
            unreal.MaterialExpressionReflectionVectorWS, unreal.MaterialExpressionComponentMask, unreal.MaterialExpressionConstantBiasScale,
            unreal.MaterialExpressionPower, unreal.MaterialExpressionMultiply, unreal.MaterialExpressionMultiply)))
        for key, value in (("r", False), ("g", False), ("b", True), ("a", False)):
            up.set_editor_property(key, value)
        ramp.set_editor_property("bias", 1.)
        ramp.set_editor_property("scale", .5)
        curve.set_editor_property("const_exponent", 2.5)
        gain.set_editor_property("const_b", spec["reflect"])
        graph.connect_material_expressions(ray, "", up, "")
        graph.connect_material_expressions(up, "", ramp, "")
        graph.connect_material_expressions(ramp, "", curve, "Base")
        graph.connect_material_expressions(curve, "", gain, "A")
        graph.connect_material_expressions(gain, "", tint, "A")
        graph.connect_material_expressions(colour, "", tint, "B")
        graph.connect_material_property(tint, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    constant(material, spec["roughness"], unreal.MaterialProperty.MP_ROUGHNESS, 0)
    constant(material, spec["metallic"], unreal.MaterialProperty.MP_METALLIC, 100)
    constant(material, spec["specular"], unreal.MaterialProperty.MP_SPECULAR, 200)
    graph.recompile_material(material)
    library.save_loaded_asset(material)
    return material


def import_manifest(manifest_file):
    manifest_file = Path(manifest_file)
    manifest = json.loads(manifest_file.read_text())
    report = dict(meshes={}, errors=[])
    materials = {name: make_material(name, spec) for name, spec in manifest["materials"].items()}
    for part in manifest["parts"]:
        leaf = part["asset"].rsplit("/", 1)[1]
        folder = f"{manifest['content']}/Meshes"  # the glTF import nests <name>/StaticMeshes/<name> under it
        bring(part["file"], folder, leaf)
        mesh = unreal.load_asset(part["asset"])
        if not isinstance(mesh, unreal.StaticMesh):
            report["errors"].append(f"{leaf}: imported as {mesh}")
            continue
        mesh.set_material(0, materials[part["material"]])
        library.save_loaded_asset(mesh)
        for extra in ("Materials", "Textures"):  # the importer's own placeholder material
            if library.does_directory_exist(f"{folder}/{leaf}/{extra}"):
                library.delete_directory(f"{folder}/{leaf}/{extra}")
        box = mesh.get_bounding_box()
        report["meshes"][part["name"]] = [[box.min.x, box.min.y, box.min.z], [box.max.x, box.max.y, box.max.z]]
    (manifest_file.parent / "import.json").write_text(json.dumps(report))

    return report
