"""Export original Blender shop to GLB and native Unreal geometry buffers. X reflection changes winding."""
from pathlib import Path
from mathutils import Vector
from math import radians
import math, json, bpy, gzip, collections

def deliver(sc,boxes,control,here,run,args):
    b=run/'qa'
    name='Shell' if control else 'Pharmacy'
    objs=list(sc.objects)
    # Convert the offline sign only. In the engine the same text follows the active language.
    for obj in objs:
        if obj.type=='FONT':
            deps=bpy.context.evaluated_depsgraph_get()
            mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
            replacement=bpy.data.objects.new('Lettering',mesh)
            sc.collection.objects.link(replacement)
            replacement.matrix_world=obj.matrix_world
            replacement['offline']=True
            bpy.data.objects.remove(obj,do_unlink=True)
            uv=mesh.uv_layers.new(name='Legend')
            for loop in mesh.loops:
                x,y,z=mesh.vertices[loop.vertex_index].co
                uv.data[loop.index].uv=(x+z*.5,y+z*.4)
    import bmesh
    for data in {ob.data for ob in sc.objects if ob.type=='MESH'}:
        if any(len(p.vertices)>4 for p in data.polygons):
            bm=bmesh.new()
            bm.from_mesh(data)
            bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
            bm.to_mesh(data)
            bm.free()
            data.update()
    bpy.context.view_layer.update()
    if not control:
        records=collections.defaultdict(list)
        counts=collections.Counter()
        for o in sc.objects:
            if o.type!='MESH' or o.get('offline') or o.get('dynamic'): continue
            mesh=o.data
            uv=mesh.uv_layers.active
            assert uv, o.name
            mesh.calc_loop_triangles()
            lod=o.get('lod', 1 if o.dimensions.z>.40 or o.dimensions.length>2.3 else 0)
            if o.get('shop_fitting') and o.dimensions.z<.4: lod=0
            matrix=o.matrix_world
            nt=matrix.to_3x3().inverted().transposed()
            coords=[matrix@v.co for v in mesh.vertices]
            for tri in mesh.loop_triangles:
                key=mesh.materials[tri.material_index].name.removeprefix('Pharmacy_')
                row=records[key]
                norm=(nt@tri.normal).normalized()
                if not norm.length: continue
                row.append(lod)
                for i in tri.loops:
                    x,y,z=coords[mesh.loops[i].vertex_index]
                    u,v=uv.data[i].uv
                    row.extend([round(t,5) for t in (-100*x,100*y,100*z,-norm.x,norm.y,norm.z,u,1-v)])
                for l in range(lod+1): counts[l]+=1
        print('UNREAL',dict(counts),list(records))
        collision=[[round(100*t,3) for t in (-c,y,z,-x,d,h)] for x,y,z,c,d,h in boxes]
        (here/'boxes.json').write_text(json.dumps(collision,indent=1)+'\n')
        with gzip.open(here/'geometry.json.gz','wt',compresslevel=5) as f: json.dump(records,f,separators=(',',':'))
    world=bpy.data.worlds.new('Atlantic morning')
    sc.world=world
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.73,.84,1,1)
    bg.inputs[1].default_value=.68
    def add(kind,pt,target,power,size,colour):
        lamp=bpy.data.lights.new(kind,kind)
        obj=bpy.data.objects.new(kind,lamp)
        sc.collection.objects.link(obj)
        obj.location=pt
        obj.rotation_euler=(Vector(target)-Vector(pt)).to_track_quat('-Z','Y').to_euler()
        lamp.energy=power
        lamp.color=colour
        if kind=='AREA':
            lamp.shape='RECTANGLE'
            lamp.size=size
            lamp.size_y=.32
        else: lamp.angle=.065
        return obj
    sun=add('SUN',(-5,-8,8),(0,0,0),3.7,0,(1,.897,.76))
    for x in (-2.6,0,2.6):
        for y in (-1.98,1.98): add('AREA',(x,y,2.94),(x,y,0),58,1.55,(1,.921,.802))
    sc.render.engine='CYCLES'
    sc.cycles.samples=6
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=4
    sc.cycles.transparent_max_bounces=12
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1024
    sc.render.resolution_y=640
    sc.render.image_settings.file_format='PNG'
    views={
        'Street':((-6.96,-13.80,1.64),(-.95,-4.55,2.44),32),
        'Interior':((.13,-3.22,1.63),(0,1.83,1.37),21),
        'Counter':((-2.4,-.79,1.54),(-.38,1.36,1.14),38),
        'Door':((1.33,-5.51,1.37),(1.32,-4.35,1.22),35),
        'Window':((-2.4,-5.96,1.48),(-3.3,-3.42,1.16),34),
        'Reverse':((-1.4,3.54,1.70),(.13,-2.61,1.4),22),
        'Rear':((5.95,15.8,5.5),(0,0,3.7),30),
        'Profile':((13,-8,4.76),(0,0,3.67),27),
        'Ceiling':((-2.4,-1.69,1.82),(-1.78,1.41,3.04),20),
        'Balcony':((-4.57,-7.42,4.92),(-1.5,-4.37,4.67),36),
        'Cabinet':((-2.36,2.50,1.37),(-2.36,4,1.08),26)}
    for nm,(pt,target,f) in views.items():
        data=bpy.data.cameras.new(nm)
        cam=bpy.data.objects.new('Camera '+nm,data)
        sc.collection.objects.link(cam)
        cam.location=pt
        cam.rotation_euler=(Vector(target)-Vector(pt)).to_track_quat('-Z','Y').to_euler()
        data.lens=f
        data.clip_start=.025
    sc.camera=sc.objects['Camera Street']
    if not control:
        bpy.ops.object.select_all(action='DESELECT')
        for o in sc.objects:
            if o.type=='MESH' and o.name!='Offline asphalt': o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(run/'Pharmacy.glb'),export_format='GLB',use_selection=True,
            export_tangents=True,export_yup=True,export_cameras=False,export_lights=False,export_extras=True)
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                area.spaces.active.region_3d.view_perspective='CAMERA'
                area.spaces.active.overlay.show_overlays=False
                area.spaces.active.shading.color_type='TEXTURE'
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(run/'Pharmacy.blend'),compress=True)
    if 'quick' in args: return
    if control:
        base=bpy.data.materials.new('Clay')
        base.diffuse_color=(.5,.5,.5,1)
        sc.view_layers[0].material_override=base
    for v in (['Street','Profile','Rear'] if control else ['Street','Interior','Counter','Reverse']):
        sc.camera=sc.objects['Camera '+v]
        sc.render.filepath=str(b/(name+'-'+v+'.png'))
        bpy.ops.render.render(write_still=True)
