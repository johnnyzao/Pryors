"""Join the original Herbarium spans in place. Run once on the segmented source FBXs."""
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, geometry


def centre(ring):
    return sum((v.co for v in ring), Vector()) / len(ring)


def sections(bm):
    uv = bm.loops.layers.uv.active
    seen = set()
    for face in bm.faces:
        if face.material_index or face in seen:
            continue
        pending = [face]
        seen.add(face)
        verts = set()
        while pending:
            f = pending.pop()
            verts.update(f.verts)
            for e in f.edges:
                for other in e.link_faces:
                    if other not in seen:
                        seen.add(other)
                        pending.append(other)
        ordered = sorted(verts, key=lambda v: v.link_loops[0][uv].uv.y)
        n = len(verts)//2
        yield ordered[:n], ordered[n:]


def repair(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.active
    wood = {v for f in bm.faces if not f.material_index for v in f.verts}
    bmesh.ops.remove_doubles(bm, verts=list(wood), dist=.00001)
    spans = list(sections(bm))
    assert len(spans) == 1241
    weld = {}

    def join(a, b):
        assert (centre(a)-centre(b)).length < .0001
        # Preserve the cyclic order through tight bends. A greedy nearest
        # assignment can cross two edges and leave a hole in the elbow.
        def cycle(ring):
            path = [min(ring, key=lambda x: x.index)]
            while len(path) < len(ring):
                path.append(next(w for w in (e.other_vert(path[-1]) for e in path[-1].link_edges)
                                 if w in ring and w not in path))
            return path
        left = cycle(a)
        right = cycle(b)
        choices = [seq[k:]+seq[:k] for seq in (right, right[::-1]) for k in range(len(b))]
        best = min(choices, key=lambda order: sum((v.co-w.co).length_squared for v, w in zip(order, left)))
        for v, w in zip(best, left):
            w.co = w.co.lerp(v.co, .5)
            v.co = w.co
            weld[v] = w

    def close(ring):
        if len(ring) < 3:
            return  # Two-sided twig cards have no interior.
        edge = next(e for e in ring[0].link_edges if e.other_vert(ring[0]) in ring)
        loop = edge.link_loops[0]
        order = [loop.link_loop_next.vert, loop.vert]
        while len(order) < len(ring):
            order.append(next(v for v in (e.other_vert(order[-1]) for e in order[-1].link_edges)
                              if v in ring and v not in order))
        cap = bm.faces.new(order)
        for l in cap.loops:
            for colors in (bm.loops.layers.color, bm.loops.layers.float_color):
                for color in colors.values():
                    l[color] = next(other for other in l.vert.link_loops if other.face != cap)[color]
            l[uv].uv = (.5 + l.vert.co.x, .5 + l.vert.co.y)

    def anchor(ring, parents):
        # The old axes already intersect. Fit the entire opening inside the
        # local parent section, including the thin uppermost tiers.
        point = centre(ring)
        best = None
        for a, b in parents:
            x, y = centre(a), centre(b)
            _, t = geometry.intersect_point_line(point, x, y)
            t = max(.035, min(.965, t))
            c = x.lerp(y, t)
            distance = (point-c).length
            if best is None or distance < best[0]:
                r = min((v.co-x).length for v in a)*(1-t) + min((v.co-y).length for v in b)*t
                best = distance, c, r
        _, c, r = best
        scale = min(1, .61*r/max((v.co-point).length for v in ring))
        for v in ring:
            v.co = c + (v.co-point)*scale

    for i in range(1, 14):
        join(spans[i-1][1], spans[i][0])
    close(spans[13][1])
    for a, b in spans[14:23]:
        anchor(a, spans[:1])
    for j in range(23, len(spans), 42):
        anchor(spans[j][0], spans[:14])
        join(spans[j][1], spans[j+1][0])
        close(spans[j+1][1])
        for k in range(j+2, j+42, 5):
            a, b = spans[k]
            anchor(a, spans[j:j+2])
            close(b)
            for root, tip in spans[k+1:k+5]:
                anchor(root, [(a, b)])
                close(tip)
    bmesh.ops.weld_verts(bm, targetmap=weld)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def build(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    for p in sorted(src.glob("SM_Herbarium_*.fbx")):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(p))
        obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        repair(obj.data)
        bpy.ops.export_scene.fbx(filepath=str(dst/p.name), use_selection=True, object_types={"MESH"},
                                 apply_unit_scale=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                                 bake_anim=False, path_mode="STRIP")


if __name__ == "__main__":
    import sys
    source, output = sys.argv[sys.argv.index("--")+1:]
    build(Path(source).resolve(), Path(output).resolve())

