"""Import the gallery only, without modifying the level or terrain."""
from pathlib import Path
import gzip
import json
import unreal as ue

ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'Assets/Environments/PortoA1'
BASE='/Game/Pryors/Environments/'
DEST=BASE+'Interiors/PortoA1'
lib=ue.EditorAssetLibrary
edit=ue.MaterialEditingLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
mp=ue.MaterialProperty
shared=dict(stone='PortoBridge/M_Bridge_Granite',lamp='PortoBridge/M_Bridge_Iron',
    wall='Interiors/CornerMarket/M_CM_Architecture_MarketRender',
    ivory='Interiors/CornerMarket/M_CM_Architecture_MarketRender',
    Pane='Pharmacy/M_Pharmacy_Glass',Light='Pharmacy/M_Pharmacy_Tube',
    M_StreetFurniture='Interiors/M_StreetFurniture')
colors=dict(Grout=(.12,.11,.09),Bronze=(.26,.125,.045),Brass=(.42,.25,.1),
    Patina=(.085,.133,.107),Petrol=(.028,.071,.069),Ink=(.025,.023,.02),
    Oxide=(.185,.053,.027),Clay=(.32,.09,.045),glass=(.045,.085,.11))

def save(a):
    assert lib.save_loaded_asset(a,False),a

def material(key):
    if key in shared:
        a=lib.load_asset(BASE+shared[key])
        assert a,key
        return a
    name='M_A1_'+key
    path=DEST+'/'+name
    if lib.does_asset_exist(path):
        return lib.load_asset(path)
    m=tools.create_asset(name,DEST,ue.Material,ue.MaterialFactoryNew())
    def node(cls,prop,val,slot,y):
        e=edit.create_material_expression(m,cls,-320,y)
        e.set_editor_property(prop,val)
        assert edit.connect_material_property(e,'RGB' if cls==ue.MaterialExpressionTextureSample else '',slot)
    if key in ('Oil','Living'):
        texture=lib.load_asset(DEST+'/Paintings' if key=='Oil' else BASE+'Homes/T_HomeLiving_BaseColor')
        assert texture,key
        node(ue.MaterialExpressionTextureSample,'texture',texture,mp.MP_BASE_COLOR,0)
    else:
        node(ue.MaterialExpressionConstant3Vector,'constant',ue.LinearColor(*colors[key],1),mp.MP_BASE_COLOR,0)
    metal=key in ('Bronze','Brass','Patina')
    node(ue.MaterialExpressionConstant,'r',.35 if metal else .72,mp.MP_ROUGHNESS,330)
    if metal:
        node(ue.MaterialExpressionConstant,'r',.74,mp.MP_METALLIC,460)
    edit.recompile_material(m)
    save(m)
    return m

def create(part,groups):
    mesh=ue.DynamicMesh()
    mats=[]
    for slot,(key,data) in enumerate(groups.items()):
        mats.append(material(key))
        for start in range(0,len(data),24000):
            rows=data[start:start+24000]
            buf=ue.GeometryScriptSimpleMeshBuffers()
            buf.vertices=[ue.Vector(*r[:3]) for r in rows]
            buf.normals=[ue.Vector(*r[5:]) for r in rows]
            buf.uv0=[ue.Vector2D(*r[3:5]) for r in rows]
            buf.triangles=[ue.IntVector(j,j+1,j+2) for j in range(0,len(rows),3)]
            mesh.append_buffers_to_mesh(buf,slot)
    path=DEST+'/SM_A1'+part
    ok=ue.GeometryScriptOutcomePins.SUCCESS
    if lib.does_asset_exist(path):
        a=lib.load_asset(path)
    else:
        opts=ue.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision=False
        a,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opts)
        assert a and result==ok
    opts=ue.GeometryScriptCopyMeshToAssetOptions()
    opts.replace_materials=True
    opts.new_materials=mats
    opts.new_material_slot_names=list(groups)
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,a,opts,ue.GeometryScriptMeshWriteLOD())
    assert result==ok
    body=a.get_editor_property('body_setup')
    if part=='Ramp':
        body.set_editor_property('collision_trace_flag',ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    else:
        boxes=[]
        for name,x,y,z,w,d,h in json.loads((SRC/'collision.json').read_text()):
            elem=ue.KBoxElem()
            elem.set_editor_property('center',ue.Vector(-100*y,-100*x,100*z))
            for k,v in zip('xyz',(d,w,h)):
                elem.set_editor_property(k,100*v)
            boxes.append(elem)
        agg=body.get_editor_property('agg_geom')
        agg.set_editor_property('box_elems',boxes)
        agg.set_editor_property('convex_elems',[])
        body.set_editor_property('agg_geom',agg)
    save(a)
    assert a.get_num_triangles(0)>.95*mesh.get_triangle_count()
    assert all(a.get_material(i) for i in range(len(mats)))
    ue.log(f'A1 {part} triangles={a.get_num_triangles(0)} slots={len(mats)} bounds={a.get_bounding_box()}')

if not lib.does_asset_exist(DEST+'/Paintings'):
    task=ue.AssetImportTask()
    task.filename=str(SRC/'Paintings.png')
    task.destination_path=DEST
    task.automated=True
    task.save=True
    tools.import_asset_tasks([task])
    assert task.imported_object_paths
with gzip.open(SRC/'geometry.json.gz','rt') as stream:
    for part,groups in json.load(stream).items():
        create(part,groups)
ue.log('A1 IMPORT PASS')
