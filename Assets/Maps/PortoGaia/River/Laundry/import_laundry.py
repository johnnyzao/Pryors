"""Rebuild only the three static meshes and their shared textile atlas."""
import json
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
sys.path[:0] = [str(HERE), str(ROOT/'Tools')]
from laundry import ART, SITES
from porto_bridge_materials import CHANNELS, assets, edit, tools

SOURCE = HERE/'Models'
DEST = ART.rstrip('/')


def material():
    name = 'M_Laundry'
    if assets.does_asset_exist(ART+name):
        mat = assets.load_asset(ART+name)
        edit.delete_all_material_expressions(mat)
    else:
        mat = tools.create_asset(name, DEST, u.Material, u.MaterialFactoryNew())
    mat.set_editor_property('two_sided', True)
    prop = u.MaterialProperty
    for i,(stem,connections) in enumerate([
        ('BaseColor', [('RGB', prop.MP_BASE_COLOR)]),
        ('DX', [('RGB', prop.MP_NORMAL)]),
        ('ORM', [('R', prop.MP_AMBIENT_OCCLUSION), ('G', prop.MP_ROUGHNESS), ('B', prop.MP_METALLIC)])]):
        task = u.AssetImportTask()
        task.filename = str(SOURCE/(stem+'.png'))
        task.destination_path = DEST
        task.automated = True
        task.replace_existing = True
        tools.import_asset_tasks([task])
        tex = assets.load_asset(task.imported_object_paths[0])
        compression,sampler = CHANNELS[stem.lower()]
        tex.set_editor_property('compression_settings', compression)
        tex.set_editor_property('srgb', i==0)
        tex.set_editor_property('flip_green_channel', False)
        assert assets.save_loaded_asset(tex, False)
        node = edit.create_material_expression(mat, u.MaterialExpressionTextureSample, -480, i*300)
        node.set_editor_property('texture', tex)
        node.set_editor_property('sampler_type', sampler)
        for pin,target in connections:
            assert edit.connect_material_property(node, pin, target)
    edit.set_material_usage(mat, u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    return mat


def build(variants=False):
    from city_lines import NEW
    source = HERE/'Variants' if variants else SOURCE
    data = json.loads((source/'kit.json').read_text())
    normals = json.loads((source/'normals.json').read_text())
    expected = NEW if variants else {s[2] for s in SITES.values()}
    assert set(data) == set(normals) == expected
    mat = assets.load_asset(ART+'M_Laundry') if variants else material()
    assert mat
    for name,faces in data.items():
        mesh = u.DynamicMesh()
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [u.Vector(x*100,y*100,z*100) for tri,_ in faces for x,y,z in tri]
        buf.uv0 = [u.Vector2D(*uv) for _,uvs in faces for uv in uvs]
        buf.normals = [u.Vector(*n) for tri in normals[name] for n in tri]
        buf.triangles = [u.IntVector(j,j+1,j+2) for j in range(0,len(faces)*3,3)]
        mesh.append_buffers_to_mesh(buf,0)
        path = ART+'SM_'+name
        if assets.does_asset_exist(path):
            asset = assets.load_asset(path)
            opts = u.GeometryScriptCopyMeshToAssetOptions()
            opts.replace_materials = True
            opts.new_materials = [mat]
            opts.new_material_slot_names = ['Laundry']
            _,result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opts,u.GeometryScriptMeshWriteLOD())
        else:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_collision = False
            asset,result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
        assert asset and result == u.GeometryScriptOutcomePins.SUCCESS
        asset.set_material(0,mat)
        assert asset.get_num_triangles(0) == len(faces), (name,asset.get_num_triangles(0),len(faces))
        assert assets.save_loaded_asset(asset,False)
        u.log(f'PORTO29 imported {name} {len(faces)}')


if __name__ == '__main__':
    build()
