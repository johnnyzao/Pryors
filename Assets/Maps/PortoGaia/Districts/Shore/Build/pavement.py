"""Remove isolated turf shards on the paved approaches to residential lots.

Operate on material batches only. The plant layer, street and footway meshes,
garden overlays, UV projection and all collision vertices stay unchanged.
"""
import numpy as np
import shapely as s


def sort_footways(batches, lots):
    stone, turf, sand, reef = batches
    v = turf.astype(float)
    mid = v.mean(axis=1)
    homes = s.polygons([b['p'][:4] for b in lots if b['kind']=='scenery'])
    tree = s.STRtree(homes)
    centres = s.points(mid[:,:2])
    gaps = s.distance(centres,homes[tree.nearest(centres)])
    parent = list(range(len(v)))
    def find(i):
        while parent[i]!=i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edges = {}
    for i, face in enumerate(np.round(v*100,3)):
        for j in range(3):
            key = tuple(sorted((tuple(face[j]),tuple(face[j-1]))))
            if key in edges:
                parent[find(i)] = find(edges[key])
            else:
                edges[key] = i
    groups = {}
    for i in range(len(v)):
        groups.setdefault(find(i),[]).append(i)
    change = np.zeros(len(v),bool)
    area = s.area(s.polygons(v[:,:,:2]))
    patches = 0
    for ids in groups.values():
        # Keep connected slopes, squares, shore and all substantial green plots.
        # The longest splinter at the surveyed row of houses covers 96 m².
        if len(ids)>12 or area[ids].sum()>97. or gaps[ids].min()>7.5 or v[ids,:,2].min()<4.:
            continue
        change[ids] = True
        patches += 1
    print('Paved isolated verge patches',patches,'faces',int(change.sum()),'area',round(area[change].sum(),2))
    return [np.concatenate((stone,turf[change])),turf[~change],sand,reef]
