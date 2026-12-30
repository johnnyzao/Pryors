"""Private, playable variant of the five-slot church. Original packages stay intact."""
from pathlib import Path
import gzip
import json
import math
import court_routes

SLOTS = ['SP_SteelProps','SP_Granite','SP_Plaster','SP_Clay','SP_Limestone','Granite','Ashlar','Iron']


def data():
    bundle=json.loads(gzip.decompress(Path(__file__).with_name('SerraCourt.json.gz').read_bytes()))
    assert all(list(level)==SLOTS for level in bundle['levels'])
    assert len(bundle['levels'])==3 and len(bundle['boxes'])>50
    return bundle


def path(obj):
    return obj.get_path_name().split('.')[0]


def fields(obj,**attrs):
    for k,v in attrs.items():
        obj.set_editor_property(k,v)
    return obj


def check(ue,mesh,original,target,bundle):
    assert isinstance(mesh,ue.StaticMesh) and path(mesh)==target
    assert ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).get_lod_count(mesh)==3
    assert len(mesh.get_editor_property('static_materials'))==len(SLOTS)
    for i in range(5):
        assert path(mesh.get_material(i))==path(original.get_material(i))
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    expected=[sum(len(x)//24 for x in level.values()) for level in bundle['levels']]
    assert all(abs(n-w)<=max(2,w*.002) for n,w in zip(counts,expected)),(counts,expected)
    body=mesh.get_editor_property('body_setup')
    assert body.get_editor_property('collision_trace_flag')==ue.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX
    geom=body.get_editor_property('agg_geom')
    assert not any(geom.get_editor_property(k) for k in ('convex_elems','sphere_elems','sphyl_elems'))
    boxes=geom.get_editor_property('box_elems')
    assert len(boxes)==len(bundle['boxes'])
    for box,(part,x,y,z,w,d,h,yaw) in zip(boxes,bundle['boxes']):
        v=box.get_editor_property('center')
        assert math.dist((v.x,v.y,v.z),(x,y,z))<.035,part
        assert math.dist([box.get_editor_property(k) for k in ('x','y','z')],(w,d,h))<.035,part
        assert abs(math.remainder(box.get_editor_property('rotation').yaw-yaw,360))<.01,part
    return dict(triangles=counts,boxes=len(boxes),mesh=target)


def build(ue,source,target,details,dynamic):
    lib=ue.EditorAssetLibrary
    original=lib.load_asset(source)
    assert original and path(original)==source and source!=target
    mats=[original.get_material(i) for i in range(5)]+details
    assert all(mats)
    bundle=data()
    mesh=lib.load_asset(target) if lib.does_asset_exist(target) else None
    if mesh:
        assert path(mesh)==target
    for lod,level in enumerate(bundle['levels']):
        part=dynamic(ue,level)
        if mesh is None:
            options=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            options.enable_collision=False
            mesh,status=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(part,target,options)
            assert mesh and status==ue.GeometryScriptOutcomePins.SUCCESS
        opts=ue.GeometryScriptCopyMeshToAssetOptions()
        opts.replace_materials=True
        opts.new_materials,opts.new_material_slot_names=mats,SLOTS
        which=ue.GeometryScriptMeshWriteLOD()
        which.lod_index=lod
        _,status=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(part,mesh,opts,which)
        assert status==ue.GeometryScriptOutcomePins.SUCCESS,lod
    editor=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor.set_lod_screen_sizes(mesh,[1.,.32,.11])
    boxes=[fields(ue.KBoxElem(),center=ue.Vector(x,y,z),rotation=ue.Rotator(yaw=yaw),x=w,y=d,z=h)
           for _,x,y,z,w,d,h,yaw in bundle['boxes']]
    body=mesh.get_editor_property('body_setup')
    geom=body.get_editor_property('agg_geom')
    fields(geom,box_elems=boxes,convex_elems=[],sphere_elems=[],sphyl_elems=[])
    fields(body,agg_geom=geom,collision_trace_flag=ue.CollisionTraceFlag.CTF_USE_SIMPLE_AND_COMPLEX)
    report=check(ue,mesh,original,target,bundle)
    assert lib.save_loaded_asset(mesh,False)
    return report


def lanterns(ue,actor,write):
    """Keep the shaded flank readable without changing global exposure or daylight."""
    tag='PortoSerraLanterns'
    editor=ue.get_editor_subsystem(ue.EditorActorSubsystem)
    old=[ob for ob in editor.get_all_level_actors() if ob.actor_has_tag(tag)]
    lights={ob.get_actor_label():ob for ob in old}
    assert len(lights)==len(old)
    props=dict(intensity_units=ue.LightUnits.LUMENS,use_inverse_squared_falloff=True,
               use_temperature=True,temperature=3950.,intensity=1550.,
               attenuation_radius=542.,source_radius=9.,max_draw_distance=1900.,
               max_distance_fade_range=410.,cast_shadows=False,
               affect_translucent_lighting=False,indirect_lighting_intensity=0.,
               volumetric_scattering_intensity=0.)
    for i,local in enumerate(court_routes.LIGHTS):
        label=f'{tag}_{i:02d}'
        point=actor.get_actor_transform().transform_location(ue.Vector(*local))
        ob=lights.pop(label,None)
        if write and ob is None:
            ob=editor.spawn_actor_from_class(ue.PointLight,point,ue.Rotator())
            ob.set_actor_label(label)
            ob.set_editor_property('tags',['FozWorld',tag])
            light=ob.get_component_by_class(ue.PointLightComponent)
            light.set_mobility(ue.ComponentMobility.MOVABLE)
            fields(light,**props)
        assert ob and isinstance(ob,ue.PointLight) and ob.actor_has_tag('FozWorld')
        assert (ob.get_actor_location()-point).length()<.2
        light=ob.get_component_by_class(ue.PointLightComponent)
        assert light.get_editor_property('mobility')==ue.ComponentMobility.MOVABLE
        assert all(light.get_editor_property(k)==v for k,v in props.items()),label
    assert not lights,sorted(lights)
    return len(court_routes.LIGHTS)


def place(ue,actor,source,target):
    comp=actor.static_mesh_component
    current=path(comp.static_mesh)
    assert current in (source,target)
    if current==target:
        lanterns(ue,actor,True)
        return
    original=comp.static_mesh
    mesh=ue.EditorAssetLibrary.load_asset(target)
    check(ue,mesh,original,target,data())
    overrides=[comp.get_material(i) for i in range(5)]
    actor.modify()
    comp.modify()
    comp.set_static_mesh(mesh)
    for i,mat in enumerate(overrides):
        if comp.get_material(i)!=mat:
            comp.set_material(i,mat)
    comp.set_collision_profile_name('BlockAll')
    lanterns(ue,actor,True)


def verify(ue,world,actor,source,target,origin):
    comp=actor.static_mesh_component
    assert actor.get_actor_enable_collision() and comp.is_query_collision_enabled()
    assert str(comp.get_collision_profile_name())=='BlockAll'
    report=check(ue,comp.static_mesh,ue.EditorAssetLibrary.load_asset(source),target,data())
    assert all(comp.get_material(i) for i in range(len(SLOTS)))
    def point(x,y,h):
        return ue.Vector(origin[0]-x,origin[1]-y,origin[2]+h)
    args=(ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,False)
    sweeps=0
    for name,sequence in court_routes.paths():
        for segment in (sequence,sequence[::-1]):
            for a,b in zip(segment,segment[1:]):
                for k in range(math.ceil(math.dist(a,b)/40)+1):
                    t=min(1.,k*40/math.dist(a,b))
                    pos=[u+(v-u)*t for u,v in zip(a,b)]
                    hit=ue.SystemLibrary.line_trace_single(world,point(*pos,35),point(*pos,-20),*args)
                    assert hit and abs(hit.to_tuple()[5].z-origin[2])<3,(name,pos)
                hit=ue.SystemLibrary.capsule_trace_single(world,point(*a,113),point(*b,113),42,96,*args)
                assert not hit,(name,a,b)
                sweeps+=1
    rays=0
    for name,a,b,blocked in court_routes.shots():
        for complex_hit in (False,True):
            trace=(args[0],complex_hit,*args[2:])
            hit=ue.SystemLibrary.line_trace_single(world,point(*a),point(*b),*trace)
            assert bool(hit)==blocked,(name,complex_hit)
            rays+=1
    return dict(report,sweeps=sweeps,rays=rays,lamps=lanterns(ue,actor,False))
