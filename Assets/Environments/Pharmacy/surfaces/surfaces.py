"""PRYORS pharmacy material library, in metres. Blender 4.5 / glTF 2.0."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
# Key: (physical size along UV, sRGB control colour, roughness, metallic, alpha).
# Control colours let the neutral construction pass run before map generation.
MATERIALS = {
    'granite': ((.80, .80), 'b8afa3', .77, 0, 1),
    'plinth': ((1.6, .55), 'a39a8b', .81, 0, 1),
    'render': ((3., 3.), 'd1bda6', .84, 0, 1),
    'azulejo': ((1.20, 1.20), 'ced0ca', .38, 0, 1),
    'sidewalk': ((1.667, 1.386), 'b0a698', .79, 0, 1),
    'asphalt': ((3., 3.), '565451', .86, 0, 1),
    'roof': ((2., 2.), 'a6644e', .78, 0, 1),
    'wood': ((1.20, .60), '995a2d', .43, 0, 1),
    'boards': ((1.20, .80), '995a2d', .48, 0, 1),
    'paint': ((1., 1.), 'ded4bd', .44, 0, 1),
    'green': ((1., 1.), '1b4037', .41, 0, 1),
    'fascia': ((2.5, .60), '1b3a33', .43, 0, 1),
    'steel': ((1., 1.), 'acb3b4', .32, .94, 1),
    'iron': ((1., 1.), '26292b', .53, .16, 1),
    'rubber': ((1., 1.), '222527', .74, 0, 1),
    'floor': ((2.4, 2.4), 'b9ad99', .43, 0, 1),
    'plaster': ((3., 3.), 'e2ddcd', .84, 0, 1),
    'glass': ((1.6, 1.6), '93aaa4', .16, 0, .18),
}


def span(key):
    """Divide metric coordinates by these values when writing the UVs."""
    return MATERIALS[key][0]


def _linear(h):
    return [((x / 255. + .055) / 1.055) ** 2.4 if x > 10 else x / 3294.6
            for x in bytes.fromhex(h)]


def _settings(bpy):
    group = bpy.data.node_groups.get('glTF Material Output')
    if not group:
        group = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        group.interface.new_socket(name='Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        group.nodes.new('NodeGroupInput')
        group.nodes.new('NodeGroupOutput')
    return group


def mat(key):
    """Build one shared node tree per key. A final build requires manifest.json."""
    import bpy
    _, colour, roughness, metal, alpha = MATERIALS[key]
    name = 'Pharmacy_' + key
    existing = bpy.data.materials.get(name)
    if existing is not None:
        return existing
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (*_linear(colour), alpha)
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = material.diffuse_color
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Alpha'].default_value = alpha
    if alpha < 1:
        material.surface_render_method = 'BLENDED'
        material.use_transparency_overlap = False
    manifest = HERE / 'manifest.json'
    if not manifest.exists():
        print(f'Construction material, no PBR maps yet: {key}')
        material['construction'] = True
        return material
    info = json.loads(manifest.read_text(encoding='utf-8'))[key]

    def node(kind, x, y):
        created = tree.nodes.new(kind)
        created.location = x, y
        return created

    def texture(channel, y):
        path = HERE / info[channel]
        if not path.is_file():
            path = HERE / 'maps' / path.name
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = 'sRGB' if channel == 'basecolor' else 'Non-Color'
        tex = node('ShaderNodeTexImage', -960, y)
        tex.image = image
        tex.label = channel
        tex.extension = 'REPEAT'
        return tex.outputs['Color']

    link = tree.links.new
    link(texture('basecolor', 530), shader.inputs['Base Color'])
    split = node('ShaderNodeSeparateColor', -560, 140)
    split.mode = 'RGB'
    link(texture('orm', 160), split.inputs[0])
    link(split.outputs[1], shader.inputs['Roughness'])
    link(split.outputs[2], shader.inputs['Metallic'])
    group = node('ShaderNodeGroup', -330, 470)
    group.node_tree = _settings(bpy)
    link(split.outputs[0], group.inputs['Occlusion'])
    normal = node('ShaderNodeNormalMap', -560, -280)
    normal.inputs['Strength'].default_value = info['normal_strength']
    link(texture('normal', -260), normal.inputs['Color'])
    link(normal.outputs['Normal'], shader.inputs['Normal'])
    return material
