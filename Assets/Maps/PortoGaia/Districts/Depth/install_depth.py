"""Install fitted street relief after skyline, StreetLinks openings and the lime finish."""
from collections import defaultdict, Counter
from pathlib import Path
import math,sys,gzip,json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import relief as r
import relief_finish as finish

TAG=r.TAG
load=r.depth._load
CUBE='/Engine/BasicShapes/Cube'


def _mesh(name):
    if name=='Shadow':return CUBE
    if name in r.BASELINES:return r.depth.ART+'SM_'+name
    return r.ART+'/SM_Portico01_'+name


def _surface(name):
    if name=='Shadow' or name in r.BASELINES:return r.depth.MATERIAL
    return finish.TARGETS[r.family(name)]


def _groups():
    data=json.loads(gzip.decompress((HERE/'street.json.gz').read_bytes()))
    groups=defaultdict(list)
    for site in data:
        rows=[(k,p) for k,*p in site['parts']]
        for k,p in rows+list(r.shadows(rows)):
            label=f'{TAG} {k} {site["bank"]} {int(p[0]>=0)}'
            groups[label].append(p)
    return groups


def _owned(actors):
    return [actor for actor in actors.get_all_level_actors() if actor.actor_has_tag(TAG)]


def build(ue):
    """Reuse the recorded V3 source kit. Save private assets only."""
    lib=ue.EditorAssetLibrary
    made=finish.build(ue)
    for k in r.BASELINES:load(ue,_mesh(k))
    for k,faces in r.MODELS.items():
        path=_mesh(k)
        if lib.does_asset_exist(path):
            asset=load(ue,path)
        else:
            mesh=ue.DynamicMesh()
            buf=ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[ue.Vector(x*100,y*100,z*100) for tri,uv in faces for x,y,z in tri]
            buf.uv0=[ue.Vector2D(*uv) for tri,uv in faces for point in tri]
            buf.triangles=[ue.IntVector(j,j+1,j+2) for j in range(0,len(faces)*3,3)]
            mesh.append_buffers_to_mesh(buf,0)
            mesh.set_per_face_normals()
            opt=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
            opt.enable_collision=False
            asset,status=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
            assert asset and status==ue.GeometryScriptOutcomePins.SUCCESS, k
            asset.set_material(0,load(ue,_surface(k)))
            assert lib.save_loaded_asset(asset,only_if_is_dirty=False), path
            made.append(path)
        assert asset.get_num_triangles(0)==len(faces), k
        assert asset.get_material(0).get_path_name().split('.')[0]==_surface(k), k
    return dict(created=made,private_meshes=len(r.MODELS),private_materials=len(finish.TARGETS))


def place(ue):
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name()=='PortoGaia'
    actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
    r.depth._anchor(ue,actors)
    groups=_groups()
    built=build(ue)
    meshes={k:load(ue,_mesh(k)) for k in r.STOP}
    materials={k:load(ue,_surface(k)) for k in r.STOP}
    old=_owned(actors)
    if old:assert actors.destroy_actors(old)
    for label,rows in sorted(groups.items()):
        k=label.split()[1]
        actor=actors.spawn_actor_from_class(ue.PryorsScenery,ue.Vector(),ue.Rotator())
        actor.set_actor_label(label)
        actor.set_editor_property('tags',['FozWorld',TAG])
        comp=actor.get_editor_property('pieces')
        comp.set_static_mesh(meshes[k])
        comp.set_material(0,materials[k])
        comp.set_collision_profile_name('NoCollision')
        comp.set_cast_shadow(k=='Shadow')
        if k=='Shadow':
            # Occluders do not contribute colour, depth, contact or collision.
            # Only the existing local sun pass sees the nearby solids.
            comp.set_editor_property('cast_hidden_shadow',True)
            comp.set_editor_property('cast_dynamic_shadow',True)
            comp.set_editor_property('hidden_in_game',True)
            comp.set_editor_property('render_in_main_pass',False)
            comp.set_editor_property('render_in_depth_pass',False)
        stop=round(100*r.STOP[k])
        comp.set_cull_distances(int(.85*stop),stop)
        transforms=[ue.Transform(location=ue.Vector(100*x,100*y,100*z),
                                rotation=ue.Rotator(yaw=a),scale=ue.Vector(w,d,h))
                    for x,y,z,a,w,d,h in rows]
        comp.add_instances(transforms,False,False,False)
        assert comp.get_instance_count()==len(rows),label
    actors.select_nothing()
    return dict(**built,**verify(world))


def verify(world):
    import unreal as ue
    assert world.get_name()=='PortoGaia'
    actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
    r.depth._anchor(ue,actors)
    batches=_groups()
    report=Counter()
    for actor in _owned(actors):
        label=actor.get_actor_label()
        name=label.split()[1]
        required=batches.pop(label)
        c=actor.get_editor_property('pieces')
        assert c.get_instance_count()==len(required),label
        assert c.get_editor_property('static_mesh').get_path_name().split('.')[0]==_mesh(name)
        assert c.get_material(0).get_path_name().split('.')[0]==_surface(name)
        assert not c.is_query_collision_enabled()
        shade=name=='Shadow'
        assert bool(c.get_editor_property('cast_shadow'))==shade
        if shade:
            assert c.get_editor_property('hidden_in_game') and c.get_editor_property('cast_hidden_shadow')
            assert not c.get_editor_property('render_in_main_pass')
            assert not c.get_editor_property('render_in_depth_pass')
        assert c.get_editor_property('instance_end_cull_distance')==round(100*r.STOP[name])
        for i,p in enumerate(required):
            t=c.get_instance_transform(i,world_space=True)
            x=t.translation
            assert math.dist((x.x/100,x.y/100,x.z/100),p[:3])<.012,(i,name)
            assert abs(math.remainder(t.rotation.rotator().yaw-p[3],360))<.02,(i,name)
            s=t.scale3d
            assert math.dist((s.x,s.y,s.z),p[4:])<.01,(i,name)
        key='shadow' if shade else 'visible'
        report[key+'_groups']+=1
        report[key+'_instances']+=len(required)
        report[key+'_triangles']+=r.COST[name]*len(required)
    assert not batches, tuple(batches)
    return dict(report)
