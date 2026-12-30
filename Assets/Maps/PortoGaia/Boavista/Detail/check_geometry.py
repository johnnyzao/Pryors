"""Offline central island checks. Run with python -B from the project root."""
from hashlib import sha256
import json
from pathlib import Path
import runpy

import numpy as np

import detail_boavista as site


def triangles(rows):
    return np.array(rows,dtype=float).reshape(-1,3,8)


def main():
    directory = Path(__file__).resolve().parent
    root = directory.parents[4]
    central = directory.parent/'BoavistaCentral.json'
    base = json.loads(central.read_bytes())
    plan = runpy.run_path(str(directory.parents[1]/'Districts/plan.py'))
    assert tuple(round(x*100) for x in plan['JUNCTION']) == site.ORIGIN
    for path in [site.HOST,*site.MATERIALS.values()]:
        assert (root/'Content'/(path.removeprefix('/Game/')+'.uasset')).is_file(), path

    # Check the model, not just its build script or an earlier screenshot.
    stone = triangles(base['stone'])
    stone_xyz = stone[:,:,:3].reshape(-1,3)
    radii = np.linalg.norm(stone_xyz[:,:2],axis=1)
    for r,z in [(2.91,.25),(2.64,.41),(2.37,.57),(1.64,.61),(1.48,1.15),
                (1.45,2.52),(1.63,2.82),(5.55,.14)]:
        assert np.any((abs(stone_xyz[:,2]-148*z-8)<.001)&(abs(radii-r*148)<.001)),(r,z)
    floor = triangles(base['paving'])
    assert abs(floor[:,:,2].max()-25.02)<.001
    assert np.min(np.linalg.norm(triangles(base['road'])[:,:,:2],axis=2))>836
    base_faces = {tuple(sorted(map(tuple,t))) for rows in base.values()
                  for t in triangles(rows)[:,:,:3].round(3)}

    meshes = {}
    for path,(name,*_) in site.PARTS.items():
        levels = check_levels(path,base_faces)
        digest = sha256((directory/(name+'.json')).read_bytes()).hexdigest()
        meshes[name] = dict(exchange=digest,levels=levels)
    print(json.dumps(dict(host=sha256(central.read_bytes()).hexdigest(),
                         origin=site.ORIGIN,meshes=meshes),indent=2))


def check_levels(path,base_faces):
    levels = []
    for lod,level in enumerate(site._source(path)):
        a = np.concatenate([triangles(rows) for rows in level.values()])
        assert np.isfinite(a).all()
        coords = a[:,:,:3]
        e = a[:,1:,:]-a[:,0:1,:]
        normal = np.cross(e[:,0,:3],e[:,1,:3])
        area = np.linalg.norm(normal,axis=1)
        assert np.min(area)>.001
        assert np.min(np.abs(np.linalg.det(e[:,:,3:5])))>1e-10
        assert np.max(abs(np.linalg.norm(a[:,:,5:],axis=2)-1))<.00002
        # The Y reversal makes the cross product point away from the split normal.
        alignment = -np.einsum('ij,ikj->ik',normal,a[:,:,5:])/area[:,None]
        assert np.min(alignment)>.09
        faces = {tuple(sorted(map(tuple,t))) for t in coords.round(3)}
        assert len(faces)==len(a) and not faces.intersection(base_faces)
        radial = np.linalg.norm(coords[:,:,:2],axis=2)
        levels.append(dict(triangles=len(a),minimum_area_cm2=round(float(area.min()/2),5),
                           radius_cm=round(float(radial.max()),3),
                           height_range_cm=[round(float(z),3) for z in
                                            (coords[:,:,2].min(),coords[:,:,2].max())]))
        if path==site.CROWN:
            assert list(level)==['Cast']
            assert radial.max()<325
            z = (coords[:,:,2]-8)/148
            assert z.min()>10.8 and z.max()<13.75
            # The wing tips and bill drop below the lip outside the stone.
            assert np.min(radial[z<11.38])>1.06*148
            continue
        assert radial.max()<820 and coords[:,:,2].max()<432.76
        outer = radial>433
        if lod<2:
            assert np.min(coords[:,:,2][outer]-25.02)>.5
            assert np.max(coords[:,:,2][outer]-25.02)<.7
            # The quadrant grass starts at 0.17 radians from each path.
            gardens = radial>496
            xy = coords[:,:,:2][gardens]
            t = np.arctan2(xy[:,1],xy[:,0])
            assert np.max(np.abs((t+np.pi/4)%(np.pi/2)-np.pi/4))<.17
        else:
            assert not np.any(outer)
        # The protected shaft starts above the cap at the smaller dark ring.
        assert np.min(radial)>1.18*148
    assert levels[0]['triangles']>levels[1]['triangles']>levels[2]['triangles']
    return levels


if __name__ == '__main__':
    main()
