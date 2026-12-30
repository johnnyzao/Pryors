"""Rebuild GuindaisDetail.blend and the three explicit Geometry Script LODs in Blender 4.5."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import runpy

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[2]
DOCK = ASSETS/'Shared/Materials/Dock07'
HOST = {'Line': ASSETS/'Environments/Guindais/SM_GuindaisLine.fbx',
        'Wall': HERE.parent/'GuindaisWall/SM_GuindaisWall.fbx'}
Fittings = runpy.run_path(str(HERE/'model.py'))['Fittings']
SETS = {'Iron':'lamp', 'Steel':'steel', 'Granite':'stone'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def surface(slot, family):
    mat = bpy.data.materials.new(slot)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    shader = nodes['Principled BSDF']
    maps = []
    for i,channel in enumerate(('basecolor','normal','orm')):
        node = nodes.new('ShaderNodeTexImage')
        node.location = (-1050, 330-350*i)
        node.image = bpy.data.images.load(str(DOCK/family/f'{family}_{channel}.png'))
        if i:
            node.image.colorspace_settings.name = 'Non-Color'
        maps.append(node.outputs[0])
    normal = nodes.new('ShaderNodeNormalMap')
    normal.location = (-370, 0)
    link(maps[1], normal.inputs['Color'])
    link(normal.outputs[0], shader.inputs['Normal'])
    split = nodes.new('ShaderNodeSeparateColor')
    split.location = (-740, -380)
    link(maps[2], split.inputs[0])
    colour, rough = maps[0], split.outputs[1]
    if slot == 'Iron':
        # Reproduce the neutral conversion in porto_bridge_materials.py.
        grey = nodes.new('ShaderNodeRGBToBW')
        grey.location = (-740, 330)
        link(colour, grey.inputs[0])
        def remap(source, y, factor, bias):
            adjust = nodes.new('ShaderNodeMath')
            adjust.operation = 'MULTIPLY_ADD'
            adjust.location = (-390,y)
            link(source,adjust.inputs[0])
            adjust.inputs[1].default_value = factor
            adjust.inputs[2].default_value = bias
            return adjust.outputs[0]
        colour = remap(grey.outputs[0],320,2.15,.025)
        rough = remap(rough,-350,.68,.36)
    link(colour,shader.inputs['Base Color'])
    link(rough,shader.inputs['Roughness'])
    link(split.outputs[2],shader.inputs['Metallic'])
    return mat


def source(path):
    bpy.ops.import_scene.fbx(filepath=str(path),use_image_search=False, use_custom_normals=False)
    obj, = bpy.context.selected_objects
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    tree = BVHTree.FromPolygons(pts,[list(p.vertices) for p in obj.data.polygons])
    bpy.data.objects.remove(obj,do_unlink=True)
    return tree, pts


def contacts(part, host):
    """Every loose solid must touch the actual host or a chain supported by it."""
    trees, names, bounds = [], [], []
    stops = part.parts[1:]+[('',len(part.vertices),len(part.faces))]
    for (name,v,f),(_,end,stop) in zip(part.parts,stops):
        pts = part.vertices[v:end]
        poly = [[j-v for j in q] for q in part.faces[f:stop]]
        trees.append(BVHTree.FromPolygons(pts,poly,epsilon=.00008))
        names.append(name)
        bounds.append([[round(fn(q),6) for q in zip(*pts)] for fn in (min,max)])
    supports = {i for i,t in enumerate(trees) if t.overlap(host)}
    first = len(supports)
    pending = set(range(len(names)))-supports
    while pending:
        found = {i for i in pending if any(trees[i].overlap(trees[j]) for j in supports)}
        if not found:
            raise ValueError(('Unsupported geometry', part.lod,
                              [(names[i],bounds[i]) for i in sorted(pending)[:12]]))
        supports = found
        pending -= found
    return dict(solids=len(names), direct_contacts=first, unsupported=0,
                pieces=dict(Counter(names)))


def mesh_data(key, part, mats, collection):
    name = f'SM_GuindaisDetail{key}_L{part.lod}'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(part.vertices,[],part.faces)
    assert not mesh.validate(), name
    obj = bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    # Keep both hosts apart on the work surface. Export is always pivot-local.
    if key == 'Wall':
        obj.location = (11,10,0)
    ends = part.parts[1:]+[('',len(part.vertices),len(part.faces))]
    for (label,v,_),(_,end,_) in zip(part.parts,ends):
        group = obj.vertex_groups.get(label) or obj.vertex_groups.new(name=label)
        group.add(list(range(v,end)),1.,'REPLACE')
    slots = [slot for slot in SETS if slot in part.slots]
    for slot in slots:
        mesh.materials.append(mats[slot])
    for face,slot in zip(mesh.polygons,part.slots):
        face.material_index = slots.index(slot)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_contiguous for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name='Metric')
    for face in mesh.polygons:
        n = face.normal
        t = Vector((-n.y,n.x,0)).normalized() if abs(n.z)<.999 else Vector((1,0,0))
        b = n.cross(t).normalized()
        t = b.cross(n)
        size = .8 if slots[face.material_index]=='Granite' else 1.
        for j in face.loop_indices:
            p = mesh.vertices[mesh.loops[j].vertex_index].co
            uv.data[j].uv = p.dot(t)/size,p.dot(b)/size
    return mesh


def export(mesh):
    mesh.calc_loop_triangles()
    rows = {m.name:[] for m in mesh.materials}
    uv = mesh.uv_layers.active.data
    for tri in mesh.loop_triangles:
        assert tri.area>1e-7
        out = rows[mesh.materials[tri.material_index].name]
        for j in tri.loops:
            x,y,z = mesh.vertices[mesh.loops[j].vertex_index].co
            a,b,c = mesh.corner_normals[j].vector
            u,v = uv[j].uv
            # Mirroring Y already changes the winding for Unreal.
            out.extend(round(q,6) for q in (100*x,-100*y,100*z,a,-b,c,u,1-v))
    return rows


def main():
    report = dict(blender=bpy.app.version_string,hosts={},meshes={})
    trees = {}
    for key,path in HOST.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        trees[key],pts = source(path)
        report['hosts'][key] = dict(sha256=digest(path),file=path.relative_to(ASSETS).as_posix())
        assert max(p.x for p in pts) > (26 if key=='Line' else 12)
    # A conservative height floor in the 25% grade frame. Axles can move
    # laterally but keep this exact clearance from the service run.
    envelope = {}
    for path in sorted((HOST['Line'].parent/'Cabin').glob('SM_Guindais*.fbx')):
        _,pts = source(path)
        envelope[path.stem] = dict(sha256=digest(path),
                                  min_grade=round(min(z-.25*x for x,_,z in pts),6),
                                  bounds=[[round(fn(p),6) for p in zip(*[(x,-y,z) for x,y,z in pts])]
                                          for fn in (min,max)])
    assert len(envelope)==7
    report['car'] = envelope
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.scene.unit_settings.system = 'METRIC'
    materials = {s:surface(s,f) for s,f in SETS.items()}
    models = defaultdict(list)
    for lod in range(3):
        coll = bpy.data.collections.new(f'Guindais fittings LOD{lod}')
        bpy.context.scene.collection.children.link(coll)
        coll.hide_viewport = coll.hide_render = lod>0
        for key in HOST:
            part = Fittings(lod)
            getattr(part,key.lower())()
            stats = contacts(part,trees[key])
            mesh = mesh_data(key,part,materials,coll)
            models[key].append(export(mesh))
            stats['triangles'] = len(mesh.loop_triangles)
            stats['bounds_m'] = [[round(fn(axis),6) for axis in zip(*[(x,-y,z) for x,y,z in part.vertices])]
                                 for fn in (min,max)]
            report['meshes'].setdefault(key,[]).append(stats)
            print(key,lod,stats)
    payload = HERE/'GuindaisDetail.json.gz'
    payload.write_bytes(gzip.compress(json.dumps(models,separators=(',',':'),allow_nan=False).encode(),mtime=0))
    report['payload_sha256'] = digest(payload)
    blend = HERE/'GuindaisDetail.blend'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    assert len([img for img in bpy.data.images if img.packed_file])==9
    for key,levels in models.items():
        for i,rows in enumerate(levels):
            assert export(bpy.data.meshes[f'SM_GuindaisDetail{key}_L{i}'])==rows
    (HERE/'manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('GUINDAIS SOURCE REOPEN PASS')


if __name__ == '__main__':
    main()
