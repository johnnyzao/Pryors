"""Enlarged buildings for a new district rehearsal. Does not load or save a level."""
import importlib.util
import json
import math
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
LIMIT=87
LIGHT_TAG='PortoCafeRoomLight'

# Reuse the fitting installer privately. The previous trial keeps its own data and assets.
_spec=importlib.util.spec_from_file_location('porto_cafe_base',HERE.parent/'detail_cafe.py')
trim=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(trim)
original=trim.HOSTS
TAG=trim.TAG
DEST=trim.DEST+'/Expanded'
trim.DEST=DEST
trim.HERE=HERE
trim.HOSTS={name:(tag,DEST+'/'+p.split('/')[-1]) for name,(tag,p) in original.items()}

def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())

def put(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def props(data):
    groups=defaultdict(list)
    for path,*row in data['props']:groups[path].append(row)
    return groups

def shapes(u,name,data):
    if name=='CafeVilar':
        # Reuse the 87 original world barriers. Pack only the extension in the new body.
        return [(b,0) for b in data['boxes'][LIMIT:]]
    items=[(b,0) for b in data['boxes']]
    for path,rows in props(data).items():
        if not any(row[-1] for row in rows):continue
        bounds=u.EditorAssetLibrary.load_asset(path).get_bounding_box()
        size=bounds.max-bounds.min
        center=(bounds.max+bounds.min)*.5
        for x,y,z,yaw,sx,sy,sz,solid in rows:
            if not solid:continue
            t=math.radians(yaw)
            c,s=math.cos(t),math.sin(t)
            items.append(([x+c*center.x*sx-s*center.y*sy,y+s*center.x*sx+c*center.y*sy,
                          z+center.z*sz,size.x*sx,size.y*sy,size.z*sz],yaw))
    return items

def mesh_checks(u,name,asset,data):
    assert isinstance(asset,u.StaticMesh) and trim._package(asset)==trim.HOSTS[name][1]
    sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    assert sub.get_lod_count(asset)==3
    counts=[asset.get_num_triangles(i) for i in range(3)]
    assert counts[0]>counts[1]>counts[2]>0
    assert abs(counts[0]-data['triangles'][0])<50,(name,counts)
    s=asset.get_bounding_box()
    if name=='Tavern':assert -1052<s.min.x<-1040 and 1045<s.max.x<1065 and 1799<s.max.z<1803
    else:assert -2500<s.min.x<-2450 and 1245<s.max.x<1300 and 1660<s.max.z<1680
    agg=asset.get_editor_property('body_setup').get_editor_property('agg_geom')
    boxes=agg.get_editor_property('box_elems')
    count=len(boxes)
    expected=shapes(u,name,data)
    assert count==len(expected),(name,count)
    for box,((x,y,z,w,d,h),yaw) in zip(boxes,expected):
        eq(box.get_editor_property('center'),u.Vector(x,y,z))
        assert math.dist([box.get_editor_property(axis) for axis in 'xyz'],(w,d,h))<.05
        assert abs(math.remainder(box.get_editor_property('rotation').yaw-yaw,360))<.01
    assert len(agg.get_editor_property('convex_elems'))==int(name=='Tavern')
    refs=[trim._package(asset.get_material(i)) for i in range(len(asset.get_editor_property('static_materials')))]
    assert sorted(refs)==sorted(data['materials'].values()),name
    return dict(triangles=counts,boxes=count)

def build(ue):
    """Import only the two new FBX variants and their trim packages into a private directory."""
    lib=ue.EditorAssetLibrary
    editor=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    result={}
    for name,(_,path) in trim.HOSTS.items():
        data=read(name)
        key=path.split('/')[-1]
        mats={k:lib.load_asset(v) for k,v in data['materials'].items()}
        assert all(mats.values())
        opts=put(ue.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
                 mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
                 import_materials=False,import_textures=False,import_animations=False)
        put(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
            generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
            normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        task=put(ue.AssetImportTask(),filename=str(HERE/(key+'.fbx')),destination_path=DEST,destination_name=key,
                 automated=True,save=False,replace_existing=True,replace_existing_settings=True,options=opts)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.get_editor_property('imported_object_paths')
        mesh=lib.load_asset(path)
        assert mesh and trim._package(mesh)==path
        if name=='Tavern':
            for n in (1,2):assert editor.import_lod(mesh,n,str(HERE/(key+f'_LOD{n}.fbx')))==n
            assert editor.set_lod_screen_sizes(mesh,[1.,.51,.22])
        else:
            settings=put(ue.StaticMeshReductionOptions(),auto_compute_lod_screen_size=False,
                reduction_settings=[put(ue.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s)
                                    for p,s in [(1.,1.),(.48,.53),(.2,.24)]])
            build_opts=editor.get_lod_build_settings(mesh,0)
            put(build_opts,use_full_precision_u_vs=True)
            editor.set_lod_build_settings(mesh,0,build_opts)
            assert editor.set_lods(mesh,settings)==3
        for i,slot in enumerate(mesh.get_editor_property('static_materials')):
            k=str(slot.get_editor_property('material_slot_name')).split('.')[0]
            mesh.set_material(i,mats[k])
        body=mesh.get_editor_property('body_setup')
        body.modify()
        agg=body.get_editor_property('agg_geom')
        boxes=[put(ue.KBoxElem(),center=ue.Vector(x,y,z),rotation=ue.Rotator(yaw=a),x=w,y=d,z=h)
               for (x,y,z,w,d,h),a in shapes(ue,name,data)]
        # Both tavern exports use the identical six-vertex pitched roof UCX.
        # Keep the original validated roof only. The expanded room and all
        # solid furnishings receive their newly measured boxes above.
        roof=[]
        if name=='Tavern':
            base=lib.load_asset(original[name][1])
            assert base and base!=mesh and trim._package(base)==original[name][1]
            source=base.get_editor_property('body_setup').get_editor_property('agg_geom')
            roof=list(source.get_editor_property('convex_elems'))
            assert len(roof)==1,(name,'source roof',len(roof))
        put(agg,box_elems=boxes,convex_elems=roof)
        put(body,agg_geom=agg)
        result[name]=mesh_checks(ue,name,mesh,data)
        assert lib.save_loaded_asset(mesh,False)
    result['joinery']=trim.build(ue)
    return result

def vector(v):return (v.x,v.y,v.z)
def eq(v,w,eps=.05):
    assert math.dist(vector(v),vector(w))<eps,(v,w)

def at(u,host,x,y,z):
    p=host.get_actor_location()
    scale=host.get_actor_scale3d()
    t=math.radians(host.get_actor_rotation().yaw)
    c,s=math.cos(t),math.sin(t)
    return u.Vector(p.x+c*x*scale.x-s*y*scale.y,p.y+s*x*scale.x+c*y*scale.y,p.z+z*scale.z)

def lamps(name,rows):
    for row in rows:
        x,y=row[:2]
        if name=='Tavern' and x in (-645,-215) and y in (323,707):
            yield f'Porto27_Pendant_{x}_{y}',row,'Porto27'
        elif name=='CafeVilar' and x in (-960,-480,0,480,960):
            old_y=965 if y==1125 else y
            yield f'Porto28_Pendant_{x}_{old_y}',row,'Porto28'
        else:
            yield f'{LIGHT_TAG}_{name}_{x}_{y}',row,LIGHT_TAG

def instances(u,actor,path,rows,host,write):
    c=actor.get_editor_property('pieces')
    assert trim._package(c.get_editor_property('static_mesh'))==path
    assert not c.is_query_collision_enabled()
    pos=host.get_actor_location()
    rot=host.get_actor_rotation()
    if write:
        actor.modify()
        actor.set_actor_location_and_rotation(pos,rot,False,True)
        actor.set_actor_scale3d(host.get_actor_scale3d())
        c.modify()
        transforms=[u.Transform(location=u.Vector(x,y,z),rotation=u.Rotator(yaw=angle),scale=u.Vector(a,b,h))
                    for x,y,z,angle,a,b,h,_ in rows]
        c.clear_instances()
        c.add_instances(transforms,False,False,False)
    eq(actor.get_actor_location(),pos)
    eq(actor.get_actor_scale3d(),host.get_actor_scale3d(),.001)
    assert abs(math.remainder(actor.get_actor_rotation().yaw-rot.yaw,360))<.01
    assert c.get_instance_count()==len(rows)
    for i,(x,y,z,a,sx,sy,sz,_) in enumerate(rows):
        t=c.get_instance_transform(i,world_space=False)
        eq(t.translation,u.Vector(x,y,z))
        eq(t.scale3d,u.Vector(sx,sy,sz),.001)
        assert abs(math.remainder(t.rotation.rotator().yaw-a,360))<.1
    return len(rows)

def manage(u,world,write):
    manager=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert world==u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    actors={}
    for a in manager.get_all_level_actors():
        if not any(a.actor_has_tag(t) for t in (TAG,'Porto27','Porto28',LIGHT_TAG)):continue
        label=a.get_actor_label()
        assert label not in actors and a.get_world()==world
        actors[label]=a
    summary={}
    extras=set()
    for name,(tag,path) in trim.HOSTS.items():
        data=read(name)
        host=actors[tag+'_'+name]
        assert host.actor_has_tag(tag)
        c=host.static_mesh_component
        assert trim._package(c.static_mesh) in (path,original[name][1])
        if write:
            mesh=u.EditorAssetLibrary.load_asset(path)
            assert mesh and trim._package(mesh)==path
            host.modify()
            c.modify()
            c.set_static_mesh(mesh)
            c.set_collision_profile_name('BlockAll')
            c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
            host.set_actor_enable_collision(True)
            # Migrate owned first-pass modules only if this map has already rehearsed them.
            fitted=actors.get(TAG+'_'+name)
            if fitted:
                fc=fitted.static_mesh_component
                assert trim._package(fc.static_mesh) in (trim._asset(name),trim._asset(name).replace('/Expanded/','/'))
                fitted.modify()
                fc.modify()
                fc.set_static_mesh(u.EditorAssetLibrary.load_asset(trim._asset(name)))
        assert str(c.get_collision_profile_name())=='BlockAll'
        assert c.is_query_collision_enabled() and host.get_actor_enable_collision()
        checks=mesh_checks(u,name,c.static_mesh,data)
        checks['lights']=len(data['lights'])
        summary[name]=checks
        rot=host.get_actor_rotation()
        scale=host.get_actor_scale3d()
        if name=='CafeVilar':
            for i,(x,y,z,w,d,h) in enumerate(data['boxes'][:LIMIT]):
                blocker=actors['Porto28_Barrier_'+str(i)]
                assert blocker.actor_has_tag(tag)
                pos=at(u,host,x,y,z)
                size=u.Vector(w*scale.x/100,d*scale.y/100,h*scale.z/100)
                if write:
                    blocker.modify()
                    blocker.set_actor_location_and_rotation(pos,rot,False,True)
                    blocker.set_actor_scale3d(size)
                eq(blocker.get_actor_location(),pos)
                eq(blocker.get_actor_scale3d(),size,.001)
                assert abs(math.remainder(blocker.get_actor_rotation().yaw-rot.yaw,360))<.01
                bc=blocker.static_mesh_component
                assert blocker.get_actor_enable_collision() and bc.is_query_collision_enabled()
                assert trim._package(bc.static_mesh)=='/Engine/BasicShapes/Cube'
                assert not bc.get_editor_property('visible')
            checks['barriers']=LIMIT
        else:
            checks['instances']=sum(instances(u,actors[tag+'_'+p.split('/')[-1]],p,rows,host,write)
                                    for p,rows in props(data).items())
        for label,(x,y,z,energy,temp,radius),owner in lamps(name,data['lights']):
            pos=at(u,host,x,y,z)
            lamp=actors.get(label)
            if owner==LIGHT_TAG:extras.add(label)
            if write and lamp is None:
                assert owner==LIGHT_TAG
                lamp=manager.spawn_actor_from_class(u.PointLight,pos,rot)
                lamp.set_actor_label(label)
                put(lamp,tags=[u.Name(owner)])
                actors[label]=lamp
            assert lamp and lamp.actor_has_tag(owner)
            lc=lamp.get_component_by_class(u.PointLightComponent)
            assert lc
            if write:
                lamp.modify()
                lc.modify()
                lc.set_mobility(u.ComponentMobility.MOVABLE)
                lamp.set_actor_location_and_rotation(pos,rot,False,True)
                lc.set_cast_shadows(False)
                put(lc,intensity_units=u.LightUnits.LUMENS,use_temperature=True,max_draw_distance=2450.)
                lc.set_temperature(temp)
                lc.set_intensity(energy)
                lc.set_attenuation_radius(radius)
            eq(lamp.get_actor_location(),pos)
            assert abs(lc.get_editor_property('intensity')-energy)<.1
            assert abs(lc.get_editor_property('attenuation_radius')-radius)<.1
            assert not lc.get_editor_property('cast_shadows')
    assert extras=={k for k,a in actors.items() if a.actor_has_tag(LIGHT_TAG)}
    if write:trim.place(u)
    summary['joinery']=trim.verify(world)
    return summary

def place(ue):
    return manage(ue,ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world(),True)

def verify(world):
    import unreal as ue
    return manage(ue,world,False)

def walk(world):
    """Optional independent native capsule test in the combined level, without a save."""
    import unreal as u
    import placement
    result={}
    for name,layout in read('routes').items():
        tag=trim.HOSTS[name][0]
        host,=[a for a in placement.tagged(tag) if a.get_actor_label()==tag+'_'+name]
        count=0
        for label,route in layout['routes'].items():
            prev=None
            for a,b in zip(route,route[1:]):
                n=math.ceil(math.dist(a,b)/14)
                for j in range(int(prev is not None),n+1):
                    x,y=[m+(v-m)*j/n for m,v in zip(a,b)]
                    p=at(u,host,x,y,layout['floor'])
                    height=placement.line(world,p+u.Vector(0,0,34),p-u.Vector(0,0,62))
                    assert height is not None and abs(height*100-p.z)<24,(name,label,p,height)
                    p.z=height*100
                    if prev is not None:
                        assert abs(prev.z-p.z)<24
                        h=max(prev.z,p.z)+110
                        count+=placement.sweep(world,[u.Vector(prev.x,prev.y,h),u.Vector(p.x,p.y,h)])
                    prev=p
        result[name]=count
    return result
