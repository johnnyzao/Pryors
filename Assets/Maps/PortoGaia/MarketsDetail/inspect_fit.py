"""Reopen the authored Blender sources and FBX exports against the unchanged market shells."""
import ast
from collections import defaultdict
import json
from pathlib import Path
import math
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUTPUT = ROOT / 'output/porto-marketsdetail-team29'
OUTPUT.mkdir(exist_ok=True, parents=True)
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
import detail_markets as installer

DATA = installer._spec()
SHELLS = {10: 'Bolhao/Bolhao.blend', 18: 'Porto18/BeiraRio.blend'}
if 'hall' in DATA:
    SHELLS[10]=str(installer.SOURCE/'BolhaoLarge.blend')


def routes(site):
    """Use the route data of the live installers without importing Unreal."""
    if site == 10:
        path = ROOT/'Tools/porto10.py'
        node, = [f for f in ast.parse(path.read_bytes()).body
                 if isinstance(f, ast.FunctionDef) and f.name == 'routes']
        ns = {}
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), ns)
        return list(ns['routes']())
    path = HERE.parent / 'Districts/access.py'
    walk, = [n for n in ast.parse(path.read_bytes()).body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'WALKS']
    return next(ast.literal_eval(value) for key, value in zip(walk.value.keys, walk.value.values)
                if key.value == 18)


def check_paths(site, triangles):
    """Intersect conservative 84 x 84 x 192 cm sweep boxes with the actual triangle bounds."""
    tri = triangles * np.array([100, -100, 100]) * DATA['scales'][str(site)]
    low, high = tri.min(axis=1), tri.max(axis=1)
    count = 0
    walks = routes(site)
    if site == 18:
        # Four return approaches to the existing counters, plus both service alleys.
        walks += [[(x,side*230,0), (x,side*300,0)] for x in (-1000,1000) for side in (-1,1)]
        walks += [[(s*280,510,0), (s*1570,510,0)] for s in (-1,1)]
    for route in walks:
        points = np.array(route)*DATA['scales'][str(site)]
        for a,b in zip(points, points[1:]):
            # A broad phase over the complete run, then steps along sloped paths.
            lo = np.minimum(a,b)+[-42,-42,0]
            hi = np.maximum(a,b)+[42,42,210]
            subset = ((high >= lo) & (low <= hi)).all(axis=1)
            lower, upper = low[subset], high[subset]
            n = math.ceil(math.dist(a,b)/10)
            count += n
            if len(lower) == 0:
                continue
            for i in range(n):
                u, v = a+(b-a)*i/n, a+(b-a)*(i+1)/n
                lo = np.minimum(u,v)+[-42,-42,0]
                hi = np.maximum(u,v)+[42,42,210]
                assert not ((upper >= lo) & (lower <= hi)).all(axis=1).any(), (site, route, u)
    return dict(routes=len(walks), segments=count)


def load_base(site):
    path = HERE.parent / SHELLS[site]
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [name for name in src.objects if name.startswith('SM_')]
    shell, = dst.objects
    bpy.context.collection.objects.link(shell)
    return shell


def surface(obj):
    me = obj.data
    return BVHTree.FromPolygons([v.co for v in me.vertices], [p.vertices[:] for p in me.polygons],
                                epsilon=.00035)


def connected(obj, shell, site):
    """Each manufactured part must meet the real shell, a measured produce bin or another fitted part."""
    me = obj.data
    roots = list(range(len(me.vertices)+1))
    host = len(roots)-1

    def find(i):
        while i != roots[i]:
            roots[i] = roots[roots[i]]
            i = roots[i]
        return i

    def join(i,j):
        roots[find(i)] = find(j)

    for edge in me.edges:
        join(*edge.vertices)
    solids = len({find(i) for i in range(host)})
    tree = surface(obj)
    clashes = set()
    for i,j in tree.overlap(tree):
        if i < j:
            a,b = me.polygons[i].vertices[0], me.polygons[j].vertices[0]
            join(a,b)
            a,b = me.vertices[a].groups[0].group, me.vertices[b].groups[0].group
            if a != b:
                clashes.add(tuple(sorted((obj.vertex_groups[a].name, obj.vertex_groups[b].name))))
    if clashes:
        print(obj.name,'overlapping assemblies',sorted(clashes))
    for i,_ in tree.overlap(shell):
        join(me.polygons[i].vertices[0], host)
    if site == 18:
        # The wooden bins are HISM placements, not baked into the shell.
        rows = json.loads((HERE.parent/'Porto18/placements.json').read_bytes())
        bins = [r[1:3] for r in rows if r[0].endswith('/SM_MarketFruit')]
        assert len(bins) == 12
        for vert in me.vertices:
            x,y,z = vert.co
            if .03 < z < .81 and any(abs(100*x-a) <= 100.1 and abs(-100*y-b) <= 40.1 for a,b in bins):
                join(vert.index,host)
    detached = defaultdict(list)
    for v in me.vertices:
        if find(v.index) != find(host):
            detached[find(v.index)].append(v.co[:])
    if detached:
        print(obj.name, 'unanchored groups', len(detached))
        for values in list(detached.values())[:10]:
            print('centre', np.round(np.mean(values,axis=0)*[100,-100,100],2))
    return dict(solids=solids, detached=len(detached), overlapping_assemblies=len(clashes))


def inspect(name, spec, obj):
    me = obj.data
    assert len(me.loop_triangles) == spec['triangles'], name
    assert [m.name for m in me.materials] == spec['slots'], (name, list(me.materials))
    assert len(me.uv_layers) == 1
    bm = bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), name
    bm.free()
    coords = np.array([obj.matrix_world @ v.co for v in me.vertices])
    local = coords * [100,-100,100]
    assert np.allclose([local.min(axis=0),local.max(axis=0)], spec['bounds_cm'], atol=.005)
    tri = coords[np.array([f.vertices[:] for f in me.loop_triangles])]
    assert np.isfinite(tri).all()
    scale = DATA['scales'][str(spec['site'])]
    a,b,c = (tri*scale).transpose(1,0,2)
    area = np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    assert area.min() > 1e-7, (name, area.min())
    layer = me.uv_layers.active
    uv = np.array([loop.uv[:] for loop in layer.data])
    a,b,c = uv[np.array([f.loops[:] for f in me.loop_triangles])].transpose(1,0,2)
    tile = np.array([DATA['projection_cm'][spec['slots'][f.material_index]]/100
                     for f in me.loop_triangles])
    density = np.abs(np.linalg.det(np.stack([b-a,c-a],axis=1))) * .5 * tile**2 / area
    assert np.allclose(density, 1, atol=.01), (name, density.min(),density.max())
    return tri, dict(triangles=len(tri), min_area_cm2=round(float(area.min())*1e4,3),
                     max_uv_area_error=round(float(abs(density-1).max()),6))


def verify():
    report = {}
    for site, stem in ((10,'Bolhao'), (18,'BeiraRio')):
        large=site==10 and 'hall' in DATA
        directory=installer.SOURCE if large else HERE
        filename=stem+('LargeDetail.blend' if large else 'Detail.blend')
        bpy.ops.wm.open_mainfile(filepath=str(directory/filename))
        shells = {n:s for n,s in DATA['meshes'].items() if s['site']==site}
        assert set(bpy.data.objects.keys()) == set(shells)
        for img in bpy.data.images:
            if img.source == 'FILE':
                assert img.filepath.startswith('//') and Path(bpy.path.abspath(img.filepath)).is_file()
        src = {}
        for name, spec in shells.items():
            obj = bpy.data.objects[name]
            assert obj.vertex_groups.keys() == spec['assemblies']
            inspect(name, spec, obj)
            src[name] = np.array([v.co[:] for v in obj.data.vertices])
        shell = surface(load_base(site))
        status = {}
        for name in shells:
            status[name] = connected(bpy.data.objects[name], shell, site)
        imported = []
        for name, spec in shells.items():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.fbx(filepath=str(directory/(name+'.fbx')), use_image_search=False)
            obj, = bpy.data.objects
            assert obj.name == name
            tri, summary = inspect(name, spec, obj)
            assert np.allclose(src[name], [obj.matrix_world @ v.co for v in obj.data.vertices],
                               atol=1e-5), name
            imported.append(tri)
            status[name].update(summary)
        report[stem] = dict(meshes=status, clearance=check_paths(site, np.concatenate(imported)))
    print(json.dumps(report,indent=2))
    assert all(not m['detached'] and not m['overlapping_assemblies']
               for info in report.values() for m in info['meshes'].values())
    (OUTPUT/'geometry.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    verify()
