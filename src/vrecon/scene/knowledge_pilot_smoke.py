"""Original disposable fixture, sent as source to the isolated Blender MCP."""
import bpy
import bmesh
import json
from mathutils import Vector


def build(output):
    scene = bpy.data.scenes.new('KnowledgePilotSmoke')
    bpy.context.window.scene = scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 8
    scene.render.resolution_x = 320
    scene.render.resolution_y = 240
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = output + '/smoke.png'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1
    scene.world = bpy.data.worlds.new('PilotWorld')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.08,.08,.08,1)
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .3

    def box(name, size, location):
        verts = [(x*size[0]/2,y*size[1]/2,z*size[2]/2) for x,y,z in
            [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        mesh = bpy.data.meshes.new(name+'Mesh')
        mesh.from_pydata(verts, [], [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.location = location
        return obj

    floor = box('PilotFloor', (5,5,.1), (0,0,-.05))
    left = box('PilotMappedProp', (1.4,1,1.2), (-.9,0,.6))
    right = box('PilotBeveledProp', (1,1,1.4), (.9,0,.7))
    uv = left.data.uv_layers.new(name='PilotUV')
    for poly in left.data.polygons:
        for loop_index, coord in zip(poly.loop_indices, [(0,0),(1.4,0),(1.4,1),(0,1)]):
            uv.uv[loop_index].vector = coord
    material = bpy.data.materials.new('PilotNamedMapChecker')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    binding = nodes.new('ShaderNodeUVMap')
    binding.uv_map = 'PilotUV'
    checker = nodes.new('ShaderNodeTexChecker')
    checker.inputs['Scale'].default_value = 5
    checker.inputs['Color1'].default_value = (.025,.07,.15,1)
    checker.inputs['Color2'].default_value = (.7,.7,.7,1)
    material.node_tree.links.new(binding.outputs['UV'], checker.inputs['Vector'])
    material.node_tree.links.new(checker.outputs['Color'], nodes.get('Principled BSDF').inputs['Base Color'])
    nodes.get('Principled BSDF').inputs['Roughness'].default_value = .6
    left.data.materials.append(material)
    bevel = right.modifiers.new('PilotBevel', 'BEVEL')
    bevel.width = .08
    bevel.segments = 3
    camera_data = bpy.data.cameras.new('PilotCamera')
    camera = bpy.data.objects.new('PilotCamera', camera_data)
    scene.collection.objects.link(camera)
    camera.location = (4,-6,4)
    camera.rotation_euler = (Vector((0,0,.5))-camera.location).to_track_quat('-Z','Y').to_euler()
    camera_data.lens = 48
    scene.camera = camera
    lamp_data = bpy.data.lights.new('PilotArea', 'AREA')
    lamp_data.energy = 700
    lamp_data.shape = 'DISK'
    lamp_data.size = 4
    lamp = bpy.data.objects.new('PilotArea',lamp_data)
    scene.collection.objects.link(lamp)
    lamp.location = (0,-3,5)
    lamp.rotation_euler = (Vector((0,0,.5))-lamp.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.render.render(scene=scene.name, write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=output+'/smoke.blend')
    print(json.dumps(measure()))


def measure():
    scene = bpy.data.scenes['KnowledgePilotSmoke']
    meshes = sorted([o for o in scene.objects if o.type == 'MESH'], key=lambda o:o.name)
    reports = []
    for obj in meshes:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        reports.append(dict(name=obj.name, vertices=len(bm.verts), faces=len(bm.faces),
            boundary_edges=sum(e.is_boundary for e in bm.edges), nonmanifold_edges=sum(not e.is_manifold for e in bm.edges)))
        bm.free()
    return dict(version=bpy.app.version_string, engine=scene.render.engine, filepath=bpy.data.filepath.replace('\\','/'),
        scene=scene.name, objects=len(scene.objects), separate_meshes=len(meshes), mesh_reports=reports,
        shader_uv=next(n.uv_map for n in bpy.data.materials['PilotNamedMapChecker'].node_tree.nodes if n.type=='UVMAP'),
        bevel_segments=bpy.data.objects['PilotBeveledProp'].modifiers['PilotBevel'].segments,
        image=scene.render.filepath.replace('\\','/'), scope='Original fixture, three closed parts, named UV/checker and bevel; no full-room reconstruction or knowledge-effect benchmark.')
