"""SM_GarageFloor, 14 x 20 m, top at z 0, edge 10 cm deep. 24 slabs, each with the same texture turned another way. UV0 slab, UV1 whole floor.
Unreal axes in metres: +X inwards from the drive, +Y as in the plan, origin at the centre. Blender = (-x, y, z)."""
import bpy, json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent; bpy.ops.wm.read_factory_settings(use_empty=True); V, F, U0, U1 = [], [], [], []
def quad(p, uv, w): i = len(V); V.extend([(-a, b, c) for a, b, c in p]); F.append((i + 3, i + 2, i + 1, i)); U0.append(uv[::-1]); U1.append(w[::-1])
fl = lambda x, y: ((x + 7)/14, 1 - (y + 10)/20)                                      # v up in Blender
TURN = ('nxyb', 'ybnx', 'xnby', 'bynx', 'nybx', 'xbyn')                              # n as it is, x mirrored along x, y along y, b both; no neighbour alike
for j in range(6):
    for i in range(4):
        x0, y0, w, h = -7 + 3.5*i, -10 + 10/3*j, 3.5, 10/3; t = TURN[j][i]; P = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]; q = [(0, 1), (1, 1), (1, 0), (0, 0)]
        q = [(1 - a if t in 'xb' else a, 1 - b if t in 'yb' else b) for a, b in q]; quad([(*p, 0) for p in P], q, [fl(*p) for p in P])
C = [(-7, -10), (7, -10), (7, 10), (-7, 10)]
for a, b in zip(C, C[1:] + C[:1]):                                                   # edge of the slab, a clean strip of the same texture
    k = 4; [quad([(a[0] + (b[0] - a[0])*s/k, a[1] + (b[1] - a[1])*s/k, -.1), (a[0] + (b[0] - a[0])*(s + 1)/k, a[1] + (b[1] - a[1])*(s + 1)/k, -.1), (a[0] + (b[0] - a[0])*(s + 1)/k, a[1] + (b[1] - a[1])*(s + 1)/k, 0), (a[0] + (b[0] - a[0])*s/k, a[1] + (b[1] - a[1])*s/k, 0)], [(.02, .30), (.98, .30), (.98, .33), (.02, .33)], [fl(6.9, -9.9)]*4) for s in range(k)]
me = bpy.data.meshes.new('SM_GarageFloor'); me.from_pydata(V, [], F)
for name, U in (('UV0', U0), ('UV1', U1)):
    l = me.uv_layers.new(name=name).data
    for p, u in zip(me.polygons, U):
        for i, x in zip(p.loop_indices, u): l[i].uv = x
me.update(); ob = bpy.data.objects.new('SM_GarageFloor', me); bpy.context.collection.objects.link(ob)
mat = bpy.data.materials.new('GarageFloor'); mat.use_nodes = True; me.materials.append(mat); nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
def tex(n, data): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(HERE/f'T_GarageFloor_{n}.png')); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
nt.links.new(tex('BaseColor', 0).outputs[0], bs.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex('ORM', 1).outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], bs.inputs['Roughness']); nt.links.new(s.outputs[2], bs.inputs['Metallic']); m = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('Normal', 1).outputs[0], m.inputs['Color']); nt.links.new(m.outputs[0], bs.inputs['Normal'])
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=str(HERE/'SM_GarageFloor.glb'), export_format='GLB', use_selection=True, export_tangents=True)
up = min(p.normal.z for p in me.polygons if abs(p.normal.z) > .5); area = sum(p.area for p in me.polygons if p.normal.z > .5)
out = [p.index for p in me.polygons if abs(p.normal.z) < .5 and p.normal.dot(p.center) < 0]
bpy.ops.export_scene.fbx(filepath=str(HERE/'fbx/SM_GarageFloor.fbx'), use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', use_tspace=True)
print('REPORT', json.dumps(dict(triangles=2*len(me.polygons), size=[round(v, 4) for v in ob.dimensions], up=up, top_area=round(area, 3), edges_inwards=len(out))))
