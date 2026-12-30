"""Reversible, component-only surface overrides for the PortoGaia landmark pass.

The map owner calls build(ue) in an editor, install(ue) after last placement,
then verify(ue) on the reopened world. This module never saves a level.
"""
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
DEST = '/Game/Pryors/Art/PortoGaia/LandmarkFinishes'
BRIDGE = '/Game/Pryors/Environments/PortoBridge/Textures/'
D2 = '/Game/Pryors/Environments/Interiors/PortoD2/Textures/'
TOWN = '/Game/Pryors/Art/Town/T_Town_'
NOISE = '/Game/Pryors/Environments/Ground/T_GroundNoise'

# The source bitmaps are already imported. The second value is a repeat in cm.
RECIPES = {
    'Granite': (BRIDGE+'stone_', 80, 'Masonry',
                dict(HEIGHT='36.', LENGTH='78.', TINT='float3(.95,.97,.99)', WATER='0.')),
    'Pier': (BRIDGE+'stone_', 80, 'Masonry',
             dict(HEIGHT='48.', LENGTH='104.', TINT='float3(.94,.96,.96)', WATER='Pivot.z')),
    'Ashlar': (BRIDGE+'stone_', 80, 'Masonry',
               dict(HEIGHT='46.', LENGTH='94.', TINT='float3(1.29,1.27,1.22)', WATER='0.')),
    'Quoin': (BRIDGE+'stone_', 80, 'Quoin', dict(TINT='float3(.86,.87,.88)')),
    'Basalt': (BRIDGE+'stone_', 80, 'Quoin', dict(TINT='float3(.41,.44,.47)')),
    'Render': (D2+'wall_', 300, 'Render', {}),
    'Formwork': (TOWN+'Concrete_', 300, 'Formwork', {}),
    'Glazing': (D2+'glass_', 160, 'Glazing', dict(MODERN='0.')),
    'CurtainWall': (D2+'glass_', 160, 'Glazing', dict(MODERN='1.')),
    'Canopy': (D2+'ivory_', 150, 'Canopy', {}),
    'Stand': (D2+'navy_', 100, 'Stand', {}),
    'Cast': (BRIDGE+'lamp_', 100, 'Cast', {}),
    'Pitch': ('/Game/Pryors/Environments/Ground/T_GroundTurf_', 230, 'Pitch', {}),
}

# White limestone slots on three facades originally refer to the chequered
# interior floor. Do not edit that shared material or its other users.
HISTORIC = {'M_PJ_Granite': 'Granite', 'M_PJ_Limestone': 'Ashlar', 'M_ES_glass': 'Glazing'}
V3 = {'M_PortoGranite': 'Granite', 'MI_Town_Wall_ivory': 'Render', 'MI_glass_dark': 'Glazing'}
BRIDGE_STONE = {'M_Bridge_Granite': 'Quoin'}
CAST_BUILDING = {'M_CasaDaMusicaConcrete': 'Formwork', 'M_Bridge_stone': 'Granite',
                 'M_Bridge_glass': 'CurtainWall'}
TARGETS = {
    # Key by exact mesh name and owning tag. Never scan materials globally.
    'SM_Porto01_Stone': ('Porto01', BRIDGE_STONE),
    'SM_SerraPilar': ('Porto02', {'M_PJ_Granite': 'Granite', 'M_PJ_Plaster': 'Render'}),
    'SM_Clerigos': ('Porto03', HISTORIC),
    'SM_Cathedral': ('Porto04', V3),
    'SM_SaoBento': ('Porto05', HISTORIC),
    'SM_Cellars39': ('Porto08', V3),
    'SM_Cellars458': ('Porto08', V3),
    'SM_Cellars459': ('Porto08', V3),
    'SM_Porto09_Hall': ('Porto09', {'M_PortoGranite': 'Granite', 'MI_glass_dark': 'Glazing'}),
    'SM_Porto09_Aliados': ('Porto09', BRIDGE_STONE),
    'SM_Porto09_Apron': ('Porto09', BRIDGE_STONE),
    'SM_Bolhao': ('Porto10', {'M_PJ_Limestone': 'Ashlar', 'M_PortoGranite': 'Granite',
                              'MI_glass_dark': 'Glazing', 'M_C2_Cream': 'Render'}),
    'SM_Porto11': ('Porto11', {'MI_Pharmacy_granite': 'Quoin'}),
    'SM_PalacioBolsa': ('Porto12', V3),
    'SM_Carmo': ('Porto13', V3),
    'SM_Chapel': ('Porto14', {'M_CM_Porto14_granite': 'Basalt'}),
    'SM_GuindaisLine': ('Porto15_Guindais', {'M_PortoGranite': 'Granite'}),
    'SM_GuindaisWall': ('Porto16_Guindais', BRIDGE_STONE),
    'SM_BeiraRio': ('Porto18', {'M_CM_Architecture_MarketGranite': 'Quoin'}),
    'SM_Arrabida': ('Porto19', BRIDGE_STONE),
    'SM_ArrabidaLinks': ('Porto19Links', BRIDGE_STONE),
    'SM_InfanteLow': ('Porto20', BRIDGE_STONE),
    'SM_MariaPia': ('Porto21', {'M_Bridge_Granite': 'Pier'}),
    'SM_CasaDaMusica': ('Porto22', CAST_BUILDING),
    'SM_Stadium': ('Porto23', {**CAST_BUILDING, 'M_Bridge_navy': 'Stand',
                              'M_Bridge_ivory': 'Canopy', 'MI_Pipas_Grass': 'Pitch'}),
    'SM_Boavista': ('Porto24', {**BRIDGE_STONE, 'MI_Town_Stone_garage': 'Basalt',
                                'M_BoavistaCast': 'Cast'}),
    'SM_Felgueiras': ('Porto25', {'M_PortoGranite': 'Granite'}),
    'SM_Porto27_Tavern': ('Porto27', {'M_CM_Architecture_MarketGranite': 'Quoin'}),
    'SM_CafeVilar': ('Porto28', {'MI_Pharmacy_granite': 'Quoin'}),
    'SM_CarmoPanel': ('Porto30', {'M_PortoGranite': 'Quoin'}),
}
VARIANTS = {
    'SM_StadiumGrand': 'SM_Stadium',
    'SM_BoavistaCentral': 'SM_Boavista',
    'SM_SaoBentoHall': 'SM_SaoBento',
    'SM_BookshopHall': 'SM_Porto11',
    'SM_CasaDaMusicaHall': 'SM_CasaDaMusica',
}


def original_mesh(name):
    """Keep the original tag and surface assignments for installed variants."""
    return VARIANTS.get(name, name)


def recipe(key):
    family, span, name, parameters = RECIPES[key]
    code = (HERE / 'Surface.ush').read_text(encoding='utf8')
    finish = (HERE / (name+'.ush')).read_text(encoding='utf8')
    if key == 'Pitch':
        return finish, dict(Colour=family+'BaseColor', Relief=family+'Normal', Variation=NOISE)
    for token, value in dict(FINISH=finish, SPAN=f'{span}.', **parameters).items():
        code = code.replace('@'+token+'@', value)
    if '@' in code:
        raise ValueError(f'Unresolved shader token for {key}')
    channels = ('BaseColor','Normal','ORM') if family.startswith(TOWN) else ('basecolor','dx','orm')
    paths = {pin: family+channel for pin, channel in zip(('Colour','Relief','Packed'), channels)}
    return code, dict(paths, Variation=NOISE)


def asset_path(key):
    return DEST + '/M_Landmark_' + key


def _set(obj, **fields):
    for k, v in fields.items():
        obj.set_editor_property(k, v)
    return obj


def _build(ue, key, *, rebuild):
    lib, edit = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    path = asset_path(key)
    if lib.does_asset_exist(path) and not rebuild:
        return 'existing'
    code, paths = recipe(key)
    textures = {pin: lib.load_asset(file) for pin, file in paths.items()}
    for pin, tex in textures.items():
        if not tex:
            raise RuntimeError(f'Missing texture for {key}: {paths[pin]}')
    if lib.does_asset_exist(path):
        mat = lib.load_asset(path)
        edit.delete_all_material_expressions(mat)
    else:
        mat = ue.AssetToolsHelpers.get_asset_tools().create_asset(
            path.rsplit('/',1)[1], DEST, ue.Material, ue.MaterialFactoryNew())
    if not mat:
        raise RuntimeError(f'Could not create {path}')
    _set(mat, tangent_space_normal=False)
    types = ue.CustomMaterialOutputType
    prop = ue.MaterialProperty
    outputs = {'WorldNormal': prop.MP_NORMAL, 'SurfaceAO': prop.MP_AMBIENT_OCCLUSION,
               'SurfaceRoughness': prop.MP_ROUGHNESS, 'SurfaceMetal': prop.MP_METALLIC}
    extra = [_set(ue.CustomOutput(), output_name=name,
                  output_type=types.CMOT_FLOAT3 if name=='WorldNormal' else types.CMOT_FLOAT1)
             for name in outputs]
    expr = edit.create_material_expression(mat, ue.MaterialExpressionCustom, -380, 0)
    coord = 'Place' if key == 'Pitch' else 'Pivot'
    pins = [_set(ue.CustomInput(), input_name=pin) for pin in (coord, *textures)]
    _set(expr, inputs=pins, additional_outputs=extra, output_type=types.CMOT_FLOAT3, code=code)
    kind = ue.MaterialExpressionTextureCoordinate if key == 'Pitch' else ue.MaterialExpressionActorPositionWS
    pivot = edit.create_material_expression(mat, kind, -850, -230)
    if not edit.connect_material_expressions(pivot, '', expr, coord):
        raise RuntimeError(f'Could not bind pivot of {key}')
    sampler = ue.MaterialSamplerType
    kinds = {'Colour': sampler.SAMPLERTYPE_COLOR, 'Relief': sampler.SAMPLERTYPE_NORMAL,
             'Packed': sampler.SAMPLERTYPE_MASKS, 'Variation': sampler.SAMPLERTYPE_MASKS}
    for i, (pin, tex) in enumerate(textures.items()):
        node = edit.create_material_expression(mat, ue.MaterialExpressionTextureObjectParameter, -850, 230*i)
        _set(node, parameter_name=pin, texture=tex, sampler_type=kinds[pin])
        if not edit.connect_material_expressions(node, '', expr, pin):
            raise RuntimeError(f'Could not bind {key} {pin}')
    for pin, field in {'return': prop.MP_BASE_COLOR, **outputs}.items():
        if not edit.connect_material_property(expr, pin, field):
            raise RuntimeError(f'Could not bind {key} {pin}')
    edit.set_material_usage(mat, ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    if '-nullrhi' not in ue.SystemLibrary.get_command_line().lower():
        edit.recompile_material(mat)
    if not lib.save_loaded_asset(mat, False):
        raise RuntimeError(f'Could not save {path}')
    ue.log(f'PORTO_FINISH saved {path}')
    return 'saved'


def build(ue, *, rebuild=False):
    """Write only new material packages. Opt into refreshing an installed graph."""
    return {key: _build(ue, key, rebuild=rebuild) for key in RECIPES}


def _inventory(ue):
    assets = {k: ue.EditorAssetLibrary.load_asset(asset_path(k)) for k in RECIPES}
    if not all(assets.values()):
        raise RuntimeError(f'Missing landmark finishes: {[k for k,m in assets.items() if not m]}')
    counts = Counter()
    rows = []
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        comp = actor.static_mesh_component
        mesh = comp.static_mesh
        if not mesh:
            continue
        key = original_mesh(mesh.get_name())
        if key not in TARGETS:
            continue
        tag, mapping = TARGETS[key]
        if not actor.actor_has_tag(tag):
            continue
        counts[key] += 1
        matches = 0
        for index in range(comp.get_num_materials()):
            source = mesh.get_material(index)
            actual = comp.get_material(index)
            if not source or not actual:
                raise RuntimeError(f'Missing source material on {key} slot {index}')
            dest = mapping.get(source.get_name())
            if dest is None:
                continue
            if actual != source and actual != assets[dest]:
                raise RuntimeError(f'Unexpected override on {key} slot {index}: {actual.get_path_name()}')
            rows.append((actor, comp, index, key, source, assets[dest]))
            matches += 1
        if not matches:
            raise RuntimeError(f'No architectural material slots matched {key}')
    invalid = {name: counts[name] for name in TARGETS if counts[name] != 1}
    if invalid:
        raise RuntimeError(f'Expected one landmark of each kind: {invalid}')
    return rows


def _apply(ue, *, write):
    rows = _inventory(ue)
    changed = 0
    by_mesh = {}
    for actor, comp, index, key, source, dest in rows:
        if write and comp.get_material(index) != dest:
            actor.modify()
            comp.modify()
            comp.set_material(index, dest)
            changed += 1
        if comp.get_material(index) != dest:
            raise RuntimeError(f'Incorrect finish on {key} slot {index}')
        by_mesh.setdefault(comp.static_mesh.get_name(), []).append(
            [index, source.get_name(), dest.get_name()])
    ue.log(f'PORTO_FINISH checked {len(by_mesh)} meshes, {len(rows)} slots, {changed} changed')
    return dict(meshes=by_mesh, slots=len(rows), changed=changed)


def install(ue):
    return _apply(ue, write=True)


def verify(ue):
    return _apply(ue, write=False)
