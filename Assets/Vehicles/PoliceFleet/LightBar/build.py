"""Roof light bar of the police cars, in cm: blender -b --factory-startup -P Assets/Vehicles/PoliceFleet/LightBar/build.py
One mesh for the three cars. Origin in the middle of the underside of the housing, x to the front of the car, y across, z up. The feet
go below the origin and end inside the roof."""
from pathlib import Path
import json
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
PX, SIZE = 18., 1024
#       z, inset of the outline, row of the sheet, cm down that row
RINGS = {0: [(0, 1.0, "house", 26.6), (.5, .15, "house", 25.8), (2.3, 0, "house", 22.8), (2.6, 0, "house", 22.1), (2.6, .1, "lens", 6.98), (7.2, .75, "lens", 2.1), (8.3, 1.25, "lens", .9), (8.9, 2.3, "lens", .1)],
         1: [(0, .6, "house", 26.6), (2.6, 0, "house", 22.1), (2.6, .1, "lens", 6.98), (7.6, .85, "lens", 1.7), (8.9, 2.3, "lens", .1)],
         2: [(0, .3, "house", 26.6), (2.6, 0, "house", 22.1), (2.6, .1, "lens", 6.98), (8.9, 1.6, "lens", .1)]}
CORNER = {0: 5, 1: 3, 2: 2}
HALF_X, HALF_Y, RADIUS = 12.5, 44., 5.


def outline(inset, count):
    """One quarter, from the middle of the front to the middle of the end: x, y and the way along it."""
    r = RADIUS - inset * .5
    a = np.radians(np.linspace(0, 90, count)) if count > 2 else np.radians([22, 68])
    x, y = HALF_X - inset, HALF_Y - inset * 1.35  # the ends lean more than the front
    q = np.array([[x, 0], *np.stack([x - r + r * np.cos(a), y - r + r * np.sin(a)], 1), [0, y]])
    return q


def quarter(level):
    T, U = [], []
    rows = []
    way = None
    for z, inset, row, down in RINGS[level]:
        q = outline(inset, CORNER[level])
        if way is None or True:
            full = outline(0, CORNER[level])
            way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(full, axis=0), axis=1))]
        rows.append((np.c_[q, np.full(len(q), z)], np.c_[way, np.full(len(q), down)], row))
    for (a, ua, ra), (b, ub, rb) in zip(rows, rows[1:]):
        if ra != rb:
            continue
        for k in range(len(a) - 1):
            T += [[a[k], a[k + 1], b[k + 1]], [a[k], b[k + 1], b[k]]]
            U += [[ua[k], ua[k + 1], ub[k + 1]], [ua[k], ub[k + 1], ub[k]]]
    top = rows[-1][0]
    mid = np.array([0, 0, top[0, 2] + (.25 if level == 0 else 0)])
    flat = lambda p: np.array([p[1], 8.1 + (11.4 - p[0])])
    for k in range(len(top) - 1):
        T.append([mid, top[k], top[k + 1]])
        U.append([flat(p) for p in T[-1]])
    low = rows[0][0]
    for k in range(len(low) - 1):
        T.append([np.array([0, 0, 0.]), low[k + 1], low[k]])
        U.append([np.array([2 + p[1] * .5, 25.2 + p[0] * .05]) for p in T[-1]])
    if level < 2:  # foot: wide on the roof, leaning outwards
        n = 6 if level == 0 else 4
        def ring(cx, cy, hx, hy, z):
            if n == 4:
                p = np.array([[1, 0], [1, 1], [0, 1]], float)
                p = np.array([[hx, -hy], [hx, hy], [0, hy]])
                e = np.array([[0, -hy], [hx, -hy], [hx, hy], [0, hy]])
            else:
                c = min(hx, hy) * .35
                e = np.array([[0, -hy], [hx - c, -hy], [hx, -hy + c], [hx, hy - c], [hx - c, hy], [0, hy]])
            return np.c_[e[:, 0] + cx, e[:, 1] + cy, np.full(len(e), z)]
        stack = [ring(0, 34.5, 6.0, 3.6, .3), ring(0, 35.6, 7.0, 4.4, -2.4), ring(0, 36.4, 8.2, 5.4, -4.1)]
        stack[2][:, 2] -= (stack[2][:, 1] - 31) * .16  # follows the crown of the roof
        for a, b, va, vb in ((stack[0], stack[1], 29.4, 32.2), (stack[1], stack[2], 32.2, 34.6)):
            w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(b, axis=0), axis=1))]
            for k in range(len(a) - 1):
                T += [[a[k], b[k], b[k + 1]], [a[k], b[k + 1], a[k + 1]]]
                U += [[(w[k], va), (w[k], vb), (w[k + 1], vb)], [(w[k], va), (w[k + 1], vb), (w[k + 1], va)]]
    return np.array(T, float), np.array(U, float)


def whole(level):
    T, U = quarter(level)
    out, uv = [], []
    for sx in (1, -1):
        for sy in (1, -1):
            t, u = T * [sx, sy, 1], U
            if sx * sy < 0:
                t, u = t[:, ::-1], u[:, ::-1]
            out.append(t)
            uv.append(u)
    return np.concatenate(out), np.concatenate(uv)


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.scale_length = .01
mat = bpy.data.materials.new("PoliceLightBar")
mat.use_nodes = True
nodes, links = mat.node_tree.nodes, mat.node_tree.links
bsdf = nodes["Principled BSDF"]
tex = {}
for k in ("BaseColor", "Normal", "ORM"):
    t = tex[k] = nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(HERE / f"T_PoliceLightBar_{k}.png"))
    if k != "BaseColor":
        t.image.colorspace_settings.name = "Non-Color"
links.new(tex["BaseColor"].outputs[0], bsdf.inputs["Base Color"])
split = nodes.new("ShaderNodeSeparateColor")
links.new(tex["ORM"].outputs[0], split.inputs[0])
links.new(split.outputs[1], bsdf.inputs["Roughness"])
links.new(split.outputs[2], bsdf.inputs["Metallic"])
bump = nodes.new("ShaderNodeNormalMap")
links.new(tex["Normal"].outputs[0], bump.inputs["Color"])
links.new(bump.outputs[0], bsdf.inputs["Normal"])
counts, objects = {}, []
for level in range(3):
    T, U = whole(level)
    keep = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-4
    T, U = T[keep], U[keep]
    pts, back = np.unique(T.reshape(-1, 3).round(4), axis=0, return_inverse=True)
    name = f"SM_PoliceLightBar_L{level}"
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts.tolist(), [], back.reshape(-1, 3).tolist())
    layer = me.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", (U.reshape(-1, 2) * PX / SIZE * [1, -1] + [0, 1]).ravel())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=np.radians(38))
    for m in list(ob.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    counts[name] = len(ob.data.polygons)
    ob.select_set(False)
    objects.append(ob)
    print(name, counts[name], "size", (pts.max(0) - pts.min(0)).round(1), "z", pts[:, 2].min().round(2), pts[:, 2].max().round(2))
(HERE / "fbx").mkdir(exist_ok=True)
for ob in objects:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    # y is turned here because the game counts it to the other side; the bar is the same on both
    bpy.ops.export_scene.fbx(filepath=str(HERE / f"fbx/{ob.name}.fbx"), use_selection=True, object_types={"MESH"}, global_scale=1, apply_unit_scale=True,
                             axis_forward="-Y", axis_up="Z", mesh_smooth_type="FACE", use_tspace=True, add_leaf_bones=False, bake_anim=False)
(HERE / "fbx/triangles.json").write_text(json.dumps(counts, indent=1))
bpy.ops.object.select_all(action="DESELECT")
objects[0].select_set(True)
bpy.ops.export_scene.gltf(filepath=str(HERE / "PoliceLightBar.glb"), use_selection=True)
for ob in objects[1:]:
    ob.hide_render = True
    ob.hide_set(True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "PoliceLightBar.blend"))
