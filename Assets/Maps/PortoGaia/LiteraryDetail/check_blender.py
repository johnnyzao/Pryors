"""Reopen the authored geometry against both untouched source buildings in Blender."""
import bpy
import bmesh
import collections
import gzip
import json
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_tri_tri_2d

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE))
import detail_literary as detail
from build import buffers


def host_mesh(name):
    number, mesh = detail.SITES[name]
    file = 'Porto11.blend' if number == 11 else 'Chapel.blend'
    src = ROOT/f'Assets/Environments/Porto{number}'/file
    with bpy.data.libraries.load(str(src)) as (names, data):
        assert mesh in names.objects
        data.objects = [mesh]
    return data.objects[0]


def shared_plane(a,b):
    p,q,r = a
    axis = (q-p).cross(r-p).normalized()
    if any(abs(axis.dot(x-p))>.000013 for x in b):
        return False
    i = max(range(3),key=lambda j: abs(axis[j]))
    def inset(tri):
        centre = sum(tri,Vector())/3
        points = [v.lerp(centre,.0005) for v in tri]
        return [Vector((v[(i+1)%3],v[(i+2)%3])) for v in points]
    return intersect_tri_tri_2d(*inset(a), *inset(b))


def check(obj, original, host, cobalt):
    mesh = obj.data
    mesh.calc_tangents()
    assert all(v.tangent.length > .98 for v in mesh.loops)
    assert all(p.area > 1e-8 for p in mesh.polygons)
    assert all(not i.is_missing for i in mesh.materials)
    # A face-connected component corresponds to one closed profile. Check
    # positive volume and that every profile connects back to the original.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_contiguous for e in bm.edges)
    vertices = [v.co.copy() for v in bm.verts]
    pieces, tree, bounds, groups, triangles = [], [], [], [], []
    for face in bm.faces:
        if face.tag:
            continue
        queue = [face]
        face.tag = True
        part = []
        while queue:
            f = queue.pop()
            part.append([v.index for v in f.verts])
            for e in f.edges:
                for other in e.link_faces:
                    if not other.tag:
                        queue.append(other)
                        other.tag = True
        ids = sorted(set(k for row in part for k in row))
        lut = {k:i for i,k in enumerate(ids)}
        pts = [vertices[k] for k in ids]
        faces = [[lut[k] for k in row] for row in part]
        centre = sum(pts,Vector())/len(pts)
        volume = sum((pts[a]-centre).dot((pts[b]-centre).cross(pts[c]-centre))
                     for a,b,c in faces)/6
        assert volume > 1e-9, (obj.name, centre, volume)
        coords = list(zip(*pts))
        bounds.append([(min(s),max(s)) for s in coords])
        pieces.append(centre)
        triangles.append([[pts[k] for k in row] for row in faces])
        tree.append(BVHTree.FromPolygons(pts,faces,all_triangles=True,epsilon=.00005))
        group = mesh.vertices[ids[0]].groups[0].group
        groups.append(obj.vertex_groups[group].name)
    bm.free()
    links = collections.defaultdict(set)
    painted = collections.Counter()
    overlap = collections.Counter()
    direct = set()
    for i, t in enumerate(tree):
        hits = host.overlap(t)
        if hits:
            direct.add(i)
        for a,b in hits:
            if shared_plane(triangles[i][b], original[a]):
                overlap[groups[i]+' / host'] += 1
        if cobalt is not None and cobalt.overlap(t):
            painted[groups[i]] += 1
        for j in range(i):
            if any(a[1]+.0001<b[0] or b[1]+.0001<a[0] for a,b in zip(bounds[i],bounds[j])):
                continue
            hits = tree[j].overlap(t)
            if hits:
                links[i].add(j)
                links[j].add(i)
                for a,b in hits:
                    if shared_plane(triangles[i][b],triangles[j][a]):
                        overlap[groups[i]+' / '+groups[j]] += 1
    reached = direct.copy()
    queue = list(direct)
    while queue:
        for i in links[queue.pop()]-reached:
            reached.add(i)
            queue.append(i)
    floating = [(groups[i],tuple(round(x*100,1) for x in p)) for i,p in enumerate(pieces)
                if i not in reached]
    print(obj.name,'pieces',len(tree),'direct contacts',len(direct),'tile intersections',painted,
          'detached',len(floating),floating[:14],flush=True)
    if overlap:
        print('Overlapping planes', overlap,flush=True)
    return dict(pieces=len(tree), touching_source=len(direct), detached=len(floating),
                overlapping_planes=sum(overlap.values()),
                cobalt_intersections=sum(painted.values()))


def main():
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'Literary.blend'))
    data = json.loads(gzip.decompress((HERE/'Literary.json.gz').read_bytes()))
    result = {}
    for image in bpy.data.images:
        if image.source=='FILE':
            assert image.packed_file or Path(bpy.path.abspath(image.filepath)).is_file(), image.filepath
    for name in detail.SITES:
        result[name] = []
        building = host_mesh(name)
        src = building.data
        # Both FBX sources invert the game Y axis in the original .blend.
        pts = [(v.co.x,-v.co.y,v.co.z) for v in src.vertices]
        faces = [list(p.vertices) for p in src.loop_triangles]
        original = [[Vector(pts[i]) for i in row] for row in faces]
        host = BVHTree.FromPolygons(pts,faces,epsilon=.00005)
        tiles = [list(p.vertices) for p in src.polygons if src.materials[p.material_index].name=='Cobalt']
        assert bool(tiles)==(name=='Chapel')
        cobalt = BVHTree.FromPolygons(pts,tiles) if tiles else None
        for lod,level in enumerate(data[name]):
            obj = bpy.data.objects[f'SM_Literary{name}_LOD{lod}']
            assert buffers(obj)==level, obj.name
            result[name].append(check(obj,original,host,cobalt))
    assert not any(item['detached'] or item['cobalt_intersections'] or item['overlapping_planes']
                   for group in result.values() for item in group), result
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
