"""Build only the W2 static mesh. No shared material changes or level saves."""
from pathlib import Path
import gzip
import json
import unreal as ue

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'Assets/Environments/PortoW2'
ENV = '/Game/Pryors/Environments/'
TARGET = ENV+'Interiors/PortoW2/SM_W2_Shell'
MATERIALS = {k: ENV+'Electronics/M_ES_'+k for k in ('stone','floor','wall','lamp','ivory','glass')}
MATERIALS.update(light=ENV+'Electronics/M_ES_tube', roof=ENV+'Pharmacy/MI_Pharmacy_roof')
lib = ue.EditorAssetLibrary
groups = json.loads(gzip.decompress((SRC/'geometry.json.gz').read_bytes()))
assert groups.keys()==MATERIALS.keys()
mesh = ue.DynamicMesh()
finishes = []
for slot,(key,rows) in enumerate(groups.items()):
    material = lib.load_asset(MATERIALS[key])
    assert material, key
    finishes.append(material)
    buf = ue.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [ue.Vector(x,y,z) for x,y,z,u,v in rows]
    buf.uv0 = [ue.Vector2D(u,v) for x,y,z,u,v in rows]
    buf.triangles = [ue.IntVector(j,j+1,j+2) for j in range(0,len(rows),3)]
    mesh.append_buffers_to_mesh(buf,slot)
mesh.set_per_face_normals()
ok = ue.GeometryScriptOutcomePins.SUCCESS
if lib.does_asset_exist(TARGET):
    asset = lib.load_asset(TARGET)
else:
    opts = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_collision = False
    asset,result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,TARGET,opts)
    assert asset and result==ok
opts = ue.GeometryScriptCopyMeshToAssetOptions()
opts.replace_materials = True
opts.new_materials = finishes
opts.new_material_slot_names = list(groups)
_,result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,ue.GeometryScriptMeshWriteLOD())
assert result==ok
asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
bounds = asset.get_bounding_box()
ue.log(f'W2 BOUNDS {bounds.min} {bounds.max}')
assert abs(bounds.max.x-2050)<1 and abs(bounds.min.x+2050)<1 and abs(bounds.max.y-2701.31)<1 and abs(bounds.min.z+172)<1
assert asset.get_num_triangles(0)>12500 and all(asset.get_material(i) for i in range(len(groups)))
assert lib.save_loaded_asset(asset,False)
ue.log(f'W2 IMPORT PASS triangles={asset.get_num_triangles(0)} slots={len(groups)}')
