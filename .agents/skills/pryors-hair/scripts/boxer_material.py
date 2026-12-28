"""Build the Boxer variant without changing the two-tone material used by Mullet."""
import unreal as u


def boxer_material(folder):
    library = u.EditorAssetLibrary
    edit = u.MaterialEditingLibrary
    path = folder + '/M_Raven_Boxer'
    if library.does_asset_exist(path):
        return library.load_asset(path)
    mat = library.duplicate_asset(folder + '/M_Raven_LocksTwo', path)
    prop = u.MaterialProperty.MP_WORLD_POSITION_OFFSET
    existing = edit.get_material_property_input_node(mat, prop)
    assert existing
    output = edit.get_material_property_input_node_output_name(mat, prop)

    def node(kind, x, y, **settings):
        result = edit.create_material_expression(mat, kind, x, y)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    # Static mesh positions in centimetres. Rear is negative Y in Unreal.
    position = node(u.MaterialExpressionPreSkinnedPosition, -1550, 1700)
    angle = node(u.MaterialExpressionScalarParameter, -1550, 1900, parameter_name='BraidPitch', default_value=0.)
    pins = []
    for name in ('RestPoint', 'PitchRadians'):
        pin = u.CustomInput()
        pin.set_editor_property('input_name', name)
        pins.append(pin)
    bend = node(u.MaterialExpressionCustom, -1200, 1700, inputs=pins,
                output_type=u.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float a = PitchRadians * smoothstep(0.0, 2.3, 158.4 - RestPoint.z);
float2 p = RestPoint.yz - float2(-7.4, 158.4);
float s, c;
sincos(a, s, c);
return float3(0, (c-1)*p.x + s*p.y, (c-1)*p.y - s*p.x);
""")
    world = node(u.MaterialExpressionTransform, -850, 1700,
                 transform_source_type=u.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL,
                 transform_type=u.MaterialVectorCoordTransform.TRANSFORM_WORLD)
    add = node(u.MaterialExpressionAdd, -450, 1550)
    for src, channel, dest, pin in ((position, '', bend, 'RestPoint'), (angle, '', bend, 'PitchRadians'),
                                    (bend, '', world, ''), (world, '', add, 'B'), (existing, output, add, 'A')):
        assert edit.connect_material_expressions(src, channel, dest, pin), pin
    assert edit.connect_material_property(add, '', prop)
    edit.recompile_material(mat)
    assert library.save_loaded_asset(mat, False)
    return mat
