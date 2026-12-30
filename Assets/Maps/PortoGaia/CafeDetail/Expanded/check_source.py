"""Reopen the delivered Blender sources and their FBX files, check size and material slots."""
from pathlib import Path
import bpy,json,math,sys
D=Path(__file__).resolve().parent
for site,name in [('CafeVilar','SM_CafeVilar'),('Tavern','SM_Porto27_Tavern')]:
    bpy.ops.wm.open_mainfile(filepath=str(D/(site+'.blend')))
    meta=json.loads((D/(site+'.json')).read_bytes())
    for i in bpy.data.images:
        if i.source=='FILE' and not i.packed_file:
            assert Path(bpy.path.abspath(i.filepath)).is_file(),i.filepath
    dims=[]
    for j,count in enumerate(meta['triangles']):
        obj=bpy.data.objects[name+('_LOD'+str(j) if j else '')]
        mesh=obj.data
        dims.append(tuple(obj.dimensions))
        assert len(mesh.loop_triangles)==count
        assert all(m.name in meta['materials'] for m in mesh.materials)
        assert all(math.isfinite(v) for vert in mesh.vertices for v in vert.co)
        if all(len(p.vertices)<=4 for p in mesh.polygons):
            mesh.calc_tangents()
            bad={l.vertex_index for l in mesh.loops if l.tangent.length<.9}
            print('Invalid',len(bad),[tuple(mesh.vertices[v].co) for v in bad][:12])
            assert not bad
        assert all(math.isfinite(t) for u in mesh.uv_layers[0].data for t in u.uv)
        print(site,j,dims[-1],len(mesh.loop_triangles),len(mesh.materials))
    for j,count in enumerate(meta['triangles']):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        k=name+('_LOD'+str(j) if j else '')
        bpy.ops.import_scene.fbx(filepath=str(D/(k+'.fbx')),use_image_search=False)
        o=bpy.data.objects[k]
        print('Reimport',k,tuple(o.dimensions),len(o.data.loop_triangles),len(o.data.materials))
        assert math.dist(o.dimensions,dims[j])<.001
        assert count==len(o.data.loop_triangles)
        names=[m.name.split('.')[0] for m in o.data.materials]
        assert all(m in meta['materials'] for m in names)
        if not j:assert set(names)==set(meta['materials']),(names,set(meta['materials'])-set(names))
        if not j and site=='Tavern':assert any(k.startswith('UCX_') for k in bpy.data.objects.keys())
print('PASS final source and FBX')

