"""Reopen the authored kit and measure against the actual bridge surfaces in Blender."""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT / 'output/porto-bridgedetail-team29'
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE), str(ROOT), str(HERE.parent)]
import bridge_layout as layout
import detail_bridges as detail
import model_bridges as model
from Districts import plan as districts
from Tools.porto_bridge import pieces


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_surfaces():
    """Load originals read-only and use map axes after Blender Y reflection and host yaw."""
    trees = {}
    folder = HERE.parent
    files = [
        ('Porto19', folder/'Arrabida/Arrabida.blend', 'SM_Arrabida', .01),
        ('Porto19Links', folder/'Arrabida/Approaches/ArrabidaLinks.blend', 'SM_ArrabidaLinks', .01),
        ('Porto20', ROOT/'Assets/Environments/Infante/InfanteLow.blend', 'InfanteLow', 1),
        ('Porto21', folder/'MariaPia/SM_MariaPia.blend', 'SM_MariaPia', .01),
    ]
    for tag, path, name, scale in files:
        with bpy.data.libraries.load(str(path)) as (src, dest):
            assert name in src.objects, (name, src.objects[:4])
            dest.objects = [name]
        ob, = dest.objects
        _, origin, yaw = layout.BRIDGES[tag]
        turn = Matrix.Rotation(math.radians(yaw), 3, 'Z')
        vertices = []
        for v in ob.data.vertices:
            p = (ob.matrix_world @ v.co)*scale
            p.y *= -1
            vertices.append(Vector(origin)+turn@p)
        trees[tag] = BVHTree.FromPolygons(vertices, [tuple(p.vertices) for p in ob.data.polygons])

    # The two decks use instanced UE cubes and full pitched source transforms.
    v, f = [], []
    for _, x,y,z, w,d,h, yaw,pitch, solid in pieces(districts.DATA):
        if not solid:
            continue
        rot = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(-pitch), 3, 'Y')
        start = len(v)
        v.extend(Vector((x,y,z))+rot@Vector((i*w/2,j*d/2,k*h/2))
                 for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)])
        for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            f.append(tuple(start+i for i in face))
    assert len(v) == 386*8
    trees['Luis'] = BVHTree.FromPolygons(v, f)
    return trees


def transform(row):
    x,y,z, yaw,roll, sx,sy,sz = row
    linear = (Matrix.Rotation(math.radians(yaw),3,'Z') @
              Matrix.Rotation(math.radians(-roll),3,'X') @ Matrix.Diagonal(Vector((sx,sy,sz))))
    return lambda v: Vector((x,y,z))+linear@Vector(v)


def host(p):
    x,y = p[:2]
    if x < -400:
        return 'Porto19' if abs(y) <= 171.42 else 'Porto19Links'
    if x > 500:
        return 'Porto21'
    return 'Porto20' if x > 300 else 'Luis'


def verify_meshes(plan, meshes):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'BridgeDetail.blend'))
    assert len(bpy.context.scene.objects) == 3*len(meshes)
    assert len(bpy.data.images) == 6 and all(im.packed_file and tuple(im.size)==(1024,1024)
                                              for im in bpy.data.images)
    result, totals = {}, [0,0,0]
    for name, levels in meshes.items():
        counts = []
        for lod, buffers in enumerate(levels):
            obj = bpy.data.objects[f'SM_BridgeDetail_{name}_LOD{lod}']
            assert model.export(obj.data) == buffers, (name,lod)
            count = 0
            seen = set()
            for slot, buf in buffers.items():
                mat = ROOT/'Content'/(detail.MATERIALS[slot].removeprefix('/Game/')+'.uasset')
                assert mat.is_file() and all(map(math.isfinite, buf))
                for i in range(0,len(buf),24):
                    points = [Vector(buf[j:j+3]) for j in range(i,i+24,8)]
                    a,b,c = points
                    tri = tuple(sorted(tuple(v) for v in points))
                    assert tri not in seen, (name,tri)
                    seen.add(tri)
                    cross = (b-a).cross(c-a)
                    assert cross.length > .0001
                    assert all(cross.normalized().dot(Vector(buf[j+3:j+6])) > .999
                               for j in range(i,i+24,8)), (name,i)
                    a,b,c = [Vector(buf[j+6:j+8]) for j in range(i,i+24,8)]
                    ratio = abs((b-a).cross(c-a))*10000/cross.length
                    assert .99 < ratio < 1.01, (name,lod,i,ratio)
                    count += 1
            counts.append(count)
            totals[lod] += count*len(plan['groups'][name]['poses'])
        assert counts[0] > counts[1] > counts[2] > 0
        result[name] = counts
    return dict(packed_maps=6, triangles=result, all_instances_by_lod=totals)


def fits(plan):
    trees = source_surfaces()
    data = {}
    for name, group in plan['groups'].items():
        poses = group['poses']
        assert len({tuple(row[:3]) for row in poses}) == len(poses)
        mesh = bpy.data.objects[f'SM_BridgeDetail_{name}_LOD0'].data
        points = [v.co.copy() for v in mesh.vertices]
        probes = {
            'LuisBay': [(-.32,0,.172),(0,0,-.911),(-.16,0,1.18)],
            'LuisTie': [(-.32,0,.55),(0,0,.32),(-.16,0,1.18)],
            'ArrabidaSpout': [(0,0,-.328)],
            'RailCuff': [(0,0,.045)],
            'WalkJoint': [(s*.5, t*.07, 0) for s in (-1,1) for t in (-1,1)],
        }.get(name, [(0,0,0)])
        errors = []
        for row in poses:
            at = transform(row)
            site = host(row)
            if name == 'RailCuff' and site == 'Porto20':
                probes = [(0,0,.05/row[7])]
            for probe in probes:
                p = at(probe)
                # Cast across the seating plane. Nearest-point arithmetic loses
                # precision on a 34,284 by 250 cm approach triangle.
                axis = Vector((0,0,1)) if name in ('WalkJoint','RailCuff') else (
                    Vector((0,1,0)) if name=='MariaBuffer' else Vector((1,0,0)))
                if name in ('LuisBay','LuisTie') and probe[2] == 1.18:
                    axis = Vector((0,0,1))
                hit = trees[site].ray_cast(p+.002*axis, -axis, .004)[0]
                gap = (p-hit).length if hit is not None else trees[site].find_nearest(p)[-1]
                assert gap < .0004, (name,site,row,probe,gap)
                errors.append(gap)
            x,y,z = row[:3]
            if site == 'Luis':
                if name == 'LuisGusset':
                    assert abs(y) <= 114 and min(abs(at(p).x) for p in points) > 11.47
                else:
                    edge, half, level = (10,150,4) if z < 10 else (14,350,45)
                    for v in points:
                        q = at(v)
                        assert abs(q.y) < half and abs(q.x) > .8*edge+.20
                        if name != 'WalkJoint':
                            assert edge-.40 < abs(q.x) < edge+.1 and level-1 < q.z < level+1.25
            elif site == 'Porto21':
                if name == 'MariaKnee':
                    assert min(abs(at(p).x-555) for p in points) > 2.17
                    assert max(at(p).z for p in points) < 44.81
                elif name == 'MariaSplice':
                    assert min(at(p).z for p in points) > 45.027 and max(at(p).z for p in points) < 45.15
                else:
                    assert min(abs(at(p).y) for p in points) > 153.35
            elif site == 'Porto20':
                assert all(7.23 < abs(at(v).x-400) < 9.91 for v in points)
            else:
                center = -480+(layout.approach(y)[0] if site == 'Porto19Links' else 0)
                assert all(abs(at(v).x-center)>7.74 for v in points)
                if name=='ArrabidaSpout':
                    assert min(at(v).z for v in points) > z-.92
            if name == 'WalkJoint':
                assert min(v.z for v in points)<0 < max(v.z for v in points) < .007
        data[name] = dict(count=len(poses), contacts=len(errors), max_error_mm=round(max(errors)*1000,4))
    return data


def nearby(plan):
    # Conservative XY clearance around the new kit, including all uploaded
    # groups, street path samples and changed district footprints.
    street = HERE.parent/'StreetLinks'
    street_files = [street/(key+'.json.gz') for key in ('groups','paths','fronts')]
    groups, paths, fronts = [json.loads(gzip.decompress(f.read_bytes())) for f in street_files]
    boxes = []
    for row in groups:
        boxes.append(row['bounds'])
    for row in fronts:
        for _, x,y,z,a,w,d,h in row['parts']:
            r = math.hypot(w,d)/2
            boxes.append([x-r,y-r,x+r,y+r])
    for path in paths:
        for x,y,z in path['walk']:
            boxes.append([x-1,y-1,x+1,y+1])
    for points in districts.outlines().values():
        if points:
            xx, yy = zip(*points)
            boxes.append([min(xx), min(yy), max(xx), max(yy)])
    import numpy as np
    a,b,c,d = np.asarray(boxes).T
    minimum = float('inf')
    for name, group in plan['groups'].items():
        bounds = bpy.data.objects[f'SM_BridgeDetail_{name}_LOD0'].bound_box
        for row in group['poses']:
            at = transform(row)
            points = [at(p) for p in bounds]
            x,y,_ = zip(*points)
            dx = np.maximum(0,np.maximum(a-max(x),min(x)-c))
            dy = np.maximum(0,np.maximum(b-max(y),min(y)-d))
            gap = float(np.sqrt(dx*dx+dy*dy).min())
            assert gap > .1, (name,row,gap)
            minimum = min(minimum, gap)
    return dict(groups=len(groups), paths=len(paths), fronts=len(fronts), boxes=len(boxes),
                min_xy_gap_m=round(minimum,4),
                plan_hashes={p.name:digest(p) for p in [*street_files,HERE.parent/'Districts/plan.py']})


def samples(plan, counts):
    """Distance-only estimate, all detail in LOD0, no view cone or occlusion."""
    import numpy as np
    cameras = {
        'LuisLower': [(9,y,5.7) for y in range(-150,151,2)],
        'LuisUpper': [(12.6,y,46.7) for y in range(-350,351,2)],
        'MariaPia': [(556.8,y,46.7) for y in range(-154,155,2)],
        'Arrabida': [(-471.3,y,46.7) for y in range(-170,171,2)],
        'Infante': [(408.6,y,layout.infante(y)[0]+1.7) for y in range(-148,149,2)],
    }
    for y in [*range(-378,-171,2), *range(172,410,2)]:
        x,z,_ = layout.approach(y)
        cameras['Arrabida'].append((-471.3+x,y,z+1.7))
    out = {}
    for site, eyes in cameras.items():
        instances = np.zeros(len(eyes), dtype=int)
        triangles = instances.copy()
        for name, group in plan['groups'].items():
            pts = np.array(group['poses'])[:,:3]
            distance = np.linalg.norm(np.array(eyes)[:,None,:]-pts,axis=2)
            numbers = (distance < group['reach']).sum(axis=1)
            instances += numbers
            triangles += numbers*counts[name][0]
        out[site] = dict(samples=len(eyes), peak_origins=int(max(instances)),
                         peak_lod0_triangles=int(max(triangles)))
    return out


def run():
    plan, meshes = detail._inputs()
    assert layout.bake() == plan
    report = verify_meshes(plan, meshes)
    report['fits'] = fits(plan)
    report['street_links'] = nearby(plan)
    report['distance_only'] = samples(plan, report['triangles'])
    for k in ('instances','contacts'):
        report[k] = sum(v['count' if k=='instances' else k] for v in report['fits'].values())
    report['hashes'] = {p.name:digest(p) for p in [
        HERE/'BridgeLayout.json', HERE/'BridgeMeshes.json.gz', HERE/'BridgeDetail.blend', layout.INVENTORY,
        ROOT/'Content/Pryors/Maps/PortoGaia.umap', ROOT/'Binaries/Win64/UnrealEditor-Pryors.dll']}
    baseline = json.loads((ROOT/'output/porto-renew-29/baseline/results.json').read_bytes())
    report['baseline'] = [key for key,v in baseline.items() if v['map']==report['hashes']['PortoGaia.umap']
                          and v['module']==report['hashes']['UnrealEditor-Pryors.dll']]
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'offline.json').write_text(json.dumps(report,indent=2)+'\n', encoding='utf-8')
    print('BRIDGE DETAIL PASS', json.dumps(report,indent=2))


if __name__ == '__main__':
    run()
