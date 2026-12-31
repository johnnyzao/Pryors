"""Fit the cork oak fork and use branch bark throughout the trunk. Run with Blender 4.5 in background mode."""
from pathlib import Path
import bpy
from mathutils import Vector, geometry
from io_scene_fbx import parse_fbx, encode_bin

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE/'OriginalCork'


def nodes(elem, key):
    if elem.id == key:
        yield elem
    for sub in elem.elems:
        yield from nodes(sub, key)


def repack(elem):
    result = encode_bin.FBXElem(elem.id)
    types = dict(B='bool', C='char', Z='int8', Y='int16', I='int32', L='int64', F='float32', D='float64',
                 R='bytes', S='string', i='int32_array', l='int64_array', f='float32_array', d='float64_array',
                 b='bool_array', c='byte_array')
    for value, code in zip(elem.props, elem.props_type):
        getattr(result, 'add_'+types[chr(code)])(value)
    result.elems.extend(repack(child) for child in elem.elems)
    return result


def verify(old, new):
    assert old.id == new.id and old.props_type == new.props_type and len(old.elems) == len(new.elems)
    if old.id not in (b'FileId', b'CreationTime'):
        assert old.props == new.props, old.id
    for a, b in zip(old.elems, new.elems):
        verify(a, b)


def fit_fork(root, lod):
    # Original FBX dimensions in cm. The final level already uses one uninterrupted stem.
    if lod==3:
        return
    verts, = nodes(root, b'Vertices')
    normals, = nodes(root, b'Normals')
    vertices, = verts.props
    shading, = normals.props
    assert len(shading) == len(vertices) == (1388, 760, 144)[lod] * 3
    points = [Vector(v) for v in zip(*[iter(vertices)]*3)]
    top = (96,20,12)[lod]
    changed = set()
    if lod==2:
        # Match the triangular section of the upper stem exactly.
        for i in range(top):
            if points[i].z==155:
                points[i] = points[{2:12,3:17,6:13,7:12,10:17,11:13}[i]].copy()
                changed.add(i)
    else:
        # Bury both open rims. The trunk tapers inside the middle limb, while
        # the roots of the three limbs start inside the uncut trunk.
        for start in ((96,164,232) if lod==0 else (20,56,92)):
            for i in range(start,start+(20 if lod==0 else 12)):
                p=points[i]
                if p.z<160:
                    scale=.82 if lod==0 else .46
                    p.xyz = ((p.x + 10) * scale - 7,
                             (p.y + 3) * scale - (3 if lod == 0 else 8),
                             p.z - (39 if lod == 0 else 56))
                    changed.add(i)
        # Allow for the different polygon counts and axes of the two sections.
        height=182
        start, sides=(232,5) if lod==0 else (92,3)
        ring=[]
        for i in range(start,start+4*sides,4):
            a,b=points[i],points[i+3]
            ring.append(a.lerp(b,(height-a.z)/(b.z-a.z)))
        centre=sum(ring,Vector())/sides
        radius = .77 * min((geometry.intersect_point_line(centre, ring[j-1], ring[j])[0] - centre).length
                           for j in range(sides))
        for i,p in enumerate(points[:top]):
            if p.z==155:
                p.xyz=centre+radius*Vector((p.x+10,p.y+3,0)).normalized()
                changed.add(i)
    # The source has a unique loop vertex at each quad corner. Smooth only the
    # altered strips using their shared positions, keeping all leaf normals intact.
    faces, = nodes(root, b'PolygonVertexIndex')
    indices=faces.props[0]
    assert all((idx if idx>=0 else ~idx)==i for i,idx in enumerate(indices))
    touched = {i//4*4 for i in changed}
    for i in changed:
        for k in range(3):
            vertices[3*i+k]=points[i][k]
    means={}
    for i in range(0,max(touched)+1,4):
        if i not in touched and i>=top:
            continue
        assert indices[i+3]<0
        quad=points[i:i+4]
        n=geometry.normal(quad)
        for p in quad:
            means.setdefault(tuple(p),Vector())
            means[tuple(p)]+=n
    for i in range(max(touched)+4):
        if i//4*4 not in touched and i>=top:
            continue
        n=means[tuple(points[i])].normalized()
        assert n.length>.99
        for k in range(3):
            shading[3*i+k]=n[k]


for lod in range(4):
    name = f'SM_LandCork_L{lod}.fbx'
    source = ORIGINAL/name
    target = HERE/'fbx'/name
    root, version = parse_fbx.parse(str(source))
    fit_fork(root, lod)
    uv, = nodes(root, b'UV')
    coords, = uv.props
    count = 0
    # Solid atlas rows 1280–1535 carry the bark used on the upper branches.
    # Keep the 1.5% padding of the originals at both edges of the new strip.
    for i in range(1, len(coords), 2):
        if 0 <= coords[i] < .0625:
            coords[i] = .25 + 2 * coords[i]
            count += 1
    assert count == (96, 20, 12, 12)[lod] and min(coords[1::2]) >= .25
    pending = target.with_suffix('.tmp')
    encode_bin.write(str(pending), repack(root), version)
    copied, new_version = parse_fbx.parse(str(pending))
    assert version == new_version
    verify(root, copied)
    pending.replace(target)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(target), use_custom_normals=True)
    obj, = bpy.context.scene.objects
    mesh = obj.data
    mesh.calc_loop_triangles()
    values = mesh.uv_layers.active.data
    trunk = [values[loop.index].uv.y for loop in mesh.loops if mesh.vertices[loop.vertex_index].co.z < 120]
    assert trunk and all(.25 < v < .375 for v in trunk)
    import sys
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parents[1] / "Pipas/TreesV2"))
    from wood import grow
    grow(obj, "cork", lod, "LandPlants")
    bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={"MESH"},
                             apply_unit_scale=True, mesh_smooth_type="FACE", add_leaf_bones=False,
                             bake_anim=False, path_mode="STRIP")
    print('BARK_OK', name, count, len(mesh.loop_triangles), min(trunk), max(trunk))
