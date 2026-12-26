"""Reads the assets of one weapon from disk and prints what they hold. Saves nothing. Called by weapon.py (env WEAPON)."""
import os
import unreal as ue
W = os.environ['WEAPON']
FOLDER = f'/Game/Pryors/Equipment/Weapons/{W}'
LIB = ue.EditorAssetLibrary
SUB = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)


def show(text): ue.log_warning('WEAPON_READ ' + text)


def get(o, key):
    try: return o.get_editor_property(key)
    except Exception: return '?'


for name in sorted(p.split('.')[-1] for p in LIB.list_assets(FOLDER) if p.split('.')[-1].startswith('SM_')):
    m = LIB.load_asset(f'{FOLDER}/{name}')
    b, s = m.get_bounding_box(), m.get_bounds()
    show(f'{name} tris={[m.get_num_triangles(i) for i in range(m.get_num_lods())]} nanite={m.get_editor_property("nanite_settings").enabled} '
         f'min=({b.min.x:.2f},{b.min.y:.2f},{b.min.z:.2f}) max=({b.max.x:.2f},{b.max.y:.2f},{b.max.z:.2f}) radius={s.sphere_radius:.2f}')
    show(f'{name} screens={[round(x, 5) for x in SUB.get_lod_screen_sizes(m)]} group={get(m, "lod_group")} uv={SUB.get_num_uv_channels(m, 0)} '
         f'slots={[(str(x.material_slot_name), x.material_interface.get_path_name() if x.material_interface else None) for x in m.static_materials]}')
    body = get(m, 'body_setup')
    show(f'{name} simple_collision={SUB.get_simple_collision_count(m)} convex={SUB.get_convex_collision_count(m)} trace={SUB.get_collision_complexity(m)} '
         f'profile={get(get(body, "default_instance"), "collision_profile_name")} '
         f'sockets={[str(x.socket_name) for x in m.get_sockets_by_tag("")]} cpu={get(m, "allow_cpu_access")} lightmap={get(m, "light_map_resolution")},{get(m, "light_map_coordinate_index")}')
    for i in range(m.get_num_lods()):
        q = SUB.get_lod_build_settings(m, i)
        show(f'{name} L{i} ' + ' '.join(f'{k}={get(q, k)}' for k in ('recompute_normals', 'recompute_tangents', 'use_mikk_t_space', 'use_full_precision_u_vs', 'use_high_precision_tangent_basis', 'generate_lightmap_u_vs', 'build_reversed_index_buffer', 'distance_field_resolution_scale')))
for name in (f'T_{W}_BaseColor', f'T_{W}_Normal', f'T_{W}_RM'):
    t = LIB.load_asset(f'{FOLDER}/{name}')
    show(f'{name} {LIB.find_asset_data(t.get_path_name()).get_tag_value("Dimensions")} ' + ' '.join(f'{k}={get(t, k)}' for k in ('srgb', 'compression_settings', 'flip_green_channel', 'lod_group', 'never_stream', 'mip_gen_settings', 'virtual_texture_streaming', 'max_texture_size')))
m = LIB.load_asset(f'{FOLDER}/M_{W}')
E = ue.MaterialEditingLibrary
show(f'M_{W} params=' + str({str(k): E.get_material_default_scalar_parameter_value(m, k) for k in E.get_scalar_parameter_names(m)}) + f' two_sided={get(m, "two_sided")}')
show(f'M_{W} usage=' + str([k for k in ('used_with_instanced_static_meshes', 'used_with_nanite', 'used_with_skeletal_mesh') if get(m, k) is True]))
for p in ('BASE_COLOR', 'NORMAL', 'ROUGHNESS', 'METALLIC', 'AMBIENT_OCCLUSION', 'SPECULAR'):
    k = getattr(ue.MaterialProperty, 'MP_' + p)
    n = E.get_material_property_input_node(m, k)
    show(f'M_{W} {p} <- {n.get_class().get_name() if n else None} {E.get_material_property_input_node_output_name(m, k) if n else ""} {n.get_editor_property("texture").get_name() if isinstance(n, ue.MaterialExpressionTextureSample) else ""}')
show('DONE')
