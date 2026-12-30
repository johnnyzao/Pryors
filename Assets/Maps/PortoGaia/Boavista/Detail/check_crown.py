"""Reopen Crown.blend in Blender and compare all exchange levels to the real host."""
from pathlib import Path
import json

import bpy
from mathutils.bvhtree import BVHTree


def tree(mesh):
    return BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                [p.vertices[:] for p in mesh.polygons])


def check(rows,lod,cast,stone,rim):
    """Union welded vertices and contacting shells, then test every root."""
    polys, vertices, parent = [], {}, {}

    def root(k):
        while parent[k]!=k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    def join(a,b):
        parent.setdefault(a,a)
        parent.setdefault(b,b)
        i,j = root(a),root(b)
        if i!=j:
            parent[max(i,j)] = min(i,j)

    for i in range(0,len(rows),3):
        points = [tuple(row[:3]) for row in rows[i:i+3]]
        poly = [vertices.setdefault(p,len(vertices)) for p in points]
        join(poly[0],poly[1])
        join(poly[0],poly[2])
        polys.append(poly)
    initial = len({root(p) for p in parent})
    pts = [(x/100,-y/100,z/100) for x,y,z in vertices]
    mesh = BVHTree.FromPolygons(pts,polys,all_triangles=True)
    for i,j in mesh.overlap(mesh):
        join(polys[i][0],polys[j][0])
    contacts = {root(polys[j][0]) for _,j in cast.overlap(mesh)}
    disconnected = {root(p) for p in parent}-contacts
    stone_hits, rim_hits = stone.overlap(mesh), rim.overlap(mesh)
    print(lod,initial,'parts',len(contacts),'root groups',len(disconnected),'detached',
          len(stone_hits),'stone',len(rim_hits),'rim')
    assert not disconnected, [pts[p] for p in sorted(disconnected)]
    assert not stone_hits and not rim_hits


def main():
    src = Path(bpy.data.filepath)
    assert src.name=='Crown.blend'
    data = json.loads(src.with_suffix('.json').read_bytes())
    # Compare every vertex in loop order so the photographed close mesh must
    # actually be the mesh included in the editor exchange.
    packed = []
    objects = list(bpy.context.scene.objects)
    for obj in objects:
        mesh = obj.data
        print(obj.name,len(mesh.loop_triangles))
        assert len(mesh.materials)==1 and mesh.materials[0].name=='Cast'
        packed.extend(tuple(round(v,5) for v in (x*100,-y*100,z*100))
                      for tri in mesh.loop_triangles for x,y,z in
                      (mesh.vertices[j].co for j in tri.vertices))
    def faces(points):
        return sorted(tuple(points[i:i+3]) for i in range(0,len(points),3))
    assert faces(packed)==faces([tuple(row[:3]) for row in data[0]['Cast']])
    with bpy.data.libraries.load(str(src.parent.parent/'BoavistaCentral.blend'),link=False) as (_,library):
        library.objects = ['patina','stone','bronze']
    host = [tree(o.data) for o in library.objects]
    for i,level in enumerate(data):
        check(level['Cast'],i,*host)
    print('CROWN CONTACT PASS')


if __name__ == '__main__':
    main()
