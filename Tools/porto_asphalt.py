"""Local wearing course on the two iron decks, the low span and western links."""
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[1]
DEST = '/Game/Pryors/Environments/PortoBridge'
TRIAL = '/Game/Developers/PortoJoints'
NAME = 'M_Bridge_Approach'
ROADS = ('Ponte Luis I Road', 'Porto19 Arrabida Links', 'Porto20_Infante')
lib = u.EditorAssetLibrary
edit = u.MaterialEditingLibrary


def build(folder):
    path = folder+'/'+NAME
    if lib.does_asset_exist(path):
        mat = lib.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = u.AssetToolsHelpers.get_asset_tools().create_asset(NAME,folder,u.Material,u.MaterialFactoryNew())
    mat.set_editor_property('tangent_space_normal',False)
    sampler = u.MaterialSamplerType
    ground = '/Game/Pryors/Environments/Ground/T_Ground'
    bridge = DEST+'/Textures/road_'
    paths = dict(Colour=ground+'Road_BaseColor', Normals=ground+'Road_Normal',
                 ORM=ground+'Road_ORM', Noise=ground+'Noise', Deck=bridge+'basecolor',
                 Bump=bridge+'dx', Packed=bridge+'orm')
    node = edit.create_material_expression(mat,u.MaterialExpressionCustom,-350,0)
    inputs,outputs = [],[]
    for label in paths:
        pin = u.CustomInput()
        pin.set_editor_property('input_name',label)
        inputs.append(pin)
    formats = u.CustomMaterialOutputType
    for label in ('WorldN','Rough','Shade','Metal'):
        pin = u.CustomOutput()
        pin.set_editor_property('output_name',label)
        pin.set_editor_property('output_type',formats.CMOT_FLOAT3 if label=='WorldN' else formats.CMOT_FLOAT1)
        outputs.append(pin)
    node.set_editor_property('inputs',inputs)
    node.set_editor_property('additional_outputs',outputs)
    node.set_editor_property('output_type',formats.CMOT_FLOAT3)
    node.set_editor_property('code',Path(__file__).with_suffix('.ush').read_text('utf8'))
    for index,(label,source) in enumerate(paths.items()):
        tex = lib.load_asset(source)
        assert tex,source
        kind = sampler.SAMPLERTYPE_COLOR if tex.get_editor_property('srgb') else sampler.SAMPLERTYPE_MASKS
        if label in ('Normals','Bump'):
            kind = sampler.SAMPLERTYPE_NORMAL
        obj = edit.create_material_expression(mat,u.MaterialExpressionTextureObjectParameter,-900,240*index)
        obj.set_editor_property('parameter_name',label)
        obj.set_editor_property('texture',tex)
        obj.set_editor_property('sampler_type',kind)
        assert edit.connect_material_expressions(obj,'',node,label)
    prop = u.MaterialProperty
    for pin,target in [('return',prop.MP_BASE_COLOR),('WorldN',prop.MP_NORMAL),
                       ('Rough',prop.MP_ROUGHNESS),('Shade',prop.MP_AMBIENT_OCCLUSION),
                       ('Metal',prop.MP_METALLIC)]:
        assert edit.connect_material_property(node,pin,target)
    edit.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,only_if_is_dirty=False)
    return mat


def surface(component,material=None):
    if material is None:
        material = lib.load_asset(DEST+'/'+NAME)
    assert material
    indices = [i for i,m in enumerate(component.get_materials())
               if m and m.get_name() in ('M_Bridge_Road',NAME)]
    assert len(indices)==1,(component,indices)
    component.modify()
    component.set_material(indices[0],material)


def joints(b,world,banks=(-1,1)):
    """Two merged meshes. Follow the saved ground at every half metre."""
    stone,paint = [],[]
    def ribbon(batch,first,last,section):
        previous = None
        steps = max(1,round((last-first)*2))
        for i in range(steps+1):
            current = section(first+(last-first)*i/steps)
            if previous:
                for a,c,d,e in zip(previous,previous[1:],current,current[1:]):
                    for x,y,z in ((a,c,e),(a,e,d)):
                        area = (y[0]-x[0])*(z[1]-x[1])-(y[1]-x[1])*(z[0]-x[0])
                        if abs(area)>1e-8:
                            batch.extend((x,y,z) if area<0 else (x,z,y))
            previous = current

    for bank in (-1,1):
        for x,y,z,half in [(0,350,45,11.2),(0,128,4,8),(400,148.13,4,7),
                           (-480,171.42,45,7.5),(-485.8,386 if bank<0 else 416,34.37 if bank<0 else 37.75,7.5)]:
            def at(d,l,h):
                return x+l,bank*(y-d),h
            def road(d,l):
                a,c,_ = at(d,l,z)
                hit = u.SystemLibrary.line_trace_single(world,u.Vector(a*100,c*100,z*100+220),
                         u.Vector(a*100,c*100,z*100-190),u.TraceTypeQuery.TRACE_TYPE_QUERY1,
                         False,[],u.DrawDebugTrace.NONE,True)
                assert hit,(a,c,z)
                return hit.to_tuple()[4].z*.01
            def line(l,width,start,end):
                def section(d):
                    h = road(d,l)+.008
                    return [at(d,l+delta,h) for delta in (-width/2,width/2)]
                ribbon(paint,start,end,section)
            for s in (-1,1):
                if y==128 or x==400:
                    # Meet the street bevel at the deck edge, outside the quay.
                    def toe(d):
                        h = z if x==0 else z+7*(1-((y-d)/y)**2)**2
                        w = max(.001,1-(d/2)**2)
                        top = h+(.09 if x==0 else .15)
                        return [at(d,s*(half-.08*w),h-.002),
                                at(d,s*(half-.005*w),top+.001),
                                at(d,s*(half+.003),top-.002)]
                    ribbon(stone,0,2,toe)
                elif x!=-485.8:
                    def bevel(d):
                        h = road(d,s*(half-.35))
                        lip = .09 if x==0 else .15
                        w = max(.001,1-(d/3)**2)
                        top = h+lip
                        if x==0 and d<=0:
                            top = road(d,s*(half+.36))
                            return [at(d,s*(half-.16*w),h-.002),
                                    at(d,s*(half+.32*(1-w)-.006*w),top+.001),
                                    at(d,s*(half+.32),top-.002)]
                        return [at(d,s*(half-.16*w),h-.002),
                                at(d,s*(half-.006*w),top+.001),
                                at(d,s*(half+.003),top-.002)]
                    ribbon(stone,-3,3,bevel)
                if y==128:
                    line(s*(half-.32),.12,0,.2)
                elif x==0:
                    line(s*(half-.32),.12,-4,.2)
                elif x==400:
                    line(s*.113,.115,-6.5,0)
                elif x==-485.8:
                    for l in (.46,7.21):
                        # The link's original painted surface dips under the asphalt
                        # between stations 3 and 4.2 during the divider taper.
                        line(s*l,.13,3 if l>1 else -3,5.4)
            if x==-485.8:
                # Rounded granite nose on the link divider's existing three metre taper.
                def nose(d):
                    w = .24*(1-max(0.,(3.55-d)/.85)**2)**.5
                    h = z+.012+(d-2.7)*.16
                    return [at(d,-w,z),at(d,-w*.82,h),at(d,w*.82,h),at(d,w,z)]
                ribbon(stone,2.7,4.7,nose)
            if x==0 and y!=128:
                # Extend the existing nine metre cadence only up to the cross street.
                centre = y-9*int((y-1.5)/9)-9
                line(0,.14,centre-1.5,centre+1.5)
    for name,batch,solid,mat in [('PortoKerbJoints',stone,True,'Granite'),
                                 ('PortoPaintJoints',paint,False,'White')]:
        mesh = u.DynamicMesh()
        b.merge(mesh,batch)
        b.save(name,mesh,None,solid,(DEST+'/M_Bridge_'+mat,))


def restore(api):
    """Reattach the baked local strips after a full city rebuild."""
    for actor in api['actors'].get_all_level_actors():
        if actor.get_actor_label()==ROADS[0]:
            surface(actor.get_editor_property('pieces'),api['load'](api['ART']+'Quays/'+NAME))
    for name in ('PortoKerbJoints','PortoPaintJoints'):
        mesh = api['load'](api['ART']+'Quays/SM_'+name)
        actor = api['spawn'](u.StaticMeshActor,name)
        actor.static_mesh_component.set_static_mesh(mesh)
        if name=='PortoKerbJoints':
            api['block'](actor,actor.static_mesh_component)
        else:
            actor.set_actor_enable_collision(False)
            actor.static_mesh_component.set_cast_shadow(False)


def install(trial=True):
    import shutil
    import build_porto_gaia as b
    level = ROOT/'Content/Pryors/Maps/PortoGaia.umap'
    stamp = level.stat().st_mtime_ns
    if not trial:
        backup = ROOT/'output/pontes-porto'/f'PortoGaia-{stamp}.umap'
        if not backup.exists():
            shutil.copy2(level,backup)
        assert backup.read_bytes()==level.read_bytes()
    ed = u.EditorLoadingAndSavingUtils
    world = ed.load_map(b.MAP)
    target = TRIAL+'/PortoGaia' if trial else b.MAP
    if trial:
        assert world and ed.save_map(world,target)
        b.ART = TRIAL+'/'
    u.SystemLibrary.execute_console_command(world,'AssetCompilingManager.FinishAllCompilation')
    world = ed.load_map(target)
    u.SystemLibrary.execute_console_command(world,'AssetCompilingManager.FinishAllCompilation')
    assert world.get_path_name().startswith(target+'.')
    actors = {a.get_actor_label():a for a in b.actors.get_all_level_actors()}
    assert not {'PortoKerbJoints','PortoPaintJoints'}.intersection(actors)
    assert all(actors.get(k) for k in ROADS)
    material = build(TRIAL if trial else DEST)
    for label in ROADS:
        actor = actors[label]
        actor.modify()
        comp = actor.get_editor_property('pieces') if label==ROADS[0] else actor.static_mesh_component
        surface(comp,material)
    joints(b,world)
    b.actors.select_nothing()
    if not trial and (level.stat().st_mtime_ns!=stamp or backup.read_bytes()!=level.read_bytes()):
        raise RuntimeError('Map changed while open')
    assert ed.save_map(world,target)
    assert ed.load_map(target)
    u.log('ASPHALT saved '+target)
