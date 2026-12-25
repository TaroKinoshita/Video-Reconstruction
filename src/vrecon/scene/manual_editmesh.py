"""Original finite BMesh extrusion/inset/solidify controls, Blender 5.2."""
import math
import bpy
import bmesh
from mathutils import Vector
from vrecon.scene.manual_construction import ResearchScene

CASES = ['plane_region','plane_zero','patch_region','patch_individual','cube_top','cube_all',
         'inset_region','inset_defaults','inset_individual','inset_patch_region','inset_no_even',
         'solidify_positive','solidify_negative','solidify_negative_reoriented','recess_flat','recess_depth']


def geometry(faces):
    return list(faces)+list({e for f in faces for e in f.edges})


def extrude(bm, faces, offset):
    result = bmesh.ops.extrude_face_region(bm,geom=geometry(faces))
    verts = [v for v in result['geom'] if isinstance(v,bmesh.types.BMVert)]
    bmesh.ops.translate(bm,verts=verts,vec=offset)


def build(case):
    bm = bmesh.new()
    if case.startswith('cube_') or case.startswith('recess_'):
        bmesh.ops.create_cube(bm,size=2)
    else:
        coords = [(-1,-.5,0),(0,-.5,0),(1,-.5,0),(-1,.5,0),(0,.5,0),(1,.5,0)]
        if case.startswith('patch_') or case in ['inset_individual','inset_patch_region']:
            verts = [bm.verts.new(p) for p in coords]
            for idx in [(0,1,4,3),(1,2,5,4)]:bm.faces.new([verts[i] for i in idx])
        else:
            verts = [bm.verts.new(p) for p in [(-1,-.5,0),(1,-.5,0),(1,.5,0),(-1,.5,0)]]
            bm.faces.new(verts)
    bm.normal_update(); faces = list(bm.faces)
    if case in ['plane_region','plane_zero','patch_region']:
        extrude(bm,faces,(0,0,0 if case=='plane_zero' else .3))
    elif case=='patch_individual':
        out = bmesh.ops.extrude_discrete_faces(bm,faces=faces)
        for face in out['faces']:
            bmesh.ops.translate(bm,verts=list(face.verts),vec=(0,0,.3))
    elif case.startswith('cube_'):
        selected = faces if case=='cube_all' else [f for f in faces if f.normal.z>.9]
        extrude(bm,selected,(0,0,.3))
    elif case.startswith('inset_'):
        if case=='inset_individual':
            bmesh.ops.inset_individual(bm,faces=faces,thickness=.1,depth=0,use_even_offset=True,use_interpolate=True)
        elif case=='inset_defaults':
            bmesh.ops.inset_region(bm,faces=faces,thickness=.1)
        else:
            bmesh.ops.inset_region(bm,faces=faces,thickness=.1,depth=0,use_boundary=True,
                use_even_offset=case!='inset_no_even',use_interpolate=True)
    elif case.startswith('solidify_'):
        bmesh.ops.solidify(bm,geom=geometry(faces),thickness=.2 if case=='solidify_positive' else -.2)
        if case=='solidify_negative_reoriented':bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    elif case.startswith('recess_'):
        top = next(f for f in faces if f.normal.z>.9)
        bmesh.ops.inset_region(bm,faces=[top],thickness=.2,depth=0,use_boundary=True,use_even_offset=True,use_interpolate=True)
        if case=='recess_depth':extrude(bm,[top],(0,0,-.25))
    bm.normal_update()
    return bm


def metrics(bm):
    remaining = set(bm.verts); components = []
    while remaining:
        queue = [remaining.pop()]; connected = []
        while queue:
            v = queue.pop(); connected.append(v)
            for e in v.link_edges:
                other = e.other_vert(v)
                if other in remaining:remaining.remove(other);queue.append(other)
        components.append(len(connected))
    positions = [list(v.co) for v in bm.verts]
    rounded = [tuple(round(c,6) for c in p) for p in positions]
    return {'vertices':len(bm.verts),'edges':len(bm.edges),'faces':len(bm.faces),
        'component_vertex_counts':sorted(components),'boundary_edges':sum(e.is_boundary for e in bm.edges),
        'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),
        'winding_discontinuities':sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
        'zero_length_edges':sum(e.calc_length()<1e-7 for e in bm.edges),
        'zero_area_faces':sum(f.calc_area()<1e-7 for f in bm.faces),
        'coincident_vertex_pairs':sum(rounded[i]==rounded[j] for i in range(len(rounded)) for j in range(i)),
        'signed_volume':bm.calc_volume(signed=True),
        'bounds':[[min(p[k] for p in positions) for k in range(3)],[max(p[k] for p in positions) for k in range(3)]],
        'vertices_coordinates':positions,
        'face_centers_and_normals':[{'center':list(f.calc_center_median()),'normal':list(f.normal),'area':f.calc_area()} for f in bm.faces]}


def probe():
    result = {'version':bpy.app.version_string,'cases':{},'scope':'Finite original BMesh controls in local unit-scale coordinates; not arbitrary topology, self-intersection or UI-cancellation certification.'}
    for case in CASES:
        bm = build(case)
        try:result['cases'][case] = metrics(bm)
        finally:bm.free()
    return result


def render_case(case,path):
    assert case in ['recess_flat','recess_depth']
    with ResearchScene() as r:
        s = r.scene;s.render.engine = 'CYCLES';s.cycles.device,s.cycles.samples = 'CPU',24
        s.cycles.use_denoising = False;s.render.threads_mode,s.render.threads = 'FIXED',4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage = 480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode = 'PNG','RGBA'
        s.render.image_settings.color_depth = '8';s.render.filepath = path
        s.view_settings.view_transform,s.view_settings.look = 'AgX','None'
        s.view_settings.exposure,s.view_settings.gamma = 0,1
        s.view_settings.use_curve_mapping = s.view_settings.use_white_balance = False
        world = r.data('worlds','RecessWorld');world.use_nodes = True
        world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .1;s.world = world
        mat = r.material('Panel',(.2,.35,.45));mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value = .45
        mesh = r.data('meshes','InsetRecess');bm = build(case)
        try:
            report = metrics(bm)
            # Slight material distinction makes the inset boundary visible without implying a gap.
            for face in bm.faces:face.material_index = int(face.calc_center_median().z>.6 and face.normal.z>.9 and face.calc_area()>2)
            bm.to_mesh(mesh)
        finally:bm.free()
        inner = r.material('InsetFace',(.16,.29,.38));mesh.materials.append(mat);mesh.materials.append(inner)
        obj = r.obj('Panel',mesh)
        floor = r.material('Floor',(.12,.12,.12));base = r.box('Floor',(6,6,.05),floor);base.location.z = -1.05
        lightdata = r.data('lights','Area','AREA');lightdata.energy,lightdata.size = 500,3
        light = r.obj('Area',lightdata);light.location = (-3,-4,6)
        light.rotation_euler = (-light.location).to_track_quat('-Z','Y').to_euler()
        camdata = r.data('cameras','Camera');camdata.type,camdata.ortho_scale = 'ORTHO',3.7
        cam = r.obj('Camera',camdata);cam.location = (3,-4,5)
        cam.rotation_euler = (-cam.location).to_track_quat('-Z','Y').to_euler();s.camera = cam
        with bpy.context.temp_override(scene=s,view_layer=s.view_layers[0]):bpy.ops.render.render(write_still=True)
        return {'case':case,'image':path,'render_invocations':1,'parameters':report,
            'limits':'One closed cube, inset .2, recess 0/-.25 local units. No bevel, cut-through, separate insert or material calibration.'}
