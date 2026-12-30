"""Install the Boavista crossing into the loaded Porto world. The caller owns map saves."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'Assets/Maps/PortoGaia/Boavista/Boavista.json'
TAG = 'Porto24'
MESH = '/Game/Pryors/Art/PortoGaia/Boavista/SM_Boavista'
MATERIALS = {
    'stone':'Environments/PortoBridge/M_Bridge_Granite', 'dark':'Art/Town/MI_Town_Stone_garage',
    'road':'Environments/Ground/M_Ground_Road', 'paving':'Environments/Ground/M_Ground_Setts',
    'grass':'Environments/Ground/M_Ground_Pad', 'light':'Environments/PortoBridge/M_Bridge_White',
    'bronze':'Environments/Interiors/PortoA1/M_A1_Bronze',
    'patina':'Art/PortoGaia/Boavista/M_BoavistaCast',
}


def cast_finish(ue):
    """Reinterpret the shared VTD lamp texture as weathered cast metal."""
    assets = ue.EditorAssetLibrary
    edit = ue.MaterialEditingLibrary
    path = '/Game/Pryors/'+MATERIALS['patina']
    if assets.does_asset_exist(path):
        return
    mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
        'M_BoavistaCast',path.rsplit('/',1)[0],ue.Material,ue.MaterialFactoryNew())
    def node(cls,x,y):
        return edit.create_material_expression(mat,cls,x,y)
    def sample(kind,sampler,y):
        expr = node(ue.MaterialExpressionTextureSample,-900,y)
        tex = assets.load_asset('/Game/Pryors/Environments/PortoBridge/Textures/lamp_'+kind)
        assert tex
        expr.set_editor_property('texture',tex)
        expr.set_editor_property('sampler_type',sampler)
        return expr
    st = ue.MaterialSamplerType
    base = sample('basecolor',st.SAMPLERTYPE_COLOR,-380)
    normal = sample('dx',st.SAMPLERTYPE_NORMAL,0)
    orm = sample('orm',st.SAMPLERTYPE_MASKS,360)
    color = node(ue.MaterialExpressionMultiply,-340,-300)
    tint = node(ue.MaterialExpressionConstant3Vector,-590,-170)
    tint.set_editor_property('constant',ue.LinearColor(3.2,2.1,1.42,1))
    rough = node(ue.MaterialExpressionAdd,-340,390)
    rough.set_editor_property('const_b',.18)
    metal = node(ue.MaterialExpressionConstant,-320,560)
    metal.set_editor_property('r',.54)
    assert edit.connect_material_expressions(base,'RGB',color,'A')
    assert edit.connect_material_expressions(tint,'',color,'B')
    assert edit.connect_material_expressions(orm,'G',rough,'A')
    mp = ue.MaterialProperty
    for expr,pin,channel in [(color,'',mp.MP_BASE_COLOR),(normal,'RGB',mp.MP_NORMAL),
                             (rough,'',mp.MP_ROUGHNESS),(metal,'',mp.MP_METALLIC)]:
        assert edit.connect_material_property(expr,pin,channel)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)


def build(ue, central=False):
    assets = ue.EditorAssetLibrary
    cast_finish(ue)
    mesh = ue.DynamicMesh()
    source = SOURCE.with_name('BoavistaCentral.json') if central else SOURCE
    mesh_path = MESH+'Central' if central else MESH
    cx,cy = (900,-60200) if central else (-25500,-72400)
    faces = json.loads(source.read_bytes())
    materials = [assets.load_asset('/Game/Pryors/'+MATERIALS[key]) for key in faces]
    assert all(materials), list(zip(faces,materials))
    for slot, (key,data) in enumerate(faces.items()):
        for start in range(0,len(data),24000):
            rows = data[start:start+24000]
            buf = ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [ue.Vector(*p[:3]) for p in rows]
            if key in ('road','paving','grass'):
                # Match the ground importer across the seam, including its world phase.
                buf.uv0 = [ue.Vector2D((p[0]+cx)/400,(p[1]+cy)/400) for p in rows]
            else:
                buf.uv0 = [ue.Vector2D(*p[3:5]) for p in rows]
            buf.normals = [ue.Vector(*p[5:]) for p in rows]
            buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(rows),3)]
            mesh.append_buffers_to_mesh(buf, slot)
    if assets.does_asset_exist(mesh_path):
        surface = assets.load_asset(mesh_path)
    else:
        opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision = False
        surface, result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,mesh_path,opts)
        assert surface and result == ue.GeometryScriptOutcomePins.SUCCESS
    options = ue.GeometryScriptCopyMeshToAssetOptions()
    options.replace_materials = True
    options.new_materials = materials
    options.new_material_slot_names = list(faces)
    _, result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,surface,options,ue.GeometryScriptMeshWriteLOD())
    assert result == ue.GeometryScriptOutcomePins.SUCCESS
    settings = ue.StaticMeshReductionOptions()
    settings.set_editor_property('auto_compute_lod_screen_size',False)
    levels = []
    for percent,size in [(1.,1.),(.52,.38),(.19,.16)]:
        level = ue.StaticMeshReductionSettings()
        level.set_editor_property('percent_triangles',percent)
        level.set_editor_property('screen_size',size)
        levels.append(level)
    settings.set_editor_property('reduction_settings',levels)
    assert ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).set_lods(surface,settings) == 3
    ue.log(f'PORTO24 levels {[surface.get_num_triangles(i) for i in range(3)]}')
    assert assets.save_loaded_asset(surface,False)
    ue.log(f'PORTO24 mesh {mesh.get_triangle_count()} triangles {len(faces)} slots')
    return surface


def install(ue, central=False):
    sys.path.insert(0,str(ROOT/'Tools'))
    from foz_world import block
    from porto_squares import instances
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world.get_name() in ('PortoGaia','Porto24Test'), world.get_name()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    asset = ue.EditorAssetLibrary.load_asset(MESH+'Central' if central else MESH)
    cx,cy = (900,-60200) if central else (-25500,-72400)
    island = 1.48 if central else 1.
    outer = 16.8 if central else 12.
    assert asset
    old = [actor for actor in actors.get_all_level_actors() if actor.actor_has_tag(TAG)]
    if old:
        assert actors.destroy_actors(old)
    def spawn(cls,label):
        actor = actors.spawn_actor_from_class(cls,ue.Vector(cx,cy,4500))
        actor.set_actor_label('Boavista '+label)
        actor.set_editor_property('tags',['FozWorld',TAG])
        return actor
    comp = spawn(ue.StaticMeshActor,'junction').static_mesh_component
    comp.set_static_mesh(asset)
    comp.set_collision_profile_name('NoCollision')
    assert comp.get_num_materials() == len(MATERIALS)
    batch = spawn(ue.PryorsScenery,'contact')
    pieces = batch.get_editor_property('pieces')
    pieces.set_static_mesh(ue.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Cube'))
    pieces.set_editor_property('hidden_in_game',True)
    pieces.set_cast_shadow(False)
    block(batch,pieces)
    span = 2*outer-.06
    boxes = [(0,0,2,yaw,(span*math.cos(math.pi/36),span*math.sin(math.pi/36),.15))
             for yaw in range(0,180,10)]
    for i in range(36):
        a = i*math.pi/18
        if central:
            for j in range(5):
                r = 1670+(j+.5)*54
                boxes.append((r*math.cos(a),r*math.sin(a),2.3-1.94*j,10*i,(.58,r*.00176,.15)))
        else:
            boxes.append((1294*math.cos(a),1294*math.sin(a),-2.8,10*i,(1.98,2.24,.15)))
    for lo,hi,radius in [(-.12,.115,5.8),(.115,.28,2.9),(.28,.44,2.64),(.44,.61,2.37),
                         (.61,2.87,1.81),(2.87,3.35,1.07),(3.35,10.8,.82),
                         (10.8,11.38,1.04),(11.38,12.85,.78)]:
        for yaw in range(0,180,45):
            boxes.append((0,0,(lo+hi)*50*island+8,yaw,(radius*1.84776*island,radius*.76537*island,(hi-lo)*island)))
    instances(ue,pieces,boxes)
    for kind,offset,scale in [('Rosemary',.34,.66),('Shrub',.57,.51)]:
        shrub = spawn(ue.PryorsScenery,kind).get_editor_property('pieces')
        shrub.set_static_mesh(ue.EditorAssetLibrary.load_asset('/Game/Pryors/Environments/Pipas/TreesV2/SM_'+kind))
        shrub.set_collision_profile_name('NoCollision')
        poses = []
        for i in range(4):
            for j in range(4 if central else 3):
                a = i*math.pi/2+offset+j*(.252 if central else .336)
                r = (433+32*math.sin(11*a))*island
                size = scale*(1+.14*math.cos(9*a))
                poses.append((r*math.cos(a),r*math.sin(a),8+12*island,145*i+73*j,(size,)*3))
        instances(ue,shrub,poses)
    actors.select_nothing()
    assert len([a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)])==4
    ue.log('PORTO24 installed, no map save')
    return batch


def verify(ue):
    """Read-only check of the loaded world. Return all failures to the caller."""
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    own = [a for a in actors if a.actor_has_tag(TAG)]
    errors = [] if len(own)==4 else [('actor count',len(own))]
    trace = ue.SystemLibrary
    args = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],ue.DrawDebugTrace.NONE,True)
    def point(x,y,z):
        return ue.Vector(-25500+x,-72400+y,4500+z)
    def polar(r,a,z):
        return point(r*math.cos(a),r*math.sin(a),z)
    def box(p,q,angle):
        return trace.box_trace_single(world,p,q,ue.Vector(235,102,77),
                                      ue.Rotator(yaw=math.degrees(angle)),*args)
    for i in range(72):
        a = i*math.tau/72
        b = a+math.tau/72
        for r in (625,880,1150):
            hit = trace.line_trace_single(world,polar(r,a,190),polar(r,a,-150),*args)
            if not hit or abs(hit.to_tuple()[5].z-4509.5)>1:
                errors.append(('road height',r,i,hit.to_tuple()[5].z if hit else None))
        if box(polar(870,a,100),polar(870,b,100),(a+b+math.pi)/2):
            errors.append(('ring obstruction',i))
    for a in (math.pi-.008,-.136,1.469):
        if box(polar(880,a,100),polar(1650,a,100),a):
            errors.append(('arm obstruction',a))
    if trace.capsule_trace_single(world,point(-550,1280,108),point(-1010,2470,108),40,92,*args):
        errors.append(('pedestrian obstruction',241))
    if not trace.line_trace_single(world,point(-470,0,180),point(0,0,180),*args):
        errors.append(('missing pedestal collision',))
    ue.log(f'PORTO24 verified actors={len(own)} errors={len(errors)} {errors[:8]}')
    return errors
