"""Install fixed details and the optional district-sized hall. Central owns map saves."""
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
DEST = '/Game/Pryors/Art/PortoGaia/MarketsDetail'
TAG = 'PortoMarketDetail'
LARGE = DEST+'/Large'
SOURCE = HERE/'Large'
HOSTS = {
    10: ('Porto10_Market', '/Game/Pryors/Environments/Porto10/SM_Bolhao'),
    18: ('Porto18_BeiraRio', '/Game/Pryors/Maps/Porto18/SM_BeiraRio'),
}


def fits():
    """Districts/placement.fit uses these parcel axes and grade pivots."""
    plan = runpy.run_path(str(HERE.parent / 'Districts' / 'plan.py'))
    result = {}
    for site in HOSTS:
        lot, sx, sy, sz, dx, dy = plan['SITES'][site]
        x, y, angle = plan['axes'](lot)
        u, v = plan['offset'](angle, dx, dy)
        z = 8.1 if site == 18 else plan['LOTS'][lot]['base']
        result[site] = dict(location_cm=[100*(x+u), 100*(y+v), 100*z],
                            yaw=angle, scale=[sx, sy, sz])
    return result


def _spec():
    data = json.loads((HERE / 'markets.json').read_bytes())
    for site, fit in fits().items():
        if site == 10 and fit['scale'] == [2.24,2.14,1.72]:
            hall=json.loads((SOURCE/'bolhao_large.json').read_bytes())
            assert hall['scale']==fit['scale'] and hall['mesh']=='SM_Bolhao'
            data['hall']=hall
            data['scales']['10']=hall['scale']
            parts=json.loads((SOURCE/'large_detail.json').read_bytes())
            assert set(parts)=={'SM_BolhaoFronts','SM_BolhaoTrading'}
            for name,part in parts.items():
                data['meshes'][name]=dict(part,large=True)
        if data['scales'][str(site)] != fit['scale']:
            raise ValueError(f'Porto {site} scale changed. Rebuild the physical UV projections.')
    return data


def _props(obj, **values):
    for name, value in values.items():
        obj.set_editor_property(name, value)
    return obj


def _path(asset):
    return asset.get_path_name().split('.')[0]


def _check_mesh(mesh, name, spec, bindings):
    directory=LARGE if spec.get('large') else DEST
    assert mesh and _path(mesh) == directory + '/' + name, name
    bounds = mesh.get_bounding_box()
    for corner, expected in zip((bounds.min, bounds.max), spec['bounds_cm']):
        assert math.dist((corner.x, corner.y, corner.z), expected) < .3, (name, corner, expected)
    slots = mesh.get_editor_property('static_materials')
    assert len(slots) == len(spec['slots']), name
    for i, slot in enumerate(slots):
        key = str(slot.get_editor_property('material_slot_name')).split('.')[0]
        assert key in spec['slots'] and _path(mesh.get_material(i)) == bindings[key], (name, key)
    assert mesh.get_num_triangles(0) > .98 * spec['triangles'], name
    assert mesh.get_num_triangles(2) > 0, name


def build(ue):
    """Keep the original packages untouched and retain the standard Bolhao material slots."""
    data = _spec()
    library = ue.EditorAssetLibrary
    editor = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    assert editor, 'The static mesh editor subsystem is required for LODs'
    bindings=dict(data['materials'])
    assets=dict(data['meshes'])
    if 'hall' in data:
        hall=data['hall']
        assets[hall['mesh']]=dict(hall,large=True,solid=True)
    ue.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')
    results = {}
    for name, spec in assets.items():
        solid=spec.get('solid',False)
        directory=LARGE if spec.get('large') else DEST
        file=(SOURCE if spec.get('large') else HERE)/(name+'.fbx')
        assert file.is_file(),file
        slots=spec['materials'] if solid else bindings
        mats={key:library.load_asset(path) for key,path in slots.items()}
        assert all(mats.values())
        options = _props(ue.FbxImportUI(), automated_import_should_detect_type=False,
                         mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH, import_mesh=True,
                         import_as_skeletal=False, import_materials=False, import_textures=False,
                         import_animations=False)
        _props(options.static_mesh_import_data, combine_meshes=True, auto_generate_collision=False,
               build_nanite=False, generate_lightmap_u_vs=False, convert_scene=True,
               force_front_x_axis=False,
               normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        if solid:
            _props(options.static_mesh_import_data,one_convex_hull_per_ucx=True)
        task = _props(ue.AssetImportTask(), filename=str(file),
                      destination_path=directory, destination_name=name, automated=True, save=False,
                      replace_existing=True, replace_existing_settings=True, options=options)
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.get_editor_property('imported_object_paths'), name
        mesh = library.load_asset(directory + '/' + name)
        assert isinstance(mesh, ue.StaticMesh)
        for i, slot in enumerate(mesh.get_editor_property('static_materials')):
            key = str(slot.get_editor_property('material_slot_name')).split('.')[0]
            mesh.set_material(i, mats[key])
        settings = editor.get_lod_build_settings(mesh, 0)
        editor.set_lod_build_settings(mesh, 0, _props(settings, use_full_precision_u_vs=True))
        reduction = _props(ue.StaticMeshReductionOptions(), auto_compute_lod_screen_size=False,
                           reduction_settings=[_props(ue.StaticMeshReductionSettings(),
                                                      percent_triangles=p, screen_size=s)
                                               for p, s in ((1., 1.), (.54, .52), (.24, .26))])
        assert editor.set_lods(mesh, reduction) == 3, name
        if solid:
            _hall_report(mesh,spec)
        else:
            _check_mesh(mesh, name, spec, data['materials'])
        assert library.save_loaded_asset(mesh, False), name
        results[name] = [mesh.get_num_triangles(i) for i in range(3)]
    return dict(directory=DEST, triangles=results)


def _hall_report(mesh,spec):
    assert mesh and _path(mesh)==LARGE+'/'+spec['mesh']
    geom=mesh.get_editor_property('body_setup').get_editor_property('agg_geom')
    hulls=len(geom.get_editor_property('convex_elems'))
    assert hulls==spec['hulls'],(hulls,spec['hulls'])
    slots=mesh.get_editor_property('static_materials')
    assert len(slots)==len(spec['materials'])
    for i,slot in enumerate(slots):
        key=str(slot.get_editor_property('material_slot_name')).split('.')[0]
        assert _path(mesh.get_material(i))==spec['materials'][key],key
    triangles=[mesh.get_num_triangles(i) for i in range(3)]
    assert triangles[0]>=.98*spec['triangles'] and min(triangles)>0
    return dict(hulls=hulls,triangles=triangles,islands=len(spec['islands']))


def _check_pose(actor, pose):
    p, r, s = actor.get_actor_location(), actor.get_actor_rotation(), actor.get_actor_scale3d()
    label = actor.get_actor_label()
    assert math.dist((p.x, p.y, p.z), pose['location_cm']) < 1., (label, p)
    assert abs((r.yaw - pose['yaw'] + 180) % 360 - 180) < .01, (label, r)
    assert abs(r.roll) + abs(r.pitch) < .01, label
    assert math.dist((s.x, s.y, s.z), pose['scale']) < .0001, (label, s)


def _actors(ue, world, data):
    editor = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = editor.get_all_level_actors()
    sources = {}
    for site, pose in fits().items():
        label, path = HOSTS[site]
        host, = [a for a in actors if a.get_actor_label() == label and a.actor_has_tag(f'Porto{site}')]
        assert host.get_world() == world and host.actor_has_tag('PortoDistrictFit'), label
        allowed=[path]
        if site==10 and 'hall' in data:
            allowed.append(LARGE+'/'+data['hall']['mesh'])
        assert _path(host.static_mesh_component.static_mesh) in allowed, label
        _check_pose(host, pose)
        sources[site] = host
    owned = {}
    labels = {TAG+'_'+name[3:]: name for name in data['meshes']}
    for actor in actors:
        label = actor.get_actor_label()
        if actor.actor_has_tag(TAG):
            assert actor.get_world() == world and label in labels, label
            name = labels[label]
            assert name not in owned and isinstance(actor, ue.StaticMeshActor), label
            allowed=[DEST+'/'+name]
            if data['meshes'][name].get('large'):
                allowed.append(LARGE+'/'+name)
            assert _path(actor.static_mesh_component.static_mesh) in allowed, label
            owned[name] = actor
        else:
            assert label not in labels, label
    return editor, sources, owned


def place(ue):
    """Use actual final shell transforms. Update our four actors in place on a second pass."""
    data = _spec()
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    editor, hosts, owned = _actors(ue, world, data)
    meshes = {n: ue.EditorAssetLibrary.load_asset((LARGE if s.get('large') else DEST)+'/'+n)
              for n,s in data['meshes'].items()}
    for name, spec in data['meshes'].items():
        _check_mesh(meshes[name], name, spec, data['materials'])
    if 'hall' in data:
        owner=hosts[10]
        comp=owner.static_mesh_component
        mesh=ue.EditorAssetLibrary.load_asset(LARGE+'/'+data['hall']['mesh'])
        _hall_report(mesh,data['hall'])
        if comp.static_mesh!=mesh:
            # Preserve approved slot overrides even if the importer changes their ordering.
            overrides=list(comp.get_editor_property('override_materials'))
            old=comp.static_mesh.get_editor_property('static_materials')
            by_key={str(old[i].get_editor_property('material_slot_name')):mat
                    for i,mat in enumerate(overrides) if mat and i<len(old)}
            owner.modify()
            comp.modify()
            comp.set_static_mesh(mesh)
            comp.set_editor_property('override_materials',[])
            for i,slot in enumerate(mesh.get_editor_property('static_materials')):
                key=str(slot.get_editor_property('material_slot_name'))
                if key in by_key:
                    comp.set_material(i,by_key[key])
            comp.set_collision_profile_name('BlockAll')
    for name, spec in data['meshes'].items():
        host = hosts[spec['site']]
        p, r = host.get_actor_location(), host.get_actor_rotation()
        actor = owned.get(name)
        if actor is None:
            actor = editor.spawn_actor_from_class(ue.StaticMeshActor, p, r)
            actor.set_actor_label(TAG+'_'+name[3:])
            actor.set_editor_property('tags', [ue.Name(TAG), ue.Name('FozWorld')])
        actor.modify()
        comp = actor.static_mesh_component
        comp.modify()
        comp.set_static_mesh(meshes[name])
        comp.set_collision_profile_name('NoCollision')
        comp.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        comp.set_cast_shadow(spec['exterior'])
        comp.set_editor_property('ld_max_draw_distance', spec['cull_cm'])
        actor.set_actor_location_and_rotation(p, r, False, True)
        actor.set_actor_scale3d(host.get_actor_scale3d())
    return verify(world)


def verify(world):
    """Read-only check. No transient actor identifiers or iteration order in the result."""
    import unreal as ue
    data = _spec()
    _, hosts, owned = _actors(ue, world, data)
    assert set(owned) == set(data['meshes']), sorted(owned)
    poses = fits()
    records = {}
    for name, spec in data['meshes'].items():
        actor = owned[name]
        host = hosts[spec['site']]
        _check_pose(actor, poses[spec['site']])
        assert (actor.get_actor_location() - host.get_actor_location()).length() < .05, name
        assert (actor.get_actor_scale3d() - host.get_actor_scale3d()).length() < .0001, name
        comp = actor.static_mesh_component
        assert actor.actor_has_tag('FozWorld') and comp.get_collision_enabled() == ue.CollisionEnabled.NO_COLLISION
        assert abs(comp.get_editor_property('ld_max_draw_distance') - spec['cull_cm']) < .1, name
        assert comp.get_editor_property('cast_shadow') == spec['exterior'], name
        _check_mesh(comp.static_mesh, name, spec, data['materials'])
        records[name] = dict(host=host.get_actor_label(), slots=len(spec['slots']),
                             triangles=[comp.static_mesh.get_num_triangles(i) for i in range(3)])
    report=dict(tag=TAG, actors=len(records), collision=False, meshes=records)
    if 'hall' in data:
        comp=hosts[10].static_mesh_component
        assert comp.is_query_collision_enabled()
        report['hall']=_hall_report(comp.static_mesh,data['hall'])
    return report
