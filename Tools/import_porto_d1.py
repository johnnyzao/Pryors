"""Import only D1 packages into the existing cooked Interiors tree."""
import gzip
import json
from pathlib import Path
import unreal as u

ROOT=Path(__file__).resolve().parents[1]
LIB=u.EditorAssetLibrary
DEST='/Game/Pryors/Environments/Interiors/PortoD1/'
SM=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
aliases={'slate':'navy','black':'ink','rust':'cognac','leather':'cognac','petrol':'sea','mint':'sage','canvas':'sand','lagoon':'sea'}
hall={'stone':'granite','wall':'plaster','lamp':'iron','DisplayGlass':'Glass','ivory':'render','glass':'fascia','gate':'roof','light':'Tube','steel':'steel'}

def material(key,building):
    if building:
        name=hall[key]
        path='/Game/Pryors/Environments/Pharmacy/'+('M_' if name in ('Glass','Tube') else 'MI_')+'Pharmacy_'+name
    else:
        path='/Game/Pryors/Equipment/MI_Equip_'+aliases.get(key,key)
    asset=LIB.load_asset(path)
    assert asset,path
    return asset

def props(obj,**attrs):
    for k,v in attrs.items():obj.set_editor_property(k,v)
    return obj

def build(name,groups):
    building=name=='Hall'
    mesh=u.DynamicMesh()
    finishes=[]
    for slot,(key,rows) in enumerate(groups.items()):
        finishes.append(material(key,building))
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(*r[:3]) for r in rows]
        buf.normals=[u.Vector(*r[3:6]) for r in rows]
        buf.uv0=[u.Vector2D(*r[6:]) for r in rows]
        buf.triangles=[u.IntVector(j,j+1,j+2) for j in range(0,len(rows),3)]
        mesh.append_buffers_to_mesh(buf,slot)
    path=DEST+'SM_D1_'+name
    if LIB.does_asset_exist(path):
        asset=LIB.load_asset(path)
    else:
        opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opt.enable_collision=False
        asset,outcome=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,opt)
        assert asset and outcome==u.GeometryScriptOutcomePins.SUCCESS
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=finishes
    opt.new_material_slot_names=list(groups)
    _,outcome=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,u.GeometryScriptMeshWriteLOD())
    assert outcome==u.GeometryScriptOutcomePins.SUCCESS
    if building:
        asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    else:
        opts=props(u.StaticMeshReductionOptions(),auto_compute_lod_screen_size=False,reduction_settings=[
            props(u.StaticMeshReductionSettings(),percent_triangles=p,screen_size=s) for p,s in [(1.,1.),(.45,.065),(.2,.022)]])
        assert SM.set_lods(asset,opts)==3
    assert asset.get_num_triangles(0)>0 and all(asset.get_material(i) for i in range(len(groups)))
    assert LIB.save_loaded_asset(asset,False)
    u.log(f'D1 IMPORT {name} triangles={asset.get_num_triangles(0)} slots={len(groups)}')

with gzip.open(ROOT/'Assets/Environments/PortoD1/Geometry.json.gz','rt') as file:
    for name,groups in json.load(file).items():build(name,groups)
u.log('D1 IMPORT PASS')
