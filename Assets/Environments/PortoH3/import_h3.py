"""Import the dedicated Porto H3 package without saving a level."""
import gzip,json,struct
from pathlib import Path
import unreal as ue
D=Path(__file__).resolve().parent
assets=ue.EditorAssetLibrary
edit=ue.MaterialEditingLibrary
tools=ue.AssetToolsHelpers.get_asset_tools()
sm=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
dest='/Game/Pryors/Environments/Homes/PortoH3'
town='/Game/Pryors/Art/Town/'
env='/Game/Pryors/Environments/'
def material(key):
    if key not in ('M_HomeLiving','M_HomeKitchen'):
        path={'Wall':town+'MI_Town_Wall_pearl','Stone':town+'MI_Town_Stone_granite','Trim':town+'MI_Town_Trim_cloud','Paint':town+'M_Town_Paint','Setts':env+'Ground/M_Ground_Setts'}.get(key,env+'Interiors/'+key)
        m=assets.load_asset(path)
        assert m,path
        return m
    name='M_H3_'+key[2:]
    path=dest+'/'+name
    if assets.does_asset_exist(path):return assets.load_asset(path)
    m=tools.create_asset(name,dest,ue.Material,ue.MaterialFactoryNew())
    for i,(tag,sampler,pins) in enumerate([('BaseColor','COLOR',{'RGB':'BASE_COLOR'}),('Normal','NORMAL',{'RGB':'NORMAL'}),('ORM','MASKS',{'R':'AMBIENT_OCCLUSION','G':'ROUGHNESS'})]):
        tex=assets.load_asset(env+'Homes/T_'+key[2:]+'_'+tag)
        assert tex,tag
        n=edit.create_material_expression(m,ue.MaterialExpressionTextureSample,-500,i*290)
        n.set_editor_property('texture',tex)
        n.set_editor_property('sampler_type',getattr(ue.MaterialSamplerType,'SAMPLERTYPE_'+sampler))
        for pin,field in pins.items():assert edit.connect_material_property(n,pin,getattr(ue.MaterialProperty,'MP_'+field))
    edit.recompile_material(m)
    assert assets.save_loaded_asset(m,only_if_is_dirty=False)
    return m
def read(level):
    with gzip.open(D/f'level{level}.gz','rb') as f:
        return {key:f.read(size) for key,size in json.loads(f.readline()).items()}
def mesh_for(rows,slots):
    mesh=ue.DynamicMesh()
    for i,key in enumerate(slots):
        pts=[];ns=[];uv=[];uv1=[]
        for x,y,z,nx,ny,nz,u,v,a,b in struct.iter_unpack('<10f',rows.get(key,b'')):
            pts.append(ue.Vector(x,y,z));ns.append(ue.Vector(nx,ny,nz))
            uv.append(ue.Vector2D(u,v));uv1.append(ue.Vector2D(a,b))
        if not pts:
            pts=[ue.Vector(0,0,-8),ue.Vector(1,0,-8),ue.Vector(0,1,-8)]
            ns=[ue.Vector(0,0,1)]*3;uv=uv1=[ue.Vector2D(0,0)]*3
        buf=ue.GeometryScriptSimpleMeshBuffers()
        buf.vertices,buf.normals,buf.uv0,buf.uv1=pts,ns,uv,uv1
        buf.triangles=[ue.IntVector(j,j+1,j+2) for j in range(0,len(pts),3)]
        mesh.append_buffers_to_mesh(buf,i)
    return mesh
ue.log('H3_IMPORT start')
slots=sorted(read(0))
mats=[material(k) for k in slots]
path=dest+'/SM_PortoH3'
asset=assets.load_asset(path) if assets.does_asset_exist(path) else None
ok=ue.GeometryScriptOutcomePins.SUCCESS
for i in range(3):
    mesh=mesh_for(read(i),slots)
    if not asset:
        o=ue.GeometryScriptCreateNewStaticMeshAssetOptions();o.enable_collision=False
        asset,result=ue.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,o)
        assert asset and result==ok
    opt=ue.GeometryScriptCopyMeshToAssetOptions();lod=ue.GeometryScriptMeshWriteLOD()
    opt.replace_materials,opt.new_materials,opt.new_material_slot_names=True,mats,slots
    lod.lod_index=i
    _,result=ue.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,asset,opt,lod)
    assert result==ok
    ue.log(f'H3_IMPORT level {i} {mesh.get_triangle_count()}')
assert sm.set_lod_screen_sizes(asset,[1.,.32,.12])
boxes=[]
for x,y,z,w,d,h,angle in json.loads((D/'collision.json').read_text()):
    box=ue.KBoxElem()
    for field,val in dict(center=ue.Vector(x,y,z),rotation=ue.Rotator(roll=-angle,pitch=0,yaw=0),x=w,y=d,z=h).items():box.set_editor_property(field,val)
    boxes.append(box)
body=asset.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
agg.set_editor_property('box_elems',boxes);agg.set_editor_property('convex_elems',[])
body.set_editor_property('agg_geom',agg)
assert assets.save_loaded_asset(asset,only_if_is_dirty=False)
counts=[asset.get_num_triangles(i) for i in range(3)]
assert counts[0]>counts[1]>counts[2]>5000 and all(asset.get_material(i) for i in range(len(slots)))
ue.log(f'H3_IMPORT PASS triangles={counts} boxes={len(boxes)} bounds={asset.get_bounding_box()}')

