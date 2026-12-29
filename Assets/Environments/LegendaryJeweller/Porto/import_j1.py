"""UE 5.9 -ExecutePythonScript. Build only the review shop. No global material edits."""
from pathlib import Path
import sys
import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import gallery as shop

target='/Game/Pryors/Environments/LegendaryJeweller/SM_PortoJ1'
assets=ue.EditorAssetLibrary
subsystem=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
slots=list(shop.MATS)
materials=[]
for m in shop.MATS.values():
    parent='Environments/Interiors' if m in ('M_SteelProps','M_ShopGlass') else 'Art/Town'
    material=assets.load_asset('/Game/Pryors/'+parent+'/'+m)
    assert material,m
    materials.append(material)

asset=assets.load_asset(target) if assets.does_asset_exist(target) else None
ok=ue.GeometryScriptOutcomePins.SUCCESS
expected=[]
for level in range(3):
    parts,boxes=shop.make(level)
    mesh=ue.DynamicMesh()
    for slot, data in parts.items():
        b=ue.GeometryScriptSimpleMeshBuffers()
        b.vertices=[ue.Vector(*p[:3]) for p in data]
        b.normals=[ue.Vector(*p[3:6]) for p in data]
        if slot=='Light':
            b.uv0=[ue.Vector2D(1.,.84)]*len(data)
            b.uv1=[ue.Vector2D(.56,.5)]*len(data)
        else:
            b.uv0=[ue.Vector2D(*p[6:]) for p in data]
            b.uv1=[ue.Vector2D(0.,0.)]*len(data)
        b.triangles=[ue.IntVector(i,i+2,i+1) for i in range(0,len(data),3)]
        mesh.append_buffers_to_mesh(b,slots.index(slot))
    expected.append(mesh.get_triangle_count())
    if not asset:
        c=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        c.enable_collision=False
        asset,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,target,c)
        assert asset and result==ok
    opt=ue.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=materials
    opt.new_material_slot_names=slots
    lod=ue.GeometryScriptMeshWriteLOD()
    lod.lod_index=level
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,lod)
    assert result==ok
assert subsystem.set_lod_screen_sizes(asset,[1.,.46,.17])
shapes=[]
for x,y,z,w,d,h in boxes:
    shape=ue.KBoxElem()
    for key,value in dict(center=ue.Vector(x,y,z),x=w,y=d,z=h).items():
        shape.set_editor_property(key,value)
    shapes.append(shape)
body=asset.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
agg.set_editor_property('box_elems',shapes)
agg.set_editor_property('convex_elems',[])
body.set_editor_property('agg_geom',agg)
assert assets.save_loaded_asset(asset,only_if_is_dirty=False)
got=[asset.get_num_triangles(i) for i in range(3)]
assert all(b*.975 <= a <= b for a,b in zip(got,expected)), (got,expected)
assert subsystem.get_lod_count(asset)==3
assert len(shapes)==len(shop.make(0)[1]) and len(asset.get_editor_property('static_materials'))==len(slots)
ue.log(f'PORTO_J1 IMPORT PASS triangles={got} boxes={len(shapes)} slots={len(slots)}')
