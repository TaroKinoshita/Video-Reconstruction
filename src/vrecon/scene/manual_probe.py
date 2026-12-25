"""Small original geometry probes for the Blender 5.2 manual research.

Run inside Blender: import this module and call run(). No rendering is performed.
Uses a temporary scene and removes its own data; existing scenes are preserved.
"""
import bpy


def run():
    original_scene = bpy.context.scene
    original_file = bpy.data.filepath
    scene = bpy.data.scenes.new("ManualResearch_Probe")
    objects, meshes, materials = [], [], []

    def mesh_object(name, vertices, faces):
        mesh = bpy.data.meshes.new(name)
        meshes.append(mesh)
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        objects.append(obj)
        scene.collection.objects.link(obj)
        return obj

    def evaluated(obj):
        with bpy.context.temp_override(scene=scene, view_layer=scene.view_layers[0]):
            depsgraph = bpy.context.evaluated_depsgraph_get()
            depsgraph.update()
            result = obj.evaluated_get(depsgraph)
            mesh = result.to_mesh()
            try:
                world = [result.matrix_world @ v.co for v in mesh.vertices]
                return {"vertices": len(mesh.vertices), "faces": len(mesh.polygons),
                        "attributes": [a.name for a in mesh.attributes],
                        "unique_positions": len({tuple(round(c, 6) for c in v) for v in world}),
                        "z_extent": [min(v.z for v in world), max(v.z for v in world)],
                        "material_face_counts": {str(i): sum(p.material_index == i for p in mesh.polygons)
                                                 for i in sorted({p.material_index for p in mesh.polygons})}}
            finally:
                result.to_mesh_clear()

    result = {"version": bpy.app.version_string, "evidence": "RNA assignment and evaluated geometry; not visual validation"}
    try:
        plane = mesh_object("ProbePlane", [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [(0, 1, 2, 3)])
        solid = plane.modifiers.new("ProbeSolidify", "SOLIDIFY")
        solid.thickness, solid.offset = 0.02, 0.0
        result["solidify_unit_scale"] = evaluated(plane)
        plane.scale = (1, 1, 3)
        result["solidify_nonuniform_scale"] = evaluated(plane)
        plane.scale = (1, 1, 1)
        solid.thickness = 0.0
        result["solidify_zero_thickness"] = evaluated(plane)
        solid.thickness = 0.02
        solid.use_rim_only = True
        solid.solidify_mode = "EXTRUDE"
        result["solidify_simple_rim_only"] = evaluated(plane)
        solid.solidify_mode = "NON_MANIFOLD"
        result["solidify_complex_rim_only"] = evaluated(plane)
        solid.solidify_mode, solid.use_rim_only = "EXTRUDE", False
        for i in range(3):
            mat = bpy.data.materials.new(f"ManualResearch_Material{i}")
            materials.append(mat)
            plane.data.materials.append(mat)
        plane.data.polygons[0].material_index = 1
        solid.material_offset, solid.material_offset_rim = 1, -1
        result["solidify_relative_materials"] = evaluated(plane)

        cube = mesh_object("ProbeCube", [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
                                          (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)],
                           [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)])
        bevel = cube.modifiers.new("ProbeBevel", "BEVEL")
        bevel.width, bevel.segments, bevel.limit_method = 0.02, 3, "ANGLE"
        bevel.harden_normals = True
        result["bevel_cube"] = evaluated(cube)
        weighted = cube.modifiers.new("ProbeWeightedNormal", "WEIGHTED_NORMAL")
        weighted.keep_sharp, weighted.use_face_influence = True, True
        bevel.face_strength_mode = "FSTR_AFFECTED"
        result["bevel_weighted_normal"] = evaluated(cube)

        assignments = {}
        for modifier, names in [(bevel, ["offset_type", "limit_method", "miter_inner", "miter_outer", "vmesh_method", "face_strength_mode"]),
                                (solid, ["solidify_mode", "nonmanifold_thickness_mode", "nonmanifold_boundary_mode"])]:
            for name in names:
                prop = modifier.bl_rna.properties[name]
                old = getattr(modifier, name)
                checked = []
                for enum in prop.enum_items:
                    setattr(modifier, name, enum.identifier)
                    if getattr(modifier, name) != enum.identifier:
                        raise AssertionError(f"Assignment did not persist: {name}")
                    checked.append(enum.identifier)
                setattr(modifier, name, old)
                assignments[f"{modifier.type}.{name}"] = checked
        result["enum_assignments"] = assignments
        assert abs(result["solidify_unit_scale"]["z_extent"][1] - 0.01) < 1e-6
        assert abs(result["solidify_nonuniform_scale"]["z_extent"][1] - 0.03) < 1e-6
        assert result["solidify_zero_thickness"]["vertices"] > result["solidify_zero_thickness"]["unique_positions"]
        assert result["solidify_simple_rim_only"]["faces"] == 5
        assert result["solidify_complex_rim_only"]["faces"] == 4
        assert result["solidify_relative_materials"]["material_face_counts"] == {"0": 4, "1": 1, "2": 1}
        assert result["bevel_cube"]["vertices"] > 8
        assert bpy.context.scene == original_scene and bpy.data.filepath == original_file
        result["assertions_passed"] = True
        return result
    finally:
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        for mesh in meshes:
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
        for mat in materials:
            if mat.users == 0:
                bpy.data.materials.remove(mat)
        bpy.data.scenes.remove(scene)
