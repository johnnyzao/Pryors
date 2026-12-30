"""Stadium footpath. The city installer owns placement and map saving."""
import gzip
import json
import math
from pathlib import Path


HERE = Path(__file__).resolve().parent
PATH = '/Game/Pryors/Art/PortoGaia/Stadium/SM_StadiumApron'
ORIGIN = (48800., -54100., 4505.)
YAW = -33.
RADII = (33., 39.)
MATERIALS = {
    'Setts': '/Game/Pryors/Environments/Ground/M_Ground_Setts',
    'Granite': '/Game/Pryors/Environments/Pharmacy/MI_Pharmacy_granite',
    'Border': '/Game/Pryors/Environments/Porto14/M_CM_Porto14_granite',
}
SEGMENTS = 128
WIDTH = 4.50


def local(i, offset):
    """Local metres at a Grand perimeter vertex plus a horizontal normal offset."""
    angle = math.tau * (i % SEGMENTS) / SEGMENTS
    c, s = math.cos(angle), math.sin(angle)
    nx, ny = c / RADII[0], s / RADII[1]
    norm = math.hypot(nx, ny)
    return RADII[0]*c + offset*nx/norm, RADII[1]*s + offset*ny/norm


def world(x, y):
    """Local metres to terrain metres with the rotation used in the map."""
    angle = math.radians(YAW)
    c, s = math.cos(angle), math.sin(angle)
    return ORIGIN[0]/100 + x*c - y*s, ORIGIN[1]/100 + x*s + y*c


def build(ue):
    """Build the static mesh and retain its exact walkable triangle collision."""
    assets = ue.EditorAssetLibrary
    rows = json.loads(gzip.decompress((HERE/'Apron.json.gz').read_bytes()))
    assert list(rows) == list(MATERIALS)
    materials = [assets.load_asset(path) for path in MATERIALS.values()]
    assert all(materials), materials
    mesh = ue.DynamicMesh()
    for slot, data in enumerate(rows.values()):
        assert data and len(data) % 24 == 0
        buf = ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [ue.Vector(*data[i:i+3]) for i in range(0, len(data), 8)]
        buf.normals = [ue.Vector(*data[i:i+3]) for i in range(3, len(data), 8)]
        buf.uv0 = [ue.Vector2D(*data[i:i+2]) for i in range(6, len(data), 8)]
        buf.triangles = [ue.IntVector(j, j+2, j+1) for j in range(0, len(data)//8, 3)]
        mesh.append_buffers_to_mesh(buf, slot)
    ok = ue.GeometryScriptOutcomePins.SUCCESS
    if assets.does_asset_exist(PATH):
        asset = assets.load_asset(PATH)
        assert asset
    else:
        settings = ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        settings.enable_collision = False
        asset, result = ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, PATH, settings)
        assert asset and result == ok
    opts = ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials = True
    opts.new_materials, opts.new_material_slot_names = materials, list(rows)
    _, result = ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh, asset, opts, ue.GeometryScriptMeshWriteLOD())
    assert result == ok
    body = asset.get_editor_property('body_setup')
    flag = ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    body.set_editor_property('collision_trace_flag', flag)
    assert assets.save_loaded_asset(asset, False)
    assert asset.get_num_triangles(0) == mesh.get_triangle_count()
    assert asset.get_editor_property('body_setup').get_editor_property('collision_trace_flag') == flag
    ue.log(f'PORTO23 APRON PASS triangles={mesh.get_triangle_count()} origin={ORIGIN} yaw={YAW}')
    return asset
