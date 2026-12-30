"""Blender offline fit check against the actual, unmodified Porto25 source."""
import gzip
import json
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[3]/'output/porto-fozdetail-team29'
HOST = HERE.parent/'Felgueiras/Felgueiras.blend'


def host():
    with bpy.data.libraries.load(str(HOST)) as (src, target):
        assert len([n for n in src.objects if n.startswith('UCX_SM_Felgueiras')]) == 39
        target.objects = ['SM_Felgueiras']
    obj, = target.objects
    bpy.context.scene.collection.objects.link(obj)
    obj.scale.y = -1
    bpy.context.view_layer.update()
    assert len(obj.data.loop_triangles) == 44856
    return obj


def supports(base, obj, data):
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
    bm.free()
    rows = {m.name:[] for m in mesh.materials}
    uv = mesh.uv_layers.active.data
    for tri in mesh.loop_triangles:
        assert tri.area > 1e-7
        out = rows[mesh.materials[tri.material_index].name]
        for i in tri.loops:
            p = mesh.vertices[mesh.loops[i].vertex_index].co
            u,v = uv[i].uv
            out.extend(round(x,6) for x in (*(v*100 for v in p),*tri.normal,u,1-v))
    assert rows == data, obj.name
    # Merge connected faces, then connect intersecting shells to the existing
    # host. A clamp meeting only its rail still has a path to the parent.
    parent = list(range(len(mesh.polygons)+1))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def link(i,j):
        parent[root(i)] = root(j)

    first = {}
    for p in mesh.polygons:
        for i in p.vertices:
            link(p.index,first.setdefault(i,p.index))
    islands = len({root(p.index) for p in mesh.polygons})
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices],[p.vertices[:] for p in mesh.polygons])
    hits = tree.overlap(base)
    for i,_ in hits:
        link(i,len(mesh.polygons))
    for i,j in tree.overlap(tree):
        link(i,j)
    loose = {}
    for p in mesh.polygons:
        if root(p.index) != root(len(mesh.polygons)):
            loose.setdefault(root(p.index), []).append(p.center)
    samples = [[round(k,4) for k in (sum(points,Vector())/len(points))] for points in loose.values()]
    print(obj.name,'pieces',islands,'contacts',len(hits),'unconnected',len(samples),samples[:10])
    return dict(pieces=islands, intersecting_faces=len({i for i,_ in hits}), loose=samples)


def inspect():
    bpy.ops.wm.open_mainfile(filepath=str(HERE/'FozDetail.blend'))
    source = json.loads(gzip.decompress((HERE/'FozMeshes.json.gz').read_bytes()))
    report = {}
    images = [im for im in bpy.data.images if im.source == 'FILE' and im.filepath]
    assert len(images) == 9
    for im in images:
        assert min(im.size)==1024 and im.filepath.startswith('//'), im.filepath
    model = host()
    tree = BVHTree.FromPolygons([model.matrix_world@v.co for v in model.data.vertices],
                                [p.vertices[:] for p in model.data.polygons])
    for name,lods in source.items():
        for i,level in enumerate(lods):
            key = f'{name}_LOD{i}'
            report[key] = supports(tree,bpy.data.objects[key],level)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'contacts.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    if '--light-test' in sys.argv:
        light_test()
    assert not any(row['loose'] for row in report.values()), 'Disconnected fittings'


def light_test():
    """Matched technical controls, in the local frame. No water or world edits."""
    # Mirror the assembled UE frame for a right-handed camera. Inspect
    # the wall on the right, exactly as it is approached in the editor.
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            obj.scale.y *= -1
    folder = OUT/'fit'
    folder.mkdir(exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    scene.cycles.max_bounces = 1
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 896
    scene.render.resolution_y = 504
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world = bpy.data.worlds.new('Control')
    scene.world.color = (.42,.52,.67)
    scene.view_settings.view_transform = 'AgX'
    bpy.ops.object.light_add(type='SUN')
    light = bpy.context.object
    light.data.energy = 3.2
    bpy.ops.object.camera_add()
    scene.camera = camera = bpy.context.object
    camera.data.clip_start = .04
    camera.data.clip_end = 200
    setups = dict(
        entry=((44.3,-1.23,1.53),(49.25,0,1.95),25),
        gallery=((39.8,-6.2,5.5),(52.5,0,9.79),43),
        outlet=((34.6,-.36,1.55),(33.,2.15,.84),27),
        flank=((61.,-15.,1.16),(48.,-.92,.97),25),
        walk=((23.,-.27,1.64),(46.,.24,2.52),18),
        guard=((29.,-.78,1.42),(31.73,-3.11,.63),29),
        wall=((35.,9.,.25),(33.,2.75,.41),26),
        far=((-6.,-.42,1.59),(52.5,0,4.),29))
    for key,(eye,at,lens) in setups.items():
        camera.location = (eye[0],-eye[1],eye[2])
        target = Vector((at[0],-at[1],at[2]))
        camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.lens = lens
        for variant in ('before','after','cross'):
            bpy.data.collections['Felgueiras details LOD0'].hide_render = variant == 'before'
            sun = (3,-4,-4) if variant == 'cross' else (3,4,-5)
            light.rotation_euler = Vector(sun).to_track_quat('-Z','Y').to_euler()
            scene.render.filepath = str(folder/f'{key}_{variant}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    inspect()
