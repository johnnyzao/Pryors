"""Run in the Unreal Python executor. Preserve each original atlas and stain only the Ranch timber."""
import unreal as u

DEST = '/Game/Pryors/Environments/Homes/Ranch'
SOURCE = '/Game/Pryors/Environments/Interiors'
lib, edit = u.EditorAssetLibrary, u.MaterialEditingLibrary
# Pixel bounds in source regions.json, including half the padding. Vertical grain follows V.
# Reference luminance in linear RGB retains the original grooves, knots and local chips.
regions = {
    'HouseFurniture': ('p.y<666 || (p.x>390 && p.y<803)', 'p.y<666 || (p.y>704 && p.y<743)', '.123'),
    'HouseSoft': ('(p.x<646 && p.y>512 && p.y<728) || (p.x>512 && p.y>728 && p.y<904)', 'p.y<728', '.123'),
    'YardProps': ('(p.x<448 && p.y>482 && p.y<988) || (p.x>780 && p.y>925 && p.y<945)', 'false', 'p.y>824 && p.y<946 ? .092 : .381'),
    'SteelProps': ('(p.x<308 && p.y>298 && p.y<456) || (p.x>744 && p.y>790 && p.y<806)', 'false', '.142'),
    'ShopFurniture': ('(p.x<666 && p.y<378) || (p.x>392 && p.y>378 && p.y<442)', 'false', '.123'),
}


def node(kind, x, y, **values):
    n = edit.create_material_expression(material, kind, x, y)
    for k, v in values.items():
        n.set_editor_property(k, v)
    return n


def expression(code, size, x, y, **sources):
    pins = []
    for key in sources:
        pin = u.CustomInput()
        pin.set_editor_property('input_name', key)
        pins.append(pin)
    result = node(u.MaterialExpressionCustom, x, y, code=code, inputs=pins,
                  output_type=getattr(u.CustomMaterialOutputType, f'CMOT_FLOAT{size}'))
    for key, (src, channel) in sources.items():
        assert edit.connect_material_expressions(src, channel, result, key)
    return result


for family, (mask, vertical, reference) in regions.items():
    name = 'M_Ranch_' + family
    path = DEST + '/' + name
    if lib.does_asset_exist(path):
        material = lib.load_asset(path)
        edit.delete_all_material_expressions(material)
    else:
        material = u.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    uv = node(u.MaterialExpressionTextureCoordinate, -1400, 0)
    # RanchParts wood strip spans pixels 868..960. Mirror within the strip to keep the cross-grain scale.
    grain = expression(f"""float2 p=UV*1024;
float2 q=({vertical}) ? UV.yx : UV;
return float2(q.x*.62, (876+76*abs(frac(q.y*4.1)*2-1))/2048);""", 2, -1100, 0, UV=(uv, ''))
    samples = []
    for i, (src, sampler) in enumerate([('BaseColor','COLOR'), ('Normal','NORMAL'), ('ORM','MASKS'), ('Timber','COLOR')]):
        texture = lib.load_asset(DEST+'/T_RanchParts_BaseColor' if i==3 else f'{SOURCE}/T_{family}_{src}')
        assert texture
        samples.append(node(u.MaterialExpressionTextureSample, -740, i*300, texture=texture,
                            sampler_type=getattr(u.MaterialSamplerType, 'SAMPLERTYPE_'+sampler)))
    base, normal, orm, timber = samples
    assert edit.connect_material_expressions(grain, '', timber, 'UVs')
    color = expression(f"""float2 p=UV*1024;
float detail=dot(Albedo,float3(.299,.587,.114))/({reference});
return ({mask}) ? Wood*1.38*clamp(detail,.12,3.8) : Albedo;""", 3, -300, 0,
                       UV=(uv,''), Albedo=(base,'RGB'), Wood=(timber,'RGB'))
    finish = expression(f'float2 p=UV*1024; return ({mask}) ? lerp(R,.56,.65) : R;',
                        1, -300, 500, UV=(uv,''), R=(orm,'G'))
    for src, channel, prop in [(color,'','BASE_COLOR'), (normal,'RGB','NORMAL'), (orm,'R','AMBIENT_OCCLUSION'),
                               (finish,'','ROUGHNESS'), (orm,'B','METALLIC')]:
        assert edit.connect_material_property(src, channel, getattr(u.MaterialProperty,'MP_'+prop))
    edit.recompile_material(material)
    assert lib.save_loaded_asset(material, False)
    u.log('RANCH_WOOD '+name)
u.log('RANCH_WOOD PASS')
