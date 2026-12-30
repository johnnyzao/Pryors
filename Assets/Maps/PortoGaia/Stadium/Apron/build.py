"""Rebuild the continuous footpath in Blender 4.5 from the Porto terrain."""
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apron

ASSETS = HERE.parents[3]
GROUND = ASSETS/'Environments/Street/Ground/tex'
STONE = ASSETS/'Environments/Pharmacy/surfaces/maps'
REPEAT = json.loads((GROUND/'sizes.json').read_bytes())['setts']
DECK = apron.ORIGIN[2]/100
RINGS = (0., .24, .35, .50, 1.18, 2.25, 3.32, 4., 4.15, 4.26, apron.WIDTH)
N = apron.SEGMENTS


def terrain():
    data = json.loads((HERE.parents[1]/'River/terrain.json').read_bytes())
    points = np.array(data['positions']).reshape(-1, 3)[:, [0, 2, 1]]
    triangles = points[np.array(data['indices']).reshape(-1, 3)]
    centre = np.array(apron.ORIGIN[:2]) / 100
    bounds = triangles[:, :, :2]
    keep = ((bounds.max(axis=1) > centre-55) & (bounds.min(axis=1) < centre+55)).all(axis=1)
    triangles = triangles[keep]
    xy = triangles[:, :, :2]
    mats = np.concatenate((xy, np.ones((*xy.shape[:2], 1))), axis=2)
    valid = abs(np.linalg.det(mats)) > 1e-10
    inverse = np.linalg.inv(mats[valid])
    elevations = triangles[valid, :, 2]
    low, high = xy[valid].min(axis=1)-1e-7, xy[valid].max(axis=1)+1e-7

    def sample(x, y):
        p = apron.world(x, y)
        near = np.flatnonzero(((low <= p) & (p <= high)).all(axis=1))
        weights = np.array((*p, 1.)) @ inverse[near]
        hits = np.flatnonzero(weights.min(axis=1) >= -1e-7)
        assert len(hits), p
        h = hits[0]
        return float(weights[h] @ elevations[near[h]]) - DECK

    return sample


def inside(i):
    # Cover the coarser 32-sided silhouette wherever the usual 20 cm lap falls short.
    a = (i//4)*4
    x, y = apron.local(a, 0)
    u, v = apron.local(a+4, 0)
    def distance(r):
        px, py = apron.local(i, r)
        return (px-x)*(v-y) - (py-y)*(u-x)
    return -max(.20, .015 + distance(0)/(distance(1)-distance(0)))


def along_arc(i, f, r):
    a = apron.local(i, inside(i) if r is None else r)
    b = apron.local(i+1, inside(i+1) if r is None else r)
    return tuple(x + f*(y-x) for x, y in zip(a, b))


def sections():
    # Preserve the exact platform chords. Run granite seams across the paving
    # every eighth bay, with a double-width strip at the four main axes.
    for i in range(N):
        length = math.dist(apron.local(i, 0), apron.local(i+1, 0))
        yield i, 0., i%8 == 0
        if i%8 == 0:
            yield i, (.16 if i%32 == 0 else .08)/length, False
        yield i, .5, False
        if (i+1)%8 == 0:
            yield i, 1. - (.16 if (i+1)%32 == 0 else .08)/length, True


def surface(sample):
    rows = list(sections())
    verts, faces, slots = [], [], []
    for i, f, _ in rows:
        outer = sample(*along_arc(i, f, apron.WIDTH)) + .016
        for r in (None, *RINGS):
            x, y = along_arc(i, f, r)
            t = (r or 0.)/apron.WIDTH
            k = .38*t + .62*t*t*(3-2*t)
            h = max(-.012 + (outer+.012)*k, sample(x, y)+.016)
            verts.append((x, y, h))
        verts.append((x, y, outer-.10))

    stride = len(RINGS)+2
    for j, (_, _, cross) in enumerate(rows):
        for k in range(stride-1):
            a = j*stride+k
            b = ((j+1)%len(rows))*stride+k
            # Downstand under the toe shares its top edge with the ramp.
            if k in (0, 1, 3, 8, 10, 11):
                slot = 'Granite'
            elif k in (2, 9) or cross:
                slot = 'Border'
            else:
                slot = 'Setts'
            faces.extend(((a, a+1, b+1), (a, b+1, b)))
            slots.extend((slot, slot))
    return verts, faces, slots


def material(key):
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nodes, link = m.node_tree.nodes, m.node_tree.links.new
    shader = nodes['Principled BSDF']
    colour, normal, orm = [nodes.new('ShaderNodeTexImage') for _ in range(3)]
    for i, (node, channel) in enumerate(zip((colour, normal, orm), ('basecolor', 'normal', 'orm'))):
        path = GROUND/('setts_'+'cno'[i]+'.png') if key == 'Setts' else STONE/f'granite_{channel}.png'
        node.image = bpy.data.images.load(str(path), check_existing=True)
        node.image.colorspace_settings.name = 'Non-Color' if i else 'sRGB'
        node.location = (-900, 420-i*370)
    source = colour.outputs[0]
    if key == 'Border':
        tint = nodes.new('ShaderNodeVectorMath')
        tint.operation = 'MULTIPLY'
        tint.location = (-460, 420)
        tint.inputs[1].default_value = (.58, .55, .49)
        link(source, tint.inputs[0])
        source = tint.outputs[0]
    link(source, shader.inputs['Base Color'])
    turn = nodes.new('ShaderNodeNormalMap')
    turn.location = (-460, 50)
    link(normal.outputs[0], turn.inputs['Color'])
    link(turn.outputs[0], shader.inputs['Normal'])
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-460, -320)
    link(orm.outputs[0], split.inputs[0])
    link(split.outputs[1], shader.inputs['Roughness'])
    link(split.outputs[2], shader.inputs['Metallic'])
    return m


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    verts, faces, slots = surface(terrain())
    mesh = bpy.data.meshes.new('StadiumApron')
    mesh.from_pydata(verts, [], faces)
    assert not mesh.validate()
    mesh.update()
    bpy.context.collection.objects.link(bpy.data.objects.new(mesh.name, mesh))
    keys = list(apron.MATERIALS)
    for key in keys:
        mesh.materials.append(material(key))
    uv = mesh.uv_layers.new(name='Metric')
    for face, key in zip(mesh.polygons, slots):
        face.material_index = keys.index(key)
        wall = abs(face.normal.z) < .001
        assert wall or face.normal.z > math.cos(math.radians(35)), (face.index, face.normal)
        face.use_smooth = not wall
        for i in face.loop_indices:
            x, y, z = verts[mesh.loops[i].vertex_index]
            if wall:
                at = ((y*face.normal.x - x*face.normal.y)/.8, z/.8)
            elif key == 'Setts':
                at = (x/REPEAT[0], 1-y/REPEAT[1])
            else:
                at = (x/.8, y/.8)
            uv.data[i].uv = at
    mesh.update()
    mesh.calc_loop_triangles()
    rows = {key: [] for key in keys}
    for tri in mesh.loop_triangles:
        for i in tri.loops:
            v = mesh.vertices[mesh.loops[i].vertex_index].co
            u, t = uv.data[i].uv
            values = (*[q*100 for q in v], *mesh.corner_normals[i].vector, u, 1-t)
            rows[keys[tri.material_index]].extend(round(a, 6) for a in values)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Apron.blend'), compress=True)
    data = json.dumps(rows, separators=(',', ':'), allow_nan=False).encode()
    (HERE/'Apron.json.gz').write_bytes(gzip.compress(data, mtime=0))
    print('PORTO23 APRON', len(verts), 'vertices', {k: len(v)//24 for k, v in rows.items()})


if __name__ == '__main__':
    build()
