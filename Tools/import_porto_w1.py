"""Import the fitted W1 only. Never save a world or another site's packages."""
from pathlib import Path
import gzip,json
import unreal as ue

ROOT=Path(__file__).resolve().parents[1]
LIB=ue.EditorAssetLibrary
ENV='/Game/Pryors/Environments/'
TARGET=ENV+'Interiors/PortoW1/'
PH=ENV+'Pharmacy/'
MATERIALS={n:PH+'MI_Pharmacy_'+k for n,k in dict(floor='floor',stone='granite',ivory='paint',wall='render',oak='wood',lamp='iron',granite='granite',ink='iron',roof='roof',boards='boards').items()}
MATERIALS.update(strip=PH+'M_Pharmacy_Tube',pane=ENV+'Interiors/M_ShopGlass',glass=ENV+'Interiors/CornerMarket/M_CM_Architecture_MarketGlass')
for n in ['M_ShopFurniture','M_ShopGlass','M_YardProps','M_SteelProps']:
    MATERIALS[n]=ENV+'Interiors/'+n
for n in ['KA47','R38','MX7','GR12']:
    MATERIALS['M_'+n]='/Game/Pryors/Equipment/Weapons/'+n+'/M_'+n

def props(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def build(part,slots,boxes):
    mesh=ue.DynamicMesh()
    materials=[]
    for slot,(name,points) in enumerate(slots.items()):
        mat=LIB.load_asset(MATERIALS[name])
        assert mat,name
        materials.append(mat)
        for start in range(0,len(points),18000):
            chunk=points[start:start+18000]
            buf=ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[ue.Vector(*p[:3]) for p in chunk]
            buf.uv0=[ue.Vector2D(*p[3:]) for p in chunk]
            buf.triangles=[ue.IntVector(j,j+1,j+2) for j in range(0,len(chunk),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    mesh.set_per_face_normals()
    path=TARGET+'SM_W1_'+part
    ok=ue.GeometryScriptOutcomePins.SUCCESS
    if LIB.does_asset_exist(path):
        asset=LIB.load_asset(path)
    else:
        opt=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_collision=False
        asset,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
        assert asset and result==ok,part
    opt=ue.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=materials
    opt.new_material_slot_names=list(slots)
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,ue.GeometryScriptMeshWriteLOD())
    assert result==ok
    body=asset.get_editor_property('body_setup')
    if part=='Building':
        shapes=[props(ue.KBoxElem(),center=ue.Vector(100*x,100*y,100*z),x=100*w,y=100*d,z=100*h) for x,y,z,w,d,h in boxes]
        props(body,agg_geom=props(body.get_editor_property('agg_geom'),box_elems=shapes,convex_elems=[]))
    if part=='Entry':
        props(body,collision_trace_flag=ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert LIB.save_loaded_asset(asset,False)
    assert all(asset.get_material(i) for i in range(len(slots)))
    ue.log(f'W1_IMPORTED {part} triangles={asset.get_num_triangles(0)} slots={len(slots)} bounds={asset.get_bounding_box()}')
with gzip.open(ROOT/'Assets/Environments/PortoW1/geometry.json.gz','rt') as f:
    data=json.load(f)
for part,slots in data['groups'].items():build(part,slots,data['boxes'])
ue.log('W1_IMPORT_PASS')

# The check opens PortoGaia in this editor only. It never writes the map.
check=ROOT/'Tests/porto_w1_editor.py'
exec(compile(check.read_text(),str(check),'exec'),{'__file__':str(check)})
