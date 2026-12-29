"""Compose Porto parcel cuts on original triangle IDs before layer batching."""
from math import dist, isfinite
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def compose(vertices, indices, layers, slots, patches, filters=()):
    if len(indices) != 3 * len(layers) or len(slots) != len(layers):
        raise ValueError("Invalid Porto ground buffers")
    changes = {}
    additions = []

    def claim(i, owner, triangles):
        if i in changes:
            raise ValueError(f"Porto face {i} claimed by {owner} and {changes[i][0]}")
        changes[i] = owner, triangles

    for owner, patch in patches:
        for index, record in patch["replace"].items():
            i = int(index)
            if not 0 <= i < len(layers) or layers[i] or len(record["source"]) != 3:
                raise ValueError(f"{owner} invalid bank face {i}")
            for j, point in enumerate(record["source"]):
                if dist(vertices[indices[3*i+j]], point) > 1e-6:
                    raise ValueError(f"{owner} stale bank face {i}")
            claim(i, owner, record["outside"])
        additions.extend((face, patch.get("slot", 0)) for face in patch["insert"])

    # Every analytic clip sees the original face, including those already claimed.
    if filters:
        for i, layer in enumerate(layers):
            if layer:
                continue
            original = tuple(vertices[j] for j in indices[3*i:3*i+3])
            for owner, clip in filters:
                result = tuple(clip(original))
                if result != original:
                    if len(result) % 3:
                        raise ValueError(f"{owner} incomplete triangle")
                    claim(i, owner, [result[j:j+3] for j in range(0,len(result),3)])

    points, faces, groups, finishes = list(vertices), [], bytearray(), bytearray()
    cache = {}

    def add(face, slot):
        if len(face) != 3 or len(set(map(tuple,face))) != 3:
            raise ValueError("Invalid replacement triangle")
        for p in face:
            key = tuple(p)
            if len(key) != 3 or not all(map(isfinite,key)):
                raise ValueError("Invalid replacement vertex")
            if key not in cache:
                cache[key] = len(points)
                points.append(key)
            faces.append(cache[key])
        groups.append(0)
        finishes.append(slot)

    for i, layer in enumerate(layers):
        if i in changes:
            for t in changes[i][1]:
                add(t, slots[i])
        else:
            faces.extend(indices[3*i:3*i+3])
            groups.append(layer)
            finishes.append(slots[i])
    for t, slot in additions:
        add(t, slot)
    return points, faces, bytes(groups), bytes(finishes)


def apply(vertices, indices, layers, slots, sites=None):
    if sites is None:
        sites = json.loads((ROOT/'Assets/Maps/PortoGaia/River/installations.json').read_text())['cuts']
    from porto_n1_fit import clip as n1
    from porto_t1_fit import clip as t1
    directories = {"F1":"Pharmacy/F1", "C1":"PortoC1", "C2":"PortoC2"}
    callbacks = {"N1":n1, "T1":t1}
    patches, filters = [], []
    for site in sites:
        if site in callbacks:
            filters.append((site,callbacks[site]))
        else:
            path = ROOT / "Assets/Environments" / directories[site] / "ground.json"
            patches.append((site,json.loads(path.read_text(encoding="utf8"))))
    return compose(vertices, indices, layers, slots, patches, filters)
