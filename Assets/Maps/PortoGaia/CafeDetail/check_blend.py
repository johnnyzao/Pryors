"""Reopen the editable source and check every triangle against the two host FBXs."""
import gzip
import json
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
import author

MODELS = {'Tavern': HERE.parent/'Porto27/SM_Porto27_Tavern.fbx',
          'CafeVilar': HERE.parents[2]/'Environments/CafeVilar/SM_CafeVilar.fbx'}
LIMITS = {
    # Conservative boxes around the open passage, moving sightline, fixed
    # adjacent doors, enamel plate, text and all original cafe furnishings.
    'Tavern': [
        (-539,-301,-200,740,0,290), (-859,-839,9,97,181,274),
        *((x-85,x+85,50,96,0,285) for x in (296,562,829)),
        (-869,28,125,984,0,203)],
    'CafeVilar': [(909,1171,-210,760,-5,300),(-314,314,-120,4,311,365),
                  (-1225,1225,52,1372,0,300)]
}


def tree(verts, triangles):
    return BVHTree.FromPolygons(verts,triangles,all_triangles=True,epsilon=.00008)


def validate(site, objects, host):
    """Treat the old single wall mesh as the root of a physical contact graph."""
    verts,tris,ids,parts = [],[],[],{}
    for obj in objects:
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert all(e.is_contiguous and e.is_manifold for e in bm.edges), obj.name
        assert bm.calc_volume(signed=True)>0
        tmp = bpy.data.meshes.new('Tangent check')
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.to_mesh(tmp)
        bm.free()
        tmp.calc_tangents()
        assert all(loop.tangent.length>.99 for loop in tmp.loops)
        bpy.data.meshes.remove(tmp)
        base = len(verts)
        verts.extend([v.co.copy() for v in mesh.vertices])
        adjacency = [set() for v in mesh.vertices]
        for edge in mesh.edges:
            u,v = edge.vertices
            adjacency[u].add(v)
            adjacency[v].add(u)
        groups = {}
        for j in range(len(adjacency)):
            if j in groups:
                continue
            key = len(parts)
            todo = [j]
            while todo:
                k = todo.pop()
                if k not in groups:
                    groups[k] = key
                    todo.extend(adjacency[k])
            parts[key] = (obj['assembly'],tuple(round(x*100,1) for x in verts[base+j]))
        for tri in mesh.loop_triangles:
            face = tuple(base+i for i in tri.vertices)
            tris.append(face)
            ids.append(groups[tri.vertices[0]])
            a,b,c = (verts[i] for i in face)
            assert (b-a).cross(c-a).length > 2.e-10
            xs,ys,zs = zip(*[(p.x*100,-p.y*100,p.z*100) for p in (a,b,c)])
            for l,r,f,g,d,h in LIMITS[site]:
                assert max(xs)<l or min(xs)>r or max(ys)<f or min(ys)>g or max(zs)<d or min(zs)>h, (parts[ids[-1]],(l,r,f,g,d,h))
    graph = {k:set() for k in parts}
    detail = tree(verts,tris)
    for i,j in detail.overlap(detail):
        if ids[i]!=ids[j]:
            graph[ids[i]].add(ids[j])
            graph[ids[j]].add(ids[i])
    fixed = {ids[i] for i,j in detail.overlap(host)}
    direct = len(fixed)
    todo = list(fixed)
    while todo:
        children = graph[todo.pop()] - fixed
        todo.extend(children)
        fixed.update(children)
    missing = [parts[k] for k in parts.keys()-fixed]
    # Check sightlines to the existing sign, from both sides of the street
    # and at the threshold. Only test faces in the same space as the lettering.
    if site=='CafeVilar':
        for x in (-5.5,0,5.5):
            for depth in (3,7,16):
                p = Vector((x,depth,1.64))
                for u in (-3.13,0,3.12):
                    for z in (3.16,3.39,3.62):
                        d = Vector((u,-.013,z))-p
                        assert detail.ray_cast(p,d.normalized(),d.length)[0] is None,(p,u,z)
    print(objects[0].users_collection[0].name, 'solids',len(parts),'direct',direct,'detached',len(missing),missing[:16])
    return missing


def check():
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'CafeDetail.blend'))
    assert all(i.filepath.startswith('//') and Path(bpy.path.abspath(i.filepath)).is_file()
               for i in bpy.data.images if i.source == 'FILE')
    data = json.loads(gzip.decompress((HERE/'CafeMeshes.json.gz').read_bytes()))
    manifest = json.loads((HERE/'manifest.json').read_bytes())['sites']
    missing = []
    for site,model in MODELS.items():
        bpy.ops.import_scene.fbx(filepath=str(model),use_image_search=False)
        parent = bpy.data.objects[model.stem]
        host = tree([parent.matrix_world @ q.co for q in parent.data.vertices],
                    [tuple(t.vertices) for t in parent.data.loop_triangles])
        for k in range(3):
            coll = bpy.data.collections[site+' LOD'+str(k)]
            objects = list(coll.objects)
            author.MATERIALS[site] = {
                name: bpy.data.materials['Pharmacy_'+name.lower() if path.startswith(author.PHARMACY_PATH)
                                        else path.removeprefix(author.MARKET_PATH.removesuffix('Market'))]
                for name,path in manifest[site]['materials'].items()}
            rows, counts, bounds = author.buffers(site,objects)
            assert counts == manifest[site]['assemblies'][k]
            assert rows == data[site][k],(site,k)
            missing += validate(site,objects,host)
    assert not missing, len(missing)
    print('CAFE PASS shared maps, source buffers, contacts, openings and sign rays')


if __name__ == '__main__':
    check()

