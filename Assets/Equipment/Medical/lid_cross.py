"""Opens the lid of the medkit under its white cross, so nothing hidden can flicker through it.

The cross stands only 0.4 mm above the flat top of the lid. The game runs on SM5, where Nanite is off and Unreal draws the
fallback mesh, about 3% of the triangles. That reduction pushed the two surfaces through each other.
The lid now has a cross-shaped hole there, 0.4 mm inside the outline of the cross. The outside look,
the UVs and the normals of everything that stays are the same.
"""
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

# Metres in the study: half length and half width of the cross, its height above the lid and the hidden margin.
ARM, HALF, RISE, MARGIN = .045, .015, .0005, .0005


def outline(arm, half):
    return [(-half, -arm), (half, -arm), (half, -half), (arm, -half), (arm, half), (half, half),
            (half, arm), (-half, arm), (-half, half), (-arm, half), (-arm, -half), (-half, -half)]


def open_under_cross(mesh, centre, scale=1.):
    """centre is the middle of the top face of the cross, in the space of the mesh. +Z is up."""
    normals = np.empty(len(mesh.loops) * 3, dtype=np.float32)
    mesh.corner_normals.foreach_get("vector", normals)
    mesh.attributes.new("keep_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", normals)
    geo = bmesh.new()
    geo.from_mesh(mesh)
    height = centre.z - RISE * scale
    keep, uv = geo.loops.layers.float_vector["keep_normal"], geo.loops.layers.uv.active
    level = [f for f in geo.faces if f.normal.z > .999 and all(abs(v.co.z - height) < 2e-5 for v in f.verts)]
    # Start from the face right under the cross: other parts have flat faces at the same height.
    under = Vector((centre.x + .0011 * scale, centre.y + .0007 * scale, height))
    seeds = [f for f in level if bmesh.geometry.intersect_face_point(f, under)][:1]
    top, queue, allowed = set(seeds), list(seeds), set(level)
    while queue:
        for edge in queue.pop().edges:
            for other in edge.link_faces:
                if other in allowed and other not in top:
                    top.add(other)
                    queue.append(other)
    assert top, "The flat top of the lid was not found"
    slot, smooth = next(iter(top)).material_index, next(iter(top)).smooth
    corner = {l.vert: (l[uv].uv.copy(), l[keep].copy()) for f in top for l in f.loops}
    follow = {}
    for face in top:
        for loop in face.loops:
            if len([f for f in loop.edge.link_faces if f in top]) == 1:
                assert loop.vert not in follow
                follow[loop.vert] = loop.link_loop_next.vert
    first = vert = next(iter(follow))
    rim = []
    while True:
        rim.append(vert)
        vert = follow[vert]
        if vert is first:
            break
    assert len(rim) == len(follow), "The top of the lid has more than one outline"
    # The paint of the top is one flat projection of the atlas.
    points = np.array([(v.co.x, v.co.y, 1) for v in rim])
    paint = np.array([corner[v][0] for v in rim])
    plane, *_ = np.linalg.lstsq(points, paint, rcond=None)
    assert np.abs(points @ plane - paint).max() < 2e-4, "The top of the lid is not one flat projection"
    hole = [geo.verts.new((centre.x + x * scale, centre.y + y * scale, height))
            for x, y in outline(ARM - MARGIN, HALF - MARGIN)]
    for v in hole:
        corner[v] = (Vector(np.array((v.co.x, v.co.y, 1)) @ plane), Vector((0, 0, 1)))
    before = sum(f.calc_area() for f in top)
    bmesh.ops.delete(geo, geom=list(top), context="FACES_ONLY")
    ring = rim + hole
    area = 0
    for tri in tessellate_polygon([[v.co for v in rim], [v.co for v in hole]]):
        a, b, c = (ring[i] for i in tri)
        if (b.co - a.co).cross(c.co - a.co).z < 0:
            b, c = c, b
        face = geo.faces.new((a, b, c))
        face.material_index, face.smooth = slot, smooth
        for loop in face.loops:
            loop[uv].uv, loop[keep] = corner[loop.vert]
        area += face.calc_area()
    arm, half = (ARM - MARGIN) * scale, (HALF - MARGIN) * scale
    assert abs(before - area - (8 * arm * half - 4 * half * half)) < 1e-7, (before, area)
    geo.to_mesh(mesh)
    geo.free()
    kept = np.empty(len(mesh.loops) * 3, dtype=np.float32)
    mesh.attributes["keep_normal"].data.foreach_get("vector", kept)
    mesh.attributes.remove(mesh.attributes["keep_normal"])
    mesh.normals_split_custom_set(kept.reshape(-1, 3).tolist())
    mesh.update()
