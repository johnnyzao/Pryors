"""Import only Porto 23. Call build() from the queued installer."""
import gzip
import json
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[4]/'Tools'))
import porto_bridge_materials as dock

DEST = '/Game/Pryors/Art/PortoGaia/Stadium'
D2 = '/Game/Pryors/Environments/Interiors/PortoD2/'
assets,edit = dock.assets,dock.edit
sub = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
assert sub

def build():
    levels,boxes = json.loads(gzip.decompress((HERE/'Grand.json.gz').read_bytes()))
    slots = list(levels[0])
    assert slots == ['Concrete','stone','steel','lamp','glass','navy','ivory','Grass']
    assert len(levels) == 3 and all(list(level)==slots for level in levels)
    materials = [assets.load_asset('/Game/Pryors/Art/PortoGaia/CasaDaMusica/M_CasaDaMusicaConcrete') if slot=='Concrete' else assets.load_asset(
        '/Game/Pryors/Environments/Pipas/MI_Pipas_Grass' if slot=='Grass' else D2+'M_Bridge_'+slot)
        for slot in slots]
    assert all(materials),materials
    path = DEST+'/SM_StadiumGrand'
    asset = assets.load_asset(path) if assets.does_asset_exist(path) else None
    counts = []
    for idx,level in enumerate(levels):
        mesh = u.DynamicMesh()
        for slot,data in level.items():
            buf = u.GeometryScriptSimpleMeshBuffers()
            buf.vertices = [u.Vector(*data[i:i+3]) for i in range(0,len(data),8)]
            buf.normals = [u.Vector(*data[i:i+3]) for i in range(3,len(data),8)]
            buf.uv0 = [u.Vector2D(*data[i:i+2]) for i in range(6,len(data),8)]
            buf.triangles = [u.IntVector(j,j+2,j+1) for j in range(0,len(data)//8,3)]
            mesh.append_buffers_to_mesh(buf,slots.index(slot))
        counts.append(mesh.get_triangle_count())
        if not asset:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_collision = False
            asset,result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
            assert asset and result == u.GeometryScriptOutcomePins.SUCCESS
        opts,target = u.GeometryScriptCopyMeshToAssetOptions(),u.GeometryScriptMeshWriteLOD()
        opts.replace_materials,opts.new_materials,opts.new_material_slot_names = True,materials,slots
        target.lod_index = idx
        _,result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,target)
        assert result == u.GeometryScriptOutcomePins.SUCCESS
    assert sub.set_lod_screen_sizes(asset,[1.,.47,.19]) and sub.get_lod_count(asset)==3
    shapes = []
    for x,y,z,X,Y,Z,*angle in boxes:
        shape = u.KBoxElem()
        for key,value in dict(rotation=u.Rotator(yaw=angle[0] if angle else 0.),center=u.Vector((x+X)/2,(y+Y)/2,(z+Z)/2),x=X-x,y=Y-y,z=Z-z).items():
            shape.set_editor_property(key,value)
        shapes.append(shape)
    body = asset.get_editor_property('body_setup')
    agg = body.get_editor_property('agg_geom')
    agg.set_editor_property('box_elems',shapes)
    agg.set_editor_property('convex_elems',[])
    body.set_editor_property('agg_geom',agg)
    assert assets.save_loaded_asset(asset,False)
    got = [asset.get_num_triangles(i) for i in range(3)]
    assert got==counts,(got,counts)
    bounds = asset.get_bounding_box()
    expected = ((bounds.min,(-3300,-3900,-500)),(bounds.max,(3300,3900,None)))
    for corner, dimensions in expected:
        for value, target in zip((corner.x,corner.y,corner.z),dimensions):
            assert target is None or abs(value-target)<.2, bounds
    assert bounds.max.z > 2600, bounds
    assert len(body.get_editor_property('agg_geom').get_editor_property('box_elems')) == len(boxes)
    u.log(f'PORTO23 GRAND IMPORT PASS lod={got} boxes={len(shapes)} bounds={bounds}')
    return asset



