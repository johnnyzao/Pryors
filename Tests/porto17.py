"""Run in Blender background mode. Check actual interchange files without exporting."""
import bpy
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'Assets/Maps/PortoGaia/Tram213'
sys.path.insert(0,str(root/'Tools'))
sys.dont_write_bytecode=True
import porto_squares, porto_square_north
tris=next(row[-1] for row in porto_squares.sites() if row[0]==3)
samples=[porto_square_north._height(tris,x*.5,19.5+y*.5) for x in range(-21,22) for y in range(-6,7)]
assert min(samples)>44.99 and max(samples)<45.01
print('Batalha elevations',len(samples),min(samples),max(samples))
last=15000
for lod in ('','_LOD1','_LOD2'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(src/f'SM_Tram213{lod}.fbx'))
    obj,=bpy.context.scene.objects
    mesh=obj.data
    assert all(abs(a-b)<.002 for a,b in zip(obj.dimensions,(17.4,obj.dimensions.y,5.85)))
    assert 2.7<obj.dimensions.y<3
    assert len(mesh.uv_layers)==1 and all(0<x<1 for l in mesh.uv_layers.active.data for x in l.uv)
    assert [m.name for m in mesh.materials]==(['Tram213'] if lod=='_LOD2' else ['Tram213','ShopGlass'])
    count=len(mesh.loop_triangles)
    assert 0<count<last
    last=count
    print('FBX verified',obj.name,count)
