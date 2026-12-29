"""Read-only validation of the exported FBX files, using Blender."""
from pathlib import Path
import bpy, json, math
from mathutils import Vector
D=Path(__file__).resolve().parent
data=json.loads((D/'manifest.json').read_text())
for lod,count in enumerate(data['triangles']):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name='SM_Porto27_Tavern'+('_LOD'+str(lod) if lod else '')
    bpy.ops.import_scene.fbx(filepath=str(D/(name+'.fbx')))
    obj=bpy.data.objects[name]
    m=obj.data
    assert len(m.loop_triangles)==count
    assert len(m.uv_layers)==1
    assert not lod or all(x.name in data['materials'] for x in m.materials)
    uv=m.uv_layers.active.data
    for tri in m.loop_triangles:
        a,b,c=(uv[i].uv for i in tri.loops)
        assert abs((b-a).cross(c-a))>1.e-10,tri.index
    for v in m.vertices:
        x,y,z=obj.matrix_world @ v.co * 100
        assert -1050<x<1050 and 0<-y<2000 and -57<z<1802,(x,y,z)
    if not lod:
        assert len(bpy.data.objects['UCX_'+name+'_00'].data.vertices)==6
    print('PORTO27 PASS',lod,len(m.loop_triangles),len(m.materials))
