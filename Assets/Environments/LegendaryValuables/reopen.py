"""Verify the standalone glTFs without the .blend or local texture links."""
import bpy, json
from pathlib import Path
from mathutils import Vector
D=Path(__file__).parent.resolve()
manifest=json.loads((D/'fbx/triangles.json').read_text())
report={}
for lod in range(3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source=D/f'SM_Valuables_LOD{lod}.glb'
    bpy.ops.import_scene.gltf(filepath=str(source))
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    assert len(objects)==4
    for part in ('Case','Ring','Watch','Necklace'):
        o=objects[f'SM_Valuables_{part}_LOD{lod}']
        assert len(o.material_slots)==1 and len(o.data.uv_layers)==1
        assert o.location.length<.00001
        images=[k.image for k in o.active_material.node_tree.nodes if k.type=='TEX_IMAGE']
        assert len({im.name for im in images if im and im.packed_file})==3
        coords=[o.matrix_world @ Vector(p)*100 for p in o.bound_box]
        lo=[round(min(v[i] for v in coords),4) for i in range(3)]
        hi=[round(max(v[i] for v in coords),4) for i in range(3)]
        print(o.name,lo,hi)
        assert 0<=lo[2]<hi[2]<=24.16 and -15.01<=lo[1]<hi[1]<=15.01 and -9.61<=lo[0]<hi[0]<=14.1
        assert len(o.data.polygons)==manifest[f'SM_Valuables_{part}_L{lod}']
        if part=='Case':assert lo[2]==0 and hi[1]-lo[1]==30 and 23<hi[2]<24.16
        if part=='Watch':assert lo[1]>5
        if part=='Necklace':assert hi[1]<-4
        report[o.name]=dict(lower=lo,upper=hi,triangles=len(o.data.polygons))
(D/'reopen.json').write_text(json.dumps(report,indent=2))
print('PASS: standalone files, pivots, bounds, materials, UVs and counts')
