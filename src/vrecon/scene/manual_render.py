"""Original, controlled modifier demonstrations for manual research.

Call render_case(case, absolute_output_path, view='front') inside Blender.
Only a temporary scene is edited; images are written to the supplied path.
Diagnostic dimensions and lighting are illustrative, not production defaults.
"""
import bpy
from mathutils import Vector


CASES = (
    "bevel_none", "bevel_1_flat", "bevel_3_smooth", "bevel_3_harden",
    "bevel_3_weighted", "solidify_scaled", "solidify_unit",
    "solidify_simple_rim", "solidify_complex_rim",
)


def render_case(case, output_path, view="front"):
    if case not in CASES or view not in {"front", "rear"}:
        raise ValueError("Unknown diagnostic case or view")
    original_scene = bpy.context.scene
    original_file = bpy.data.filepath
    scene = bpy.data.scenes.new("ManualResearch_Render")
    objects, meshes, materials, lights, cameras, worlds = [], [], [], [], [], []

    def obj(name, data):
        value = bpy.data.objects.new(name, data)
        objects.append(value)
        scene.collection.objects.link(value)
        return value

    def mesh(name, verts, faces, material):
        data = bpy.data.meshes.new(name)
        meshes.append(data)
        data.from_pydata(verts, [], faces)
        data.update()
        data.materials.append(material)
        return obj(name, data)

    def material(name, color, roughness):
        value = bpy.data.materials.new(name)
        materials.append(value)
        value.use_nodes = True
        bsdf = value.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = roughness
        return value

    def point_at(value, target):
        value.rotation_euler = (Vector(target) - value.location).to_track_quat("-Z", "Y").to_euler()

    try:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 32
        scene.cycles.use_denoising = True
        scene.render.resolution_x, scene.render.resolution_y = 480, 400
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = output_path
        scene.render.threads_mode = "FIXED"
        scene.render.threads = 4
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.exposure, scene.view_settings.gamma = 0, 1
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1

        world = bpy.data.worlds.new("ManualResearch_World")
        worlds.append(world)
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.25, 0.25, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.15
        scene.world = world

        blue = material("ManualResearch_Blue", (0.055, 0.22, 0.36), 0.24)
        floor = material("ManualResearch_Floor", (0.18, 0.18, 0.18), 0.7)
        orange = material("ManualResearch_Rim", (0.65, 0.17, 0.035), 0.35)
        inner = material("ManualResearch_Inner", (0.035, 0.10, 0.16), 0.3)
        mesh("ManualResearch_Ground", [(-20,-20,-0.23),(20,-20,-0.23),(20,20,-0.23),(-20,20,-0.23)], [(0,1,2,3)], floor)

        if case.startswith("bevel_"):
            verts = [(-.8,-.6,0),(.8,-.6,0),(.8,.6,0),(-.8,.6,0),
                     (-.8,-.6,1),(.8,-.6,1),(.8,.6,1),(-.8,.6,1)]
            subject = mesh("ManualResearch_Subject", verts,
                           [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], blue)
            if case != "bevel_none":
                bevel = subject.modifiers.new("DiagnosticBevel", "BEVEL")
                bevel.width, bevel.offset_type = 0.06, "OFFSET"
                bevel.segments = 1 if case == "bevel_1_flat" else 3
                bevel.limit_method = "ANGLE"
                bevel.harden_normals = case in {"bevel_3_harden", "bevel_3_weighted"}
                bevel.face_strength_mode = "FSTR_AFFECTED" if case == "bevel_3_weighted" else "FSTR_NONE"
                if case != "bevel_1_flat":
                    for polygon in subject.data.polygons:
                        polygon.use_smooth = True
                if case == "bevel_3_weighted":
                    weighted = subject.modifiers.new("DiagnosticWeightedNormal", "WEIGHTED_NORMAL")
                    weighted.keep_sharp = True
                    weighted.use_face_influence = True
            target = (0, 0, 0.5)
        else:
            if case.endswith("rim"):
                verts, faces = [(-.8,-.6,.7),(.8,-.6,.7),(.8,.6,.7),(-.8,.6,.7)], [(0,1,2,3)]
            else:
                height = 0.4 if case == "solidify_scaled" else 1.2
                verts = [(-.6,-.6,0),(.6,-.6,0),(.6,.6,0),(-.6,.6,0),(-.6,.6,height),(.6,.6,height)]
                faces = [(0,1,2,3),(3,2,5,4)]
            subject = mesh("ManualResearch_Subject", verts, faces, orange)
            subject.data.materials.append(blue)
            subject.data.materials.append(inner)
            for polygon in subject.data.polygons:
                polygon.material_index = 1
            if case == "solidify_scaled":
                subject.scale = (1, 1, 3)
            solid = subject.modifiers.new("DiagnosticSolidify", "SOLIDIFY")
            solid.thickness, solid.offset = 0.06, -1
            solid.material_offset, solid.material_offset_rim = 1, -1
            solid.use_even_offset = True
            solid.use_rim_only = case.endswith("rim")
            solid.solidify_mode = "NON_MANIFOLD" if case == "solidify_complex_rim" else "EXTRUDE"
            target = (0, 0, .55)

        camera = bpy.data.cameras.new("ManualResearch_Camera")
        cameras.append(camera)
        camera.lens = 55
        camera.sensor_width = 36
        camera_obj = obj("ManualResearch_Camera", camera)
        camera_obj.location = (3.4, -5, 3.2) if view == "front" else (-3.4, 5, 3.2)
        point_at(camera_obj, target)
        scene.camera = camera_obj
        for name, position, power, size in [
            ("Key", (-3,-4,5), 650, 3), ("Strip", (3,1,3.8), 500, 1.3),
        ]:
            data = bpy.data.lights.new("ManualResearch_" + name, "AREA")
            lights.append(data)
            data.energy, data.shape, data.size = power, "DISK", size
            lamp = obj("ManualResearch_" + name, data)
            lamp.location = position
            point_at(lamp, target)

        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            depsgraph = bpy.context.evaluated_depsgraph_get()
            depsgraph.update()
            evaluated = subject.evaluated_get(depsgraph)
            evaluated_mesh = evaluated.to_mesh()
            try:
                geometry = {"vertices": len(evaluated_mesh.vertices), "faces": len(evaluated_mesh.polygons),
                            "base_scale": list(subject.scale), "normal_attributes": [a.name for a in evaluated_mesh.attributes if "normal" in a.name]}
            finally:
                evaluated.to_mesh_clear()
        bpy.ops.render.render(scene=scene.name, write_still=True)
        return {"case": case, "view": view, "image": output_path,
                "version": bpy.app.version_string, "engine": "CYCLES", "device": "CPU",
                "samples": 32, "resolution": [480, 400], "threads": 4,
                "view_transform": "AgX", "geometry": geometry,
                "diagnostic_dimensions_only": True}
    finally:
        for value in objects:
            bpy.data.objects.remove(value, do_unlink=True)
        bpy.data.scenes.remove(scene)
        for values, collection in [(meshes,bpy.data.meshes),(materials,bpy.data.materials),
                                   (lights,bpy.data.lights),(cameras,bpy.data.cameras),(worlds,bpy.data.worlds)]:
            for value in values:
                if value.users == 0:
                    collection.remove(value)
        assert bpy.context.scene == original_scene and bpy.data.filepath == original_file
