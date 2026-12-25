"""Original wood/Area-light diagnostics for Blender 5.2 manual research.

Run render_case(case, output_path, view='front') inside Blender. No reference
assets or film textures are used. Parameters are diagnostic, not material presets.
"""
import math
import bpy
from mathutils import Vector


CASES = (
    "wood_flat", "wood_along", "wood_cross", "wood_bump", "wood_excess_bump",
    "area_small_normalized", "area_large_normalized", "area_small_unnormalized",
    "area_large_unnormalized", "area_exposure_plus1",
)


def render_case(case, output_path, view="front"):
    if case not in CASES or view not in {"front", "rear"}:
        raise ValueError("Unknown diagnostic case/view")
    original_scene, original_file = bpy.context.scene, bpy.data.filepath
    scene = bpy.data.scenes.new("ManualResearch_WoodLight")
    owned = {"objects": [], "meshes": [], "materials": [], "lights": [], "cameras": [], "worlds": []}

    def new_data(kind, name, *args):
        value = getattr(bpy.data, kind).new("ManualResearch_" + name, *args)
        owned[kind].append(value)
        return value

    def obj(name, data):
        value = new_data("objects", name, data)
        scene.collection.objects.link(value)
        return value

    def mat(name, color, roughness=.5):
        value = new_data("materials", name)
        value.use_nodes = True
        bsdf = value.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = (*color, 1)
        bsdf.inputs["Roughness"].default_value = roughness
        return value

    def mesh(name, verts, faces, material):
        value = new_data("meshes", name)
        value.from_pydata(verts, [], faces)
        value.update()
        value.materials.append(material)
        return obj(name, value)

    def box(name, dimensions, material):
        x, y, z = dimensions
        return mesh(name, [(-x/2,-y/2,0),(x/2,-y/2,0),(x/2,y/2,0),(-x/2,y/2,0),
                           (-x/2,-y/2,z),(x/2,-y/2,z),(x/2,y/2,z),(-x/2,y/2,z)],
                    [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], material)

    def point_at(value, target):
        value.rotation_euler = (Vector(target)-value.location).to_track_quat("-Z", "Y").to_euler()

    def area(name, position, target, energy, size, normalize=True, exposure=0):
        data = new_data("lights", name, "AREA")
        data.energy, data.shape, data.size, data.normalize = energy, "SQUARE", size, normalize
        data.exposure, data.spread, data.use_shadow = exposure, math.pi, True
        value = obj(name, data)
        value.location = position
        point_at(value, target)
        return data

    parameters = {}
    try:
        scene.render.engine = "CYCLES"
        scene.cycles.device, scene.cycles.samples = "CPU", 32
        scene.cycles.use_denoising = True
        scene.cycles.seed = 0
        scene.render.resolution_x, scene.render.resolution_y = 480, 400
        scene.render.resolution_percentage = 100
        scene.render.threads_mode, scene.render.threads = "FIXED", 4
        scene.render.image_settings.file_format, scene.render.filepath = "PNG", output_path
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.exposure, scene.view_settings.gamma = 0, 1
        scene.unit_settings.system, scene.unit_settings.scale_length = "METRIC", 1
        world = new_data("worlds", "WoodLightWorld")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (.25,.25,.25,1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = .03
        scene.world = world

        floor = mat("WoodLightFloor", (.18,.18,.18), .7)
        mesh("WoodLightGround", [(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)], [(0,1,2,3)], floor)
        if case.startswith("wood_"):
            material = mat("DiagnosticWood", (.22,.095,.028), .44)
            subject = box("WoodSpecimen", (3,.9,.18), material)
            bevel = subject.modifiers.new("SmallEdgeBevel", "BEVEL")
            bevel.width, bevel.segments, bevel.harden_normals = .01, 3, True
            for polygon in subject.data.polygons:
                polygon.use_smooth = True
            parameters.update(dimensions=[3,.9,.18],coordinate_source="Object, self",grain_rotation=math.pi/2 if case=="wood_cross" else 0,
                              bump_distance=.04 if case=="wood_excess_bump" else .002 if case=="wood_bump" else 0)
            if case != "wood_flat":
                tree = material.node_tree
                def node(kind, name):
                    n = tree.nodes.new(kind)
                    n.name, n.label = name, name
                    return n
                tex = node("ShaderNodeTexCoord", "LocalCoordinates")
                orientation = node("ShaderNodeMapping", "GrainOrientation")
                orientation.vector_type = "POINT"
                orientation.inputs["Rotation"].default_value = (0,0,parameters["grain_rotation"])
                mapping = node("ShaderNodeMapping", "GrainFrequency")
                mapping.vector_type = "POINT"
                mapping.inputs["Location"].default_value = (.13,.37,.53)
                mapping.inputs["Scale"].default_value = (.32,2,2)
                tree.links.new(tex.outputs["Object"],orientation.inputs["Vector"])
                tree.links.new(orientation.outputs["Vector"],mapping.inputs["Vector"])
                wave = node("ShaderNodeTexWave", "BroadGrowthPattern")
                wave.wave_type, wave.rings_direction, wave.wave_profile = "RINGS", "X", "SIN"
                for name,value in {"Scale":3,"Distortion":8,"Detail":4,"Detail Scale":1.7,"Detail Roughness":.7}.items():
                    wave.inputs[name].default_value = value
                fine = node("ShaderNodeTexNoise", "FineFibres")
                fine.noise_dimensions, fine.noise_type, fine.normalize = "3D", "FBM", True
                fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 22, 2
                for texture in [wave,fine]:
                    tree.links.new(mapping.outputs["Vector"],texture.inputs["Vector"])
                scaled_fine = node("ShaderNodeMath", "SmallFibreContribution")
                scaled_fine.operation = "MULTIPLY"
                scaled_fine.inputs[1].default_value = .35
                tree.links.new(fine.outputs["Factor"],scaled_fine.inputs[0])
                field = node("ShaderNodeMath", "SharedWoodField")
                field.operation = "MULTIPLY_ADD"
                field.inputs[1].default_value = .65
                tree.links.new(wave.outputs["Factor"],field.inputs[0])
                tree.links.new(scaled_fine.outputs[0],field.inputs[2])
                colors = node("ShaderNodeValToRGB", "WoodColors")
                colors.color_ramp.elements[0].color, colors.color_ramp.elements[1].color = (.06,.022,.006,1),(.32,.15,.045,1)
                tree.links.new(field.outputs[0],colors.inputs["Factor"])
                bsdf = tree.nodes.get("Principled BSDF")
                tree.links.new(colors.outputs["Color"],bsdf.inputs["Base Color"])
                roughness = node("ShaderNodeMath", "BoundedRoughness")
                roughness.operation = "MULTIPLY_ADD"
                roughness.inputs[1].default_value, roughness.inputs[2].default_value = .2,.34
                tree.links.new(field.outputs[0],roughness.inputs[0])
                tree.links.new(roughness.outputs[0],bsdf.inputs["Roughness"])
                if parameters["bump_distance"]:
                    bump = node("ShaderNodeBump", "WoodRelief")
                    bump.inputs["Distance"].default_value = parameters["bump_distance"]
                    bump.inputs["Strength"].default_value, bump.inputs["Filter Width"].default_value = .4,.1
                    tree.links.new(field.outputs[0],bump.inputs["Height"])
                    tree.links.new(bump.outputs["Normal"],bsdf.inputs["Normal"])
                parameters["node_links"] = [[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in tree.links]
            target = (0,0,.1)
            area("WoodKey", (-1,-3,4), target, 650, 3)
            area("WoodReflection", (1,3,2.5), target, 350, 2)
            camera_position = (3.2,-4.2,3.6) if view=="front" else (-3.2,4.2,2.6)
        else:
            material = mat("ShadowSpecimen", (.18,.045,.02), .5)
            subject = box("ShadowSpecimen", (.7,.7,.9), material)
            target = (.35,.3,.25)
            size = .2 if "small" in case else 1.2
            normalized = "unnormalized" not in case
            light = area("SingleArea", (-3,-1,4), (0,0,0), 450, size, normalized, 1 if case=="area_exposure_plus1" else 0)
            parameters.update(light_energy=light.energy,light_normalize=light.normalize,light_size=light.size,
                              light_shape=light.shape,light_exposure=light.exposure,light_spread=light.spread,
                              light_position=[-3,-1,4],camera_exposure=0)
            camera_position = (3.5,-5.5,4)

        camera = new_data("cameras", "WoodLightCamera")
        camera.lens, camera.sensor_width = 55, 36
        camera_obj = obj("WoodLightCamera",camera)
        camera_obj.location = camera_position
        point_at(camera_obj,target)
        scene.camera = camera_obj
        with bpy.context.temp_override(scene=scene,view_layer=scene.view_layers[0]):
            depsgraph = bpy.context.evaluated_depsgraph_get()
            depsgraph.update()
            evaluated = subject.evaluated_get(depsgraph)
            geometry = evaluated.to_mesh()
            try:
                parameters["evaluated_geometry"] = {"vertices":len(geometry.vertices),"faces":len(geometry.polygons)}
            finally:
                evaluated.to_mesh_clear()
        bpy.ops.render.render(scene=scene.name,write_still=True)
        return {"case":case,"view":view,"image":output_path,"version":bpy.app.version_string,
                "engine":"CYCLES","device":"CPU","samples":32,"resolution":[480,400],"threads":4,
                "view_transform":"AgX","seed":0,"parameters":parameters,"production_preset":False}
    finally:
        for value in owned["objects"]:
            bpy.data.objects.remove(value,do_unlink=True)
        bpy.data.scenes.remove(scene)
        for kind in ["meshes","materials","lights","cameras","worlds"]:
            for value in owned[kind]:
                if value.users == 0:
                    getattr(bpy.data,kind).remove(value)
        assert bpy.context.scene == original_scene and bpy.data.filepath == original_file
