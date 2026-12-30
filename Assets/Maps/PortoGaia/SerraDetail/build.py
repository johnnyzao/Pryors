"""Run in Blender 4.5 background. No engine, external packages or new maps."""
from collections import defaultdict
import gzip
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
SHARED = ROOT/'Assets/Shared/Materials/Dock07'
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import stonework as w


def finish(slot):
    # Link the two shared VTD recipes. The game uses existing world-projected materials.
    key = 'lamp' if slot == w.IRON else 'stone'
    mat = bpy.data.materials.new(slot)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = {}
    for i, channel in enumerate(('basecolor', 'normal', 'orm')):
        path = SHARED / key / f'{key}_{channel}.png'
        node = nodes.new('ShaderNodeTexImage')
        node.location = (-1050, 360-i*340)
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = 'sRGB' if not i else 'Non-Color'
        maps[channel] = node.outputs[0]
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-695, -264)
    link(maps['orm'], split.inputs[0])
    link(split.outputs[1], shader.inputs['Roughness'])
    link(split.outputs[2], shader.inputs['Metallic'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-475, -120)
    link(maps['normal'], normal.inputs['Color'])
    link(normal.outputs[0], shader.inputs['Normal'])
    color = maps['basecolor']
    if slot == w.IRON:
        grey = nodes.new('ShaderNodeRGBToBW')
        grey.location = (-720, 278)
        link(color, grey.inputs[0])
        scale = nodes.new('ShaderNodeMath')
        scale.operation = 'MULTIPLY_ADD'
        scale.inputs[1].default_value = 2.15
        scale.inputs[2].default_value = .025
        scale.location = (-490, 340)
        link(grey.outputs[0], scale.inputs[0])
        color = scale.outputs[0]
    if slot == w.BLOCK:
        mix = nodes.new('ShaderNodeMixRGB')
        mix.location = (-550, 376)
        mix.inputs[0].default_value = .42
        mix.inputs[1].default_value = (.29, .278, .255, 1)
        link(color, mix.inputs[2])
        color = mix.outputs[0]
    ao = nodes.new('ShaderNodeMixRGB')
    ao.blend_type = 'MULTIPLY'
    ao.location = (-284, 338)
    ao.inputs[0].default_value = 1
    link(color, ao.inputs[1])
    link(split.outputs[0], ao.inputs[2])
    link(ao.outputs[0], shader.inputs['Base Color'])
    return mat


def part(group, title, faces, materials, z_scale):
    mesh = bpy.data.meshes.new(title)
    index, polygons = {}, []
    for _, loop in faces:
        polygons.append([index.setdefault(tuple(round(c, 4) for c in p), len(index)) for p in loop])
    mesh.from_pydata(list(index), [], polygons)
    assert not mesh.validate(), title
    for mat in materials.values():
        mesh.materials.append(mat)
    layer = mesh.uv_layers.new(name='Surface')
    scale = Vector((1, 1, z_scale))
    for poly, (key, _) in zip(mesh.polygons, faces):
        poly.material_index = list(materials).index(key)
        assert poly.area > .01, (title, poly.index)
        # Real size even when the editor stretches the church vertically.
        n = Vector((poly.normal.x, poly.normal.y, poly.normal.z/z_scale)).normalized()
        u = Vector((-n.y, n.x, 0)).normalized() if abs(n.z) < .9999 else Vector((1, 0, 0))
        v = n.cross(u).normalized()
        for j in poly.loop_indices:
            span = {'SP_Plaster':300,'SP_Clay':200}.get(key,w.SPANS.get(key))
            p = mesh.vertices[mesh.loops[j].vertex_index].co * scale / span
            layer.data[j].uv = p.dot(u), p.dot(v)
    mesh.calc_loop_triangles()
    obj = bpy.data.objects.new(title, mesh)
    obj.scale.z = z_scale
    group.objects.link(obj)
    return obj


def buffers(obj, target):
    """Emit the actual Blender triangulation in local cm, with flat corner normals."""
    mesh = obj.data
    tex = mesh.uv_layers.active.data
    for tri in mesh.loop_triangles:
        assert tri.area > .001
        slot = mesh.materials[tri.material_index].name
        for j in tri.loops:
            vertex = mesh.vertices[mesh.loops[j].vertex_index]
            row = [*vertex.co, *tri.normal, *tex[j].uv]
            target[slot].extend(round(float(k), 5) for k in row)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    materials = {slot: finish(slot) for slot in w.SPANS}
    result = {}
    for family, zscale in (('Orders', w.SCALE), ('Belvedere', 1.0)):
        levels = result[family] = []
        for lod in range(3):
            title = f'{family}_L{lod}'
            group = bpy.data.collections.new(title)
            scene.collection.children.link(group)
            sections = defaultdict(list)
            for section, key, loop in w.generate(family, lod):
                sections[section].append((key, loop))
            level = {key: [] for key in materials}
            levels.append(level)
            for section, rows in sections.items():
                obj = part(group, f'{section}_L{lod}', rows, materials, zscale)
                buffers(obj, level)
            group.hide_viewport = group.hide_render = lod != 0
            print(title, {k: len(v)//24 for k, v in level.items()})
    import court_author
    shell=court_author.assemble(materials,sys.modules[__name__])
    encoded=json.dumps(shell,separators=(',', ':'),allow_nan=False).encode()
    (HERE/'SerraCourt.json.gz').write_bytes(gzip.compress(encoded,compresslevel=6,mtime=0))
    payload = json.dumps(result, separators=(',', ':'), allow_nan=False).encode()
    (HERE/'SerraDetail.json.gz').write_bytes(gzip.compress(payload, compresslevel=6, mtime=0))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'SerraDetail.blend'), compress=True, relative_remap=False)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'SerraDetail.blend'), compress=True)


if __name__ == '__main__':
    build()
