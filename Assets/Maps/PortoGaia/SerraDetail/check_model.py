"""Blender background round-trip and physical contacts for the playable shell."""
from pathlib import Path
import math
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import build
import detail_serra as editor
import serra_shell


def geometry(lod):
    church = bpy.data.objects[f'Pilar_L{lod}']
    body = church.data
    body.calc_loop_triangles()
    vertices = [v.co*church.scale for v in body.vertices]
    faces = [tuple(t.vertices) for t in body.loop_triangles]
    assert abs(max(x[1] for x in vertices)-1339) < .02
    offset = len(vertices)
    vertices += [(x, y, z) for z in (-690, 0) for x, y in
                 ((-2080,-1204), (2080,-1204), (2080,1340), (-2080,1340))]
    for a,b,c,d in ((0,1,2,3), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)):
        faces += [(a+offset, b+offset, c+offset), (a+offset, c+offset, d+offset)]
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True, epsilon=.02)


def check_cornice(lod):
    """Detect coincident vertical faces on the front and returns of the string course."""
    mesh = bpy.data.objects[f'Cloister_L{lod}'].data
    planes = {}
    overlaps = []
    for poly in mesh.polygons:
        points = [mesh.vertices[v].co for v in poly.vertices]
        low = max(321, min(p.z for p in points))
        high = min(341, max(p.z for p in points))
        if high <= low:
            continue
        for axis in (0, 1):
            if abs(poly.normal[axis]) < .999999:
                continue
            plane = axis, round(points[0][axis], 3)
            left, right = min(p[1-axis] for p in points), max(p[1-axis] for p in points)
            for a, b, c, d, i in planes.setdefault(plane, []):
                if min(right,b) > max(left,a)+.001 and min(high,d) > max(low,c)+.001:
                    overlaps.append((plane, i, poly.index))
            planes[plane].append((left, right, low, high, poly.index))
    print('LOD', lod, 'coincident wing cornice faces', len(overlaps), overlaps[:12])
    assert not overlaps, (lod, overlaps)


def inspect(lod, payload):
    check_cornice(lod)
    gallery=bpy.data.objects[f'Gallery_L{lod}'].data
    for sign,edge in ((-1,1019),(1,1031)):
        spans=[]
        for poly in gallery.polygons:
            pts=[gallery.vertices[i].co for i in poly.vertices]
            if poly.normal.z>-.999 or not 295.999<=pts[0].z<=298.001:
                continue
            if min(p.x for p in pts)<967<max(p.x for p in pts) and sign*pts[0].y>0:
                spans.append((min(sign*p.y for p in pts),max(sign*p.y for p in pts),pts[0].z))
        assert sorted(spans)==[(806,845,296),(844,edge-18,298),(edge-19,edge+20,296)],spans
    roof=bpy.data.objects[f'InnerRoof_L{lod}'].data
    for poly in roof.polygons:
        if poly.normal.z>.999:
            assert min(roof.vertices[i].co.z for i in poly.vertices)>324.1,poly.index
    host = geometry(lod)
    points, faces, labels = [], [], []
    opened={key:[] for key in serra_shell.SLOTS}
    for obj in bpy.data.collections[f'Pilar_L{lod}'].objects:
        assert not obj.data.validate()
        obj.data.calc_loop_triangles()
        build.buffers(obj,opened)
        if obj.name==f'Pilar_L{lod}':
            for key in serra_shell.SLOTS[:5]:
                row=opened[key]
                row[7::8]=[round(1-v,5) for v in row[7::8]]
            continue
        start=len(points)
        points.extend(v.co*obj.scale for v in obj.data.vertices)
        for t in obj.data.loop_triangles:
            labels.append(obj.name)
            faces.append(tuple(i+start for i in t.vertices))
    expected=serra_shell.data()['levels'][lod]
    assert opened==expected,[k for k in opened if opened[k]!=expected[k]]
    for key, levels in payload.items():
        group = bpy.data.collections[f'{key}_L{lod}']
        level = {k: [] for k in editor.SURFACES}
        for obj in group.objects:
            assert abs(obj.scale.z-(editor.SCALE if key == 'Orders' else 1)) < .0001
            assert not obj.data.validate()
            obj.data.calc_loop_triangles()
            build.buffers(obj, level)
            start = len(points)
            points += [v.co*obj.scale for v in obj.data.vertices]
            for t in obj.data.loop_triangles:
                labels.append(obj.name)
                faces.append(tuple(i+start for i in t.vertices))
        assert level == levels[lod], (key, lod, 'Blender and exported buffers disagree')
    # Join contiguous triangles, then unite touching components with the original
    # church or deck. Floating groups can survive a triangle-count check.
    parents = list(range(len(faces)+1))
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i
    def connect(i, j):
        parents[root(i)] = root(j)
    index = {}
    seen = set()
    for i, face in enumerate(faces):
        signature = tuple(sorted(tuple(points[j]) for j in face))
        assert signature not in seen, (labels[i], signature)
        seen.add(signature)
        for j in face:
            connect(i, index.setdefault(j, i))
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True, epsilon=.02)
    for i, j in tree.overlap(tree):
        connect(i, j)
    for i, _ in tree.overlap(host):
        connect(i, len(faces))
    loose = {}
    for i, face in enumerate(faces):
        if root(i) != root(len(faces)):
            loose.setdefault(root(i), (labels[i], tuple(round(k, 2) for k in points[face[0]])))
    print('LOD', lod, 'triangles', len(faces), 'unattached', len(loose), list(loose.values())[:20])
    return len(loose)


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'SerraDetail.blend'))
    maps = [image for image in bpy.data.images if image.source == 'FILE']
    if '--pack' in sys.argv:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'SerraDetail.blend'),compress=True)
    assert len(maps)>=6 and all(im.packed_file and min(im.size)>0 for im in maps)
    payload = editor._payload()
    assert sum(inspect(i, payload) for i in range(3)) == 0
    print('Serra detail source and contacts passed')
