"""Blender 4.5 source. UE axes in cm, local +Y faces the Bolhao street."""
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
KIT = ROOT / 'Assets/Environments/CornerMarket/Architecture'
RECIPE = json.loads((KIT / 'manifest.json').read_bytes())
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import detail_markets
from architecture import bolhao, beira_rio

FITS = detail_markets.fits()
MATERIALS = '/Game/Pryors/Environments/Interiors/CornerMarket/M_CM_Architecture_Market'


def shared(key):
    """Reuse the retail VTD maps and their tint. Keep relative paths in the source."""
    src = RECIPE['materials']['Market'+key]
    mat = bpy.data.materials.new(key)
    mat.diffuse_color = (*src['color'], 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    shader.location = 200, 300
    nodes['Material Output'].location = 530, 300

    def tex(channel, y):
        node = nodes.new('ShaderNodeTexImage')
        node.location = -950, y
        path = (KIT / src[channel]).resolve()
        node.image = bpy.data.images.load(str(path), check_existing=True)
        if channel != 'base':
            node.image.colorspace_settings.name = 'Non-Color'
        return node.outputs[0]

    split = nodes.new('ShaderNodeSeparateColor')
    split.location = -470, 0
    link(tex('orm', 0), split.inputs[0])
    link(split.outputs[1], shader.inputs['Roughness'])
    link(split.outputs[2], shader.inputs['Metallic'])
    tint = nodes.new('ShaderNodeMixRGB')
    tint.location = -435, 365
    tint.blend_type = 'MULTIPLY'
    tint.inputs[0].default_value = 1
    tint.inputs[2].default_value = (*src['color'], 1)
    link(tex('base', 380), tint.inputs[1])
    link(tint.outputs[0], shader.inputs['Base Color'])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = -430, -315
    link(tex('normal', -330), normal.inputs['Color'])
    link(normal.outputs[0], shader.inputs['Normal'])
    return mat


class Batch:
    """Closed sweeps adapted from the two market workshops. One section per finish."""

    def __init__(self, site):
        self.site = site
        self.vertices, self.faces, self.keys, self.phases = [], [], [], []
        self.groups = {}
        self.phase = (0., 0.)

    def group(self, title, index):
        self.groups[title] = len(self.vertices)
        # Shift the shared wear between bays, continuously within each assembly.
        self.phase = (index*.61803399 % 1, index*.41421356 % 1)

    def loft(self, mat, rings, closed=False):
        loops = [[Vector((x, -y, z))*.01 for x, y, z in row] for row in rings]
        n, base = len(loops[0]), len(self.vertices)
        a, b, c = loops[0][:3]
        flip = (b-a).cross(c-a).dot(loops[1][0]-a) < 0
        for row in loops:
            self.vertices.extend(row[::-1] if flip else row)
        end = len(self.vertices)
        first = len(self.faces)
        if not closed:
            self.faces += [tuple(reversed(range(base, base+n))), tuple(range(end-n, end))]
        for start in range(base, end if closed else end-n, n):
            for i in range(n):
                u, v = start+i, start+(i+1) % n
                step = n if start+n < end else base-start
                self.faces.append((u, v, v+step, u+step))
        count = len(self.faces)-first
        self.keys.extend([mat]*count)
        self.phases.extend([self.phase]*count)

    def box(self, mat, x, y, z, w, d, h, bevel=0):
        """Centred block, optional chamfer on the top edge."""
        def corners(k, inset):
            return [(x+u*(w/2-inset), y+v*(d/2-inset), k)
                    for u, v in ((-1,-1), (1,-1), (1,1), (-1,1))]
        assert min(w, d, h) > 2*bevel
        rings = [corners(z-h/2, 0), corners(z+h/2-bevel, 0)]
        if bevel:
            rings.append(corners(z+h/2, bevel))
        self.loft(mat, rings)

    def bar(self, mat, a, b, r, n=6):
        a, b = Vector(a), Vector(b)
        axis = (b-a).normalized()
        u = axis.orthogonal().normalized()*r
        v = axis.cross(u)
        ring = [u*math.cos(math.tau*j/n) + v*math.sin(math.tau*j/n) for j in range(n)]
        self.loft(mat, [[p+q for q in ring] for p in (a, b)])

    def band(self, mat, y, depth, edges, closed=False):
        """Sweep paired inner/outer XZ points. Used for the castings and valance."""
        self.loft(mat, [[(x, y+offset, z) for offset, pair in ((-depth/2, (a,b)), (depth/2, (b,a)))
                         for x, z in pair] for a, b in edges], closed)

    def arch(self, mat, x, y, z, r, width, depth, start, end, count):
        def pair(theta):
            return [(x+span*math.cos(theta), z+span*math.sin(theta)) for span in (r, r+width)]
        closed = math.isclose(end-start, math.tau)
        self.band(mat, y, depth, [pair(start+(end-start)*i/count)
                                 for i in range(count if closed else count+1)], closed)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.vertices, [], self.faces)
        me.update()
        assert not me.validate(verbose=True), name
        obj = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(obj)
        bounds = [*self.groups.values(), len(me.vertices)]
        for i, title in enumerate(self.groups):
            group = obj.vertex_groups.new(name=title)
            group.add(list(range(bounds[i], bounds[i+1])), 1., 'REPLACE')
        slots = list(dict.fromkeys(self.keys))
        for key in slots:
            me.materials.append(bpy.data.materials.get(key) or shared(key))
        uv = me.uv_layers.new(name='Surface')
        scale = Vector(FITS[self.site]['scale'])
        for face, key, phase in zip(me.polygons, self.keys, self.phases):
            face.material_index = slots.index(key)
            # Project on the final, nonuniformly scaled face in metre space.
            n = Vector([a/b for a, b in zip(face.normal, scale)]).normalized()
            u = Vector((1, 0, 0)) if abs(n.z) > .99999 else Vector((-n.y, n.x, 0)).normalized()
            v = n.cross(u)
            density = 100 / RECIPE['projection_cm']['Market'+key]
            for i, j in zip(face.loop_indices, face.vertices):
                p = self.vertices[j] * scale * density
                uv.data[i].uv = (u.dot(p)+phase[0], v.dot(p)+phase[1])
        return obj


def export(batch, name, exterior):
    obj = batch.mesh(name)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.view_layer.update()
    bpy.ops.export_scene.fbx(filepath=str(HERE / (name+'.fbx')), use_selection=True,
                             object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
                             apply_unit_scale=True, bake_anim=False, mesh_smooth_type='FACE',
                             use_triangles=True, path_mode='STRIP')
    axes = list(zip(*[(100*x, -100*y, 100*z) for x, y, z in batch.vertices]))
    record = dict(site=batch.site, exterior=exterior, cull_cm=14500 if exterior else 6500,
                  bounds_cm=[[round(f(axis), 3) for axis in axes] for f in (min, max)],
                  slots=[m.name for m in obj.data.materials], triangles=len(obj.data.loop_triangles),
                  assemblies=list(batch.groups))
    print(name, record['triangles'], record['bounds_cm'])
    return record


def build():
    if FITS[10]['scale']==[2.24,2.14,1.72]:
        # Rebuild the separately packaged larger hall trim, preserving the original profile.
        import runpy
        runpy.run_path(str(HERE/'Large/author_large.py'),run_name='__main__')
        return
    data = dict(scales={str(i): fit['scale'] for i, fit in FITS.items()}, meshes={})
    for site, stem, generate in ((10, 'Bolhao', bolhao), (18, 'BeiraRio', beira_rio)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version = 0
        outside, inside = Batch(site), Batch(site)
        generate(outside, inside)
        for group, part in ((outside, 'Fronts'), (inside, 'Trading')):
            name = 'SM_'+stem+part
            data['meshes'][name] = export(group, name, group is outside)
        # No packed duplicates. Images stay in the shared project folders.
        for image in bpy.data.images:
            if image.source == 'FILE':
                image.filepath = '//' + Path(os.path.relpath(image.filepath, HERE)).as_posix()
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE / (stem+'Detail.blend')),
                                   compress=True, relative_remap=False)
    keys = sorted({k for mesh in data['meshes'].values() for k in mesh['slots']})
    data['materials'] = {key: MATERIALS+key for key in keys}
    data['projection_cm'] = {key: RECIPE['projection_cm']['Market'+key] for key in keys}
    (HERE / 'markets.json').write_text(json.dumps(data, indent=2)+'\n', encoding='utf8')


if __name__ == '__main__':
    build()
