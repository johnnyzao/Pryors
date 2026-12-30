"""Reopen the complete large Bolhão and test the three exports in Blender."""
from pathlib import Path
import bpy,json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
D=ROOT/'Assets/Maps/PortoGaia/MarketsDetail'
OUT=ROOT/'output/porto-marketsdetail-team29'
sys.path.insert(0,str(D))
sys.dont_write_bytecode=True
import detail_markets
data=json.loads((HERE/'bolhao_large.json').read_bytes())
raw=json.loads((D/'markets.json').read_bytes())
raw['scales']['10']=data['scale']
detail_markets._spec=lambda:raw
import inspect_fit as check
parts=json.loads((HERE/'large_detail.json').read_bytes())
report={}
bpy.ops.wm.open_mainfile(filepath=str(HERE/'BolhaoLargeDetail.blend'))
with bpy.data.libraries.load(str(HERE/'BolhaoLarge.blend'),link=False) as (src,dst):
    dst.objects=[data['mesh']]
shell,=dst.objects
bpy.context.collection.objects.link(shell)
tree=check.surface(shell)
for image in bpy.data.images:
    if image.source=='FILE' and image.users:
        assert Path(bpy.path.abspath(image.filepath)).is_file(),image.filepath
for name,spec in parts.items():
    obj=bpy.data.objects[name]
    check.inspect(name,spec,obj)
    stats=check.connected(obj,tree,10)
    assert not stats['detached'] and not stats['overlapping_assemblies'],(name,stats)
    report[name]=stats
triangles=[]
for name,spec in parts.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(HERE/(name+'.fbx')),use_image_search=False)
    ob,=bpy.data.objects
    tri,stats=check.inspect(name,spec,ob)
    report[name].update(stats)
    triangles.append(tri)
report['sweeps']=check.check_paths(10,np.concatenate(triangles))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(HERE/(data['mesh']+'.fbx')),use_image_search=False)
mesh=bpy.data.objects[data['mesh']].data
assert len(mesh.loop_triangles)==data['triangles']
assert len(bpy.data.objects)==1+data['hulls']
assert all(ob.name==data['mesh'] or ob.name.startswith('UCX_'+data['mesh']+'_') for ob in bpy.data.objects)
assert {m.name for m in mesh.materials}==set(data['materials'])
coords=np.array([v.co[:] for v in mesh.vertices])
tri=coords[np.array([f.vertices[:] for f in mesh.loop_triangles])]
a,b,c=(tri*data['scale']).transpose(1,0,2)
area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
assert area.min()>1e-10
uv=np.array([loop.uv[:] for loop in mesh.uv_layers[0].data])
a,b,c=uv[np.array([f.loops[:] for f in mesh.loop_triangles])].transpose(1,0,2)
scale=[3,1.5,.8,2,1,1,1.6,1.6,1,1.5,1,1,1,1]
tile=np.array([scale[f.material_index] for f in mesh.loop_triangles])
density=np.abs(np.linalg.det(np.stack([b-a,c-a],axis=1)))*.5*tile**2/area
assert np.allclose(density,1,atol=.012),(density.min(),density.max())
report['shell']=dict(triangles=len(tri),materials=len(mesh.materials),hulls=len(bpy.data.objects)-1,
                      max_uv_area_error=float(abs(density-1).max()))
print(json.dumps(report,indent=2))
(OUT/'large_geometry.json').write_text(json.dumps(report,indent=2))
