"""Run in background Blender with --python-exit-code 1. Optional -- ROOT selects a saved tree."""
from pathlib import Path
import sys
import bpy
import bmesh

ROOT = Path(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else ".").resolve()
ENV = ROOT / "Assets/Environments"
# Stem, last sample below the fork (cm), source detail count.
PROFILES = {"Oak": (145, 4), "Cork": (145, 4), "Pine": (380, 4),
            "Birch": (150, 4), "Olive": (150, 3)}


def cases():
    for group in ("Pipas/TreesV2", "Pipas/Trees"):
        for stem, (fork, count) in PROFILES.items():
            yield group, stem, fork, count
    for stem, (fork, count) in PROFILES.items():
        if stem != "Birch":
            name = {"Oak": "LandRound", "Olive": "LotOlive"}.get(stem, "Land" + stem)
            yield "Street/" + name[:3 if stem == "Olive" else 4] + "Plants", name, fork, count
    yield "Street/LotPlants", "LotOrange", 92, 3
    yield "Street/LotPlants", "LotCypress", 48, 3
    yield "Street/Plants", "Tree", 170, 3
    yield "Street/Plants", "Cypress", 65, 3



def repeated_ring(faces, uv):
    # Compare panel centres on each cross section. Wrapping the longitudinal
    # axis by whole tiles does not count as a different pattern.
    from collections import Counter
    sections = {}
    for f in faces:
        for a in f.loops:
            b = a.link_loop_next
            if abs(a.vert.co.z - b.vert.co.z) > .001:
                continue
            mid = (a[uv].uv + b[uv].uv) * .5
            key = round(a.vert.co.z, 3)
            sections.setdefault(key, {})[a.edge] = tuple(round(x * 512) % 512 for x in mid)
    for samples in sections.values():
        if len(samples) >= 3 and max(Counter(samples.values()).values()) * 2 > len(samples):
            return True
    return False


def check(path, fork):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    uv = bm.loops.layers.uv.active
    # Far opaque crowns share the solid slot but have their own atlas rows.
    def bark(f):
        name = obj.data.materials[f.material_index].name
        return "Bark" in name and ("Plant_" in name or f.loops[0][uv].uv.y < .5) or (
            "Solid" in name and f.loops[0][uv].uv.y < .5)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not bark(f)], context="FACES")
    bm.transform(obj.matrix_world)
    for v in bm.verts:
        v.co *= 100
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.001)
    assert bm.faces, "no bark"
    start = min(bm.verts, key=lambda v: v.co.z)
    todo, reached = [start], {start}
    while todo:
        vertex = todo.pop()
        for edge in vertex.link_edges:
            other = edge.other_vert(vertex)
            if other not in reached:
                todo.append(other)
                reached.add(other)
    errors = []
    if repeated_ring(bm.faces, uv):
        errors.append("repeated bark panel centres")
    if any("Solid" in obj.data.materials[f.material_index].name for f in bm.faces):
        for v in bm.verts:
            values = [loop[uv].uv for loop in v.link_loops]
            if any((value-values[0]).length > .0001 for value in values):
                errors.append("bark seam")
                break
    if len(reached) != len(bm.verts):
        errors.append("detached wood")
    # Only the buried footprint may be open.
    bad = sum(not e.is_contiguous for e in bm.edges if max(v.co.z for v in e.verts) > 0)
    if bad:
        errors.append(f"{bad} exposed or inconsistent edges")
    # Intersect the actual surface at 2 cm intervals, including the former cut.
    # Measure both axes so a stepped shoulder cannot hide behind a wide branch.
    segments = [(a.co, b.co) if a.co.z < b.co.z else (b.co, a.co) for a, b in
                (e.verts for e in bm.edges) if min(a.co.z, b.co.z) < fork + 15]
    last = None
    for z in range(10, min(fork + 16, int(max(v.co.z for v in bm.verts)) - 2), 2):
        points = [a.lerp(b, (z-a.z)/(b.z-a.z)) for a, b in segments if a.z <= z < b.z]
        if len(points) < 3:
            errors.append(f"gap at {z}")
            break
        widths = [max(p[i] for p in points) - min(p[i] for p in points) for i in (0, 1)]
        if last and any(abs(a-b) > max(3, .15*b) for a, b in zip(widths, last)):
            errors.append(f"width step at {z}")
            break
        last = widths
    bm.free()
    return errors


def check_herbarium(path):
    # The five saved controls have a continuous central leader and lateral
    # branches seated *inside* the parent instead of splitting its last ring.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00001)
    bm.verts.index_update()
    groups = []
    seen = set()
    for v in bm.verts:
        if v in seen:
            continue
        todo, part = [v], {v}
        while todo:
            for e in todo.pop().link_edges:
                for w in e.verts:
                    if w not in part:
                        part.add(w)
                        todo.append(w)
        seen.update(part)
        groups.append(part)
    main = max(groups, key=len)
    errors = []
    if repeated_ring({f for v in main for f in v.link_faces}, bm.loops.layers.uv.active):
        errors.append("repeated leader bark")
    if len(main) < 150 or max(v.co.z for v in main) < obj.dimensions.z*.65:
        errors.append("broken leader")
    # Inspect the trunk across each span junction without lateral branches.
    edges = {e for v in main for e in v.link_edges}
    if any(e.is_boundary and max(v.co.z for v in e.verts) > .12 for e in edges):
        errors.append("open stem")
    prev = None
    for z in range(10, int(max(v.co.z for v in main)*100)-3, 2):
        section = [a.co.lerp(b.co, (z*.01-a.co.z)/(b.co.z-a.co.z))
                   for a, b in (e.verts for e in edges)
                   if min(a.co.z,b.co.z) <= z*.01 < max(a.co.z,b.co.z)]
        if len(section) < 3:
            errors.append("gap")
            break
        w = max(v.x for v in section) - min(v.x for v in section)
        if prev and abs(w-prev) > max(.025, .15*prev):
            errors.append("width step")
            break
        prev = w
    # Only the planted end of a support may be open. The finest LOD1/2
    # twig cards have four corners and no tube to close.
    parents = {12: [], 6: [], 4: []}
    roots = []
    for group in groups:
        faces = {f for v in group for f in v.link_faces}
        if group is main:
            parents[12].append(faces)
            continue
        if len(group) == 4:
            continue
        rim = {v for v in group if any(e.is_boundary for e in v.link_edges)}
        if not rim:
            errors.append("missing socket")
            break
        if min(v.co.z for v in group) < 0:
            rim = {v for v in rim if v.co.z > 0}
        if len(rim) not in (3, 4, 6):
            errors.append("open branch")
            break
        if len(rim) in (4, 6):
            parents[len(rim)].append(faces)
        roots.append(({3: 4, 4: 6, 6: 12}[len(rim)], sum((v.co for v in rim), Vector())/len(rim)))
    if not errors:
        coords = [v.co for v in bm.verts]
        # Check each candidate separately. Nearby twigs can cross and
        # the nearest face alone may belong to a different branch.
        trees = {n: [BVHTree.FromPolygons(coords, [[v.index for v in f.verts] for f in faces])
                     for faces in parts] for n, parts in parents.items()}
        for n, point in roots:
            for tree in trees[n]:
                near, normal, _, dist = tree.find_nearest(point, .35)
                if near is not None and (point-near).dot(normal) <= .00001:
                    break
            else:
                errors.append(f"outside parent {n} at {point}")
                break
    bm.free()
    return errors



failures = 0
for i in range(1, 6):
    for lod in range(1, 4):
        file = ENV / "Herbarium" / f"SM_Herbarium_{i}_L{lod}.fbx"
        errors = check_herbarium(file)
        print(file.stem, ", ".join(errors) or "PASS", flush=True)
        failures += bool(errors)

for group, stem, fork, count in cases():
    for lod in range(count):
        file = ENV / group / "fbx" / f"SM_{stem}_L{lod}.fbx"
        errors = check(file, fork)
        print(group, file.stem, ", ".join(errors) or "PASS", flush=True)
        failures += bool(errors)
if failures:
    raise RuntimeError(f"{failures} broken tree levels")


