"""Repository-owned Blender worker. Run only through scripts/blender_creator.py."""
import argparse
import json
import math
import pathlib
import sys

import bpy
from mathutils import Vector


def parse_args():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--output-dir", required=True)
    return parser.parse_args(args)


def make_material(name, color):
    material = bpy.data.materials.new(name=name + "_Material")
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*color, 1.0)
        shader.inputs["Metallic"].default_value = 0.25
        shader.inputs["Roughness"].default_value = 0.3
    return material


def add_object(item, scene):
    kind = item["type"]
    location = item["location"]
    if kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=2, location=location)
    elif kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=location)
    elif kind == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=2, location=location)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=1, depth=2, location=location)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, location=location)
    elif kind == "monkey":
        bpy.ops.mesh.primitive_monkey_add(location=location)
    obj = bpy.context.object
    obj.name = item["name"]
    obj.scale = item["scale"]
    obj.rotation_euler = [math.radians(v) for v in item["rotation"]]
    obj.data.materials.append(make_material(item["name"], item["color"]))
    bevel = obj.modifiers.new("Soft edges", "BEVEL")
    bevel.width = 0.04
    bevel.segments = 3
    obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")

    start = scene.frame_start
    end = scene.frame_end
    if item["motion"] == "spin":
        obj.keyframe_insert(data_path="rotation_euler", frame=start)
        obj.rotation_euler.z += math.tau
        obj.keyframe_insert(data_path="rotation_euler", frame=end)
    elif item["motion"] == "float":
        base_z = obj.location.z
        obj.location.z = base_z - 0.35
        obj.keyframe_insert(data_path="location", frame=start)
        obj.location.z = base_z + 0.35
        obj.keyframe_insert(data_path="location", frame=(start + end) // 2)
        obj.location.z = base_z - 0.35
        obj.keyframe_insert(data_path="location", frame=end)
    return obj


def point_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def main():
    args = parse_args()
    spec = json.loads(pathlib.Path(args.spec).read_text(encoding="utf-8"))
    output_dir = pathlib.Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene = bpy.context.scene
    engine_items = scene.render.bl_rna.properties["engine"].enum_items
    available_engines = {item.identifier for item in engine_items}
    scene.render.engine = (
        "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
    )
    scene.name = spec["title"]
    scene.frame_start = 1
    scene.render.fps = spec["fps"]
    scene.frame_end = spec["duration_seconds"] * spec["fps"]
    scene.render.resolution_x = spec["resolution"][0]
    scene.render.resolution_y = spec["resolution"][1]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.filepath = str(output_dir / "animation.mp4")
    scene.render.film_transparent = False
    scene.world.color = (0.025, 0.025, 0.025)

    for item in spec["objects"]:
        add_object(item, scene)

    bpy.ops.object.camera_add(location=(8, -11, 7))
    camera = bpy.context.object
    camera.name = "Scene_Camera"
    point_camera(camera, (0, 0, 0))
    camera.data.lens = 50
    scene.camera = camera

    bpy.ops.object.light_add(type="AREA", location=(4, -5, 8))
    key = bpy.context.object
    key.name = "Key_Light"
    key.data.energy = 1500
    key.data.shape = "DISK"
    key.data.size = 7
    point_camera(key, (0, 0, 0))

    bpy.ops.object.light_add(type="AREA", location=(-5, 2, 4))
    fill = bpy.context.object
    fill.name = "Fill_Light"
    fill.data.energy = 900
    fill.data.size = 6
    point_camera(fill, (0, 0, 0))

    for obj in scene.objects:
        animation = getattr(obj, "animation_data", None)
        if animation and animation.action:
            for curve in animation.action.fcurves:
                for keyframe in curve.keyframe_points:
                    keyframe.interpolation = "LINEAR"

    scene.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(output_dir / "scene.blend"))
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
