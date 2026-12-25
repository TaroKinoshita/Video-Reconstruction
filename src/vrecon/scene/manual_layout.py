"""Original scene-organization probes and synthetic visual controls for Blender 5.2."""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from vrecon.scene.manual_construction import ResearchScene

CASES = ['door_hinge','door_center','mesh_shared','mesh_unique','collection_instance','collection_real']


class LayoutScene(ResearchScene):
    def __init__(self):
        super().__init__()
        self.collections = []

    def __exit__(self,kind,value,traceback):
        try:
            return super().__exit__(kind,value,traceback)
        finally:
            for collection in reversed(self.collections):
                bpy.data.collections.remove(collection,do_unlink=True)

    def collection(self,name,linked=True):
        col = bpy.data.collections.new('ManualResearch_'+name)
        self.collections.append(col)
        if linked:
            self.scene.collection.children.link(col)
        return col

    def copy_object(self,obj,unique_mesh=False):
        copy = obj.copy()
        copy.name = 'ManualResearch_Copy'
        self.owned['objects'].append(copy)
        self.scene.collection.objects.link(copy)
        if unique_mesh:
            copy.data = obj.data.copy()
            self.owned['meshes'].append(copy.data)
        return copy

    def operate(self,obj,name,**kwargs):
        before = {kind:set(getattr(bpy.data,kind)) for kind in ['objects','meshes','collections']}
        layer = self.scene.view_layers[0]
        layer.update()
        layer.objects.active = obj
        for item in self.scene.objects:
            item.select_set(item==obj,view_layer=layer)
        try:
            with bpy.context.temp_override(scene=self.scene,view_layer=layer,object=obj,active_object=obj,
                    selected_objects=[obj],selected_editable_objects=[obj]):
                return list(getattr(bpy.ops.object,name)(**kwargs))
        finally:
            for kind in ['objects','meshes','collections']:
                added = set(getattr(bpy.data,kind))-before[kind]
                if kind=='collections':
                    self.collections.extend(added)
                else:
                    self.owned[kind].extend(added)


def update(r):
    r.scene.view_layers[0].update()


def points(obj):
    return [list(obj.matrix_world @ v.co) for v in obj.data.vertices]


def error(a,b):
    return max((Vector(x)-Vector(y)).length for x,y in zip(a,b))


def keep_parent(r,child,parent):
    update(r)
    world = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = world
    update(r)


def rebase_origin(r,obj,pivot):
    # This bounded helper changes one unique mesh only, without context-sensitive ops.
    if obj.data.users!=1:
        raise ValueError('Make this mesh single-user before rebasing its origin')
    update(r)
    world = obj.matrix_world.copy()
    obj.data.transform(Matrix.Translation(-Vector(pivot)))
    obj.matrix_world = world @ Matrix.Translation(Vector(pivot))
    update(r)


def fixture(r):
    source = r.collection('Source',linked=False)
    mat = r.material('Blue',(.08,.25,.5))
    base = r.box('Base',(.8,.5,.15),mat)
    cap = r.box('Cap',(.22,.22,.6),mat)
    cap.location = (.2,0,.15)
    keep_parent(r,cap,base)
    for obj in [base,cap]:
        source.objects.link(obj)
        r.scene.collection.objects.unlink(obj)
    source.instance_offset = (1,0,0)
    inst = r.obj('Instancer',None)
    inst.instance_type,inst.instance_collection = 'COLLECTION',source
    inst.location = (1,0,0)
    update(r)
    return source,base,cap,inst


def instance_records(r):
    with bpy.context.temp_override(scene=r.scene,view_layer=r.scene.view_layers[0]):
        dg = bpy.context.evaluated_depsgraph_get();dg.update()
        return [{'object':i.object.original.name,'matrix_world':[list(row) for row in i.matrix_world]}
                for i in dg.object_instances if i.is_instance]


def probe():
    result = {'version':bpy.app.version_string,'scope':'Local static mesh/object/collection probes, not library or animation certification'}
    with LayoutScene() as r:
        mat = r.material('Shared',(.2,.3,.4))
        a = r.box('Original',(.4,.4,1),mat)
        b,c = r.copy_object(a),r.copy_object(a,True)
        b.location.x,c.location.x = 1,2
        a.data.vertices[4].co.z += .3
        a.data.update();update(r)
        assert b.data is a.data and c.data is not a.data
        assert abs(b.data.vertices[4].co.z-1.3)<1e-5 and abs(c.data.vertices[4].co.z-1)<1e-5
        assert a.data.materials[0] is c.data.materials[0]
        material_copy = mat.copy();r.owned['materials'].append(material_copy)
        c.data.materials[0] = material_copy
        material_copy.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.7,.1,.1,1)
        b.lock_location = (True,True,True)
        b.location.x = 1.5;update(r)
        assert abs(b.location.x-1.5)<1e-6
        result['sharing'] = {'object_names':[x.name for x in [a,b,c]],'mesh_names':[x.data.name for x in [a,b,c]],
            'shared_mesh_users':a.data.users,'top_vertex_z':[x.data.vertices[4].co.z for x in [a,b,c]],
            'copied_mesh_material_was_shared':True,'explicit_material_copy_is_independent':c.data.materials[0] is not mat,
            'locked_location_changed_by_python':b.location.x}
        p = r.obj('Root',None);p.location=(2,1,0);p.rotation_euler.z=.4;p.scale=(1.2,1.2,1.2)
        child = r.box('Child',(.3,.4,.5),mat);child.location=(.7,-.3,.2);update(r)
        before=points(child);keep_parent(r,child,p)
        keep_error=error(before,points(child));assert keep_error<1e-5
        p.location.x += .5;update(r)
        moved_error=error([[v[0]+.5,v[1],v[2]] for v in before],points(child));assert moved_error<1e-5
        child.matrix_parent_inverse=Matrix.Identity(4);update(r)
        clear_inverse_error=error(before,points(child));assert clear_inverse_error>.1
        result['parenting']={'keep_world_vertex_error':keep_error,'parent_translation_vertex_error':moved_error,
            'clear_inverse_moves_child':clear_inverse_error,'parent_still_assigned':child.parent==p}
        shear_parent = r.obj('Nonuniform',None);shear_parent.scale=(2,1,1)
        sheared = r.box('Sheared',(.4,.4,.4),mat);sheared.parent=shear_parent;sheared.rotation_euler.z=math.pi/4
        update(r);world=sheared.matrix_world.copy();before=points(sheared)
        sheared.parent=None;sheared.matrix_world=world;update(r)
        shear_error=error(before,points(sheared));assert shear_error>.01
        result['shear']={'unparent_restore_world_vertex_error':shear_error,'preserved_exact_shape':False,
            'reason':'Sheared world matrix is not representable by standalone object location/rotation/scale'}
        unique = r.box('Origin',(.4,.4,.6),mat);unique.location=(.5,.6,.1);unique.rotation_euler.z=.6;unique.scale=(1.3,.7,1)
        update(r);before=points(unique);rebase_origin(r,unique,(-.2,0,0))
        origin_error=error(before,points(unique));assert origin_error<1e-5
        result['origin']={'world_vertex_error_after_rebase':origin_error,'new_world_origin':list(unique.matrix_world.translation)}
        col1,col2 = r.collection('A'),r.collection('B')
        col1.objects.link(a);col2.objects.link(a)
        r.scene.collection.objects.unlink(a);update(r)
        memberships=len(a.users_collection);assert memberships==2
        col1.objects.unlink(a);update(r)
        assert a.name in r.scene.objects and a.name in bpy.data.objects
        col2.objects.unlink(a);update(r)
        assert a.name not in r.scene.objects and a.name in bpy.data.objects
        r.scene.collection.objects.link(a)
        result['collections']={'two_memberships_same_object':memberships,'one_link_removed_object_stays_in_scene':True,
            'last_link_removed_stays_in_database':True,'last_link_removed_absent_from_scene':True}
        copied=r.copy_object(a,True);copied.scale=(2,1,1);update(r);before=points(copied)
        applied=r.operate(copied,'transform_apply',location=False,rotation=False,scale=True,isolate_users=False)
        update(r);apply_error=error(before,points(copied));assert apply_error<1e-5
        assert max(abs(v-1) for v in copied.scale)<1e-6
        result['apply_scale']={'operator_result':applied,'world_vertex_error':apply_error,'scale_after':list(copied.scale),
            'scope':'Unique local mesh, no modifiers/children; operator defaults explicitly overridden'}
    with LayoutScene() as r:
        source,base,cap,inst=fixture(r)
        before=instance_records(r);assert len(before)==2
        old=set(bpy.data.objects)
        realized=r.operate(inst,'duplicates_make_real',use_base_parent=True,use_hierarchy=True)
        update(r);new=list(set(bpy.data.objects)-old)
        assert len(new)==2 and len(instance_records(r))==0
        assert inst.instance_type=='NONE'
        assert all(obj.data in [base.data,cap.data] for obj in new)
        assert any(obj.parent==inst for obj in new) and any(obj.parent in new for obj in new)
        # Match each realized object to its evaluated instance world matrix.
        matrix_error=max(min(max(abs(obj.matrix_world[i][j]-rec['matrix_world'][i][j]) for i in range(4) for j in range(4))
            for rec in before if rec['object'] in [base.name,cap.name] and obj.data==bpy.data.objects[rec['object']].data) for obj in new)
        assert matrix_error<1e-5
        result['realization']={'before':before,'operator_result':realized,'new_objects':[
            {'name':obj.name,'mesh':obj.data.name,'mesh_users':obj.data.users,'parent':obj.parent.name if obj.parent else None} for obj in new],
            'remaining_generated_instances':0,'world_matrix_error':matrix_error,'geometry_still_shared':True,
            'scope':'Local source collection, one level, two static mesh objects; both hierarchy flags enabled'}
    result['assertions_passed']=True
    return result


def render_case(case,path):
    if case not in CASES:raise ValueError(case)
    with LayoutScene() as r:
        s=r.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=32;s.cycles.seed=0
        s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=False
        s.cycles.denoiser='OPENIMAGEDENOISE';s.render.threads_mode='FIXED';s.render.threads=4
        s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=480,400,100
        s.render.image_settings.file_format,s.render.image_settings.color_mode,s.render.image_settings.color_depth='PNG','RGBA','8'
        s.view_settings.view_transform,s.view_settings.look='AgX','None';s.view_settings.exposure=0;s.view_settings.gamma=1
        s.view_settings.use_curve_mapping=s.view_settings.use_white_balance=False;s.display_settings.display_device='sRGB'
        mat=r.material('Wood',(.35,.15,.05));params={}
        if case.startswith('door'):
            door=r.box('Door',(.9,.06,2),mat);update(r)
            if case=='door_hinge':rebase_origin(r,door,(-.45,0,0))
            door.rotation_euler.z=math.pi/4
            frame=r.material('Frame',(.12,.2,.3))
            for x in [-.5,.5]:
                post=r.box('Post',(.08,.1,2.1),frame);post.location.x=x
            top=r.box('Lintel',(1.08,.1,.08),frame);top.location.z=2.06
            target=(0,0,1);camera_pos=(3,-4,2.7)
            update(r);params={'rotation_radians':door.rotation_euler.z,'origin':list(door.matrix_world.translation),'door_vertices':points(door)}
        elif case.startswith('mesh'):
            a=r.box('A',(.55,.45,.8),mat);a.location.x=-.8
            b=r.copy_object(a,case=='mesh_unique');b.location.x=.8
            for vertex in a.data.vertices:
                if vertex.co.z>.4:vertex.co.x+=.28
            a.data.update();target=(0,0,.4);camera_pos=(3,-5,2.8)
            params={'object_count':2,'mesh_shared':a.data==b.data,'material_shared':a.data.materials[0]==b.data.materials[0]}
        else:
            source,base,cap,inst=fixture(r)
            params={'before_instances':instance_records(r),'source_linked_to_scene':False,'instance_offset':list(source.instance_offset)}
            if case=='collection_real':
                old=set(bpy.data.objects)
                params['operator_result']=r.operate(inst,'duplicates_make_real',use_base_parent=True,use_hierarchy=True)
                update(r);new=set(bpy.data.objects)-old
                params['real_objects']=[{'name':obj.name,'data':obj.data.name,'parent':obj.parent.name if obj.parent else None} for obj in new]
            target=(0,0,.35);camera_pos=(2.6,-4,2.5)
        floor=r.material('Floor',(.2,.2,.2));r.mesh('Floor',[(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[(0,1,2,3)],floor)
        world=r.data('worlds','World');world.use_nodes=True;world.node_tree.nodes.get('Background').inputs['Strength'].default_value=.15;s.world=world
        light=r.data('lights','Area','AREA');light.energy,light.size=500,2
        lamp=r.obj('Area',light);lamp.location=(-2,-3,4);lamp.rotation_euler=(Vector(target)-lamp.location).to_track_quat('-Z','Y').to_euler()
        cam=r.data('cameras','Camera');cam.type,cam.ortho_scale='ORTHO',3.3
        camera=r.obj('Camera',cam);camera.location=camera_pos;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();s.camera=camera
        s.render.filepath=path;bpy.ops.render.render(scene=s.name,write_still=True)
        return {'case':case,'image':path,'version':bpy.app.version_string,'engine':'CYCLES','device':'CPU','samples':32,
            'threads':4,'seed':0,'resolution':[480,400],'adaptive_sampling':False,'denoising':'CPU OIDN','view':'AgX',
            'render_invocations':1,'parameters':params,'production_preset':False}
