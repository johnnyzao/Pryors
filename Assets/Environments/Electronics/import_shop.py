"""Development editor task. Only writes the TestZone electronics family."""
from pathlib import Path
import array, json, sys, os, gzip, shutil
import unreal as u
D=Path(__file__).resolve().parent
R=next(p for p in D.parents if (p/'Pryors.uproject').is_file())
sys.dont_write_bytecode=True
sys.path.insert(0,str(R/'.agents/skills/pryors-decor/scripts'))
os.environ['PRYORS_PROP']=''
import import_prop as lib
E=u.MaterialEditingLibrary
A=u.EditorAssetLibrary
P=u.MaterialProperty
target='/Game/Pryors/Environments/Electronics'
A.make_directory(target)
doc=json.loads((D/'shop.json').read_text())
boxes=json.loads((D/'boxes.json').read_text())
def flat(name,color,r):
    path=f'{target}/M_{name}'
    if A.does_asset_exist(path):return A.load_asset(path)
    m=lib.tools.create_asset('M_'+name,target,u.Material,u.MaterialFactoryNew())
    c=lib.put(E.create_material_expression(m,u.MaterialExpressionConstant3Vector,-470,0),constant=u.LinearColor(*color,1))
    rough=lib.put(E.create_material_expression(m,u.MaterialExpressionConstant,-470,180),r=r)
    assert E.connect_material_property(c,'',P.MP_BASE_COLOR)
    assert E.connect_material_property(rough,'',P.MP_ROUGHNESS)
    if name=='ES_tube':
        assert E.connect_material_property(c,'',P.MP_EMISSIVE_COLOR)
    E.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    E.recompile_material(m)
    assert A.save_loaded_asset(m,False)
    return m
def finish(key):
    if key in ['M_Camera','M_ShopFurniture','M_SteelProps']:
        return A.load_asset('/Game/Pryors/Environments/Interiors/'+key)
    if key=='ES_clear':return A.load_asset('/Game/Pryors/Environments/Interiors/M_ShopGlass')
    if key=='ES_tube':return flat(key,(3.4,3.16,2.95),.39)
    if key=='ES_bone':return flat(key,(.77,.686,.565),.44)
    if key=='ES_screen':return flat(key,(.012,.017,.024),.16)
    if key=='ES_lens':return flat(key,(.39,.028,.012),.27)
    if key=='M_ElectronicsStock' and A.does_asset_exist(target+'/M_Stock'):return A.load_asset(target+'/M_Stock')
    if key=='M_ElectronicsStock':return lib.material(target,'Stock',D/'stock')
    if key=='M_HomeKitchen_PBR':return lib.material(target,'HomeKitchen',R/'Assets/Environments/Homes/sheets')
    if key=='M_StockroomRender':key='ES_ivory'
    stage=D/'import_maps'
    stage.mkdir(exist_ok=True)
    for path,suffix in zip(doc['maps'][key],('BaseColor','Normal','ORM')):
        path=Path(path)
        if not path.is_file():
            path=(R/'Assets'/Path(*path.parts[path.parts.index('Assets')+1:])) if 'Assets' in path.parts else D/'tiles'/path.name
        shutil.copyfile(path,stage/f'T_{key}_{suffix}.png')
    return lib.material(target,key,stage)
labels=sorted({k for k,l,n in doc['batches']})
mats=[]
for k in labels:
    mat=finish(k)
    assert mat,k
    mats.append(mat)
    u.log(f'ES_SURFACE {k} {mat.get_path_name()}')
batches=[]
with gzip.open(D/'shop.bin.gz','rb') as f:
    for key,l,n in doc['batches']:
        buf=array.array('f');buf.frombytes(f.read(n*96));assert len(buf)==n*24
        batches.append((key,l,buf))
    assert f.read(1)==b''
def geometry(level,labels,batches):
    m=u.DynamicMesh()
    ids=[]
    for i,k in enumerate(labels):
        points=[]; normals=[]; uv=[]
        for key,l,data in batches:
            if key!=k or l<level:continue
            for j in range(0,len(data),8):
                x,y,z,nx,ny,nz,a,b=data[j:j+8]
                points.append(u.Vector(x,y,z));normals.append(u.Vector(nx,ny,nz));uv.append(u.Vector2D(a,b))
        # Keep the same section-to-material mapping at distance, even for stock culled at this level.
        # The marker is inside the solid floor, following import_town_buildings.py.
        if not points:
            floor_z=-5.+i*.24
            points=[u.Vector(0,0,floor_z),u.Vector(0,.5,floor_z),u.Vector(.5,0,floor_z)]
            normals=[u.Vector(0,0,1)]*3
            uv=[u.Vector2D(0,0),u.Vector2D(0,1),u.Vector2D(1,0)]
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=points;buf.normals=normals;buf.uv0=uv
        # Mirroring Y already gives Unreal clockwise triangles.
        buf.triangles=[u.IntVector(j,j+1,j+2) for j in range(0,len(points),3)]
        m.append_buffers_to_mesh(buf,i)
    return m
path=target+'/SM_ElectronicsHall'
mesh=A.load_asset(path) if A.does_asset_exist(path) else None
ok=u.GeometryScriptOutcomePins.SUCCESS
for i in range(3):
    body=geometry(i,labels,batches)
    if not mesh:
        ops=u.GeometryScriptCreateNewStaticMeshAssetOptions();ops.enable_collision=False
        mesh,outcome=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(body,path,ops)
        assert mesh and outcome==ok
    opt=u.GeometryScriptCopyMeshToAssetOptions();level=u.GeometryScriptMeshWriteLOD()
    opt.replace_materials=True;opt.new_materials=mats;opt.new_material_slot_names=labels
    level.lod_index=i
    _,outcome=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(body,mesh,opt,level)
    assert outcome==ok
    u.log(f'ES_GEOMETRY {i} {body.get_triangle_count()}')
assert lib.sm.set_lod_screen_sizes(mesh,[1.,.51,.19]) and lib.sm.get_lod_count(mesh)==3
shapes=[]
for x,y,z,X,Y,Z in boxes:
    assert X>x and Y>y and Z>z
    shapes.append(lib.put(u.KBoxElem(),center=u.Vector((x+X)*.5,(y+Y)*.5,(z+Z)*.5),x=X-x,y=Y-y,z=Z-z))
body=mesh.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
lib.put(agg,box_elems=shapes,convex_elems=[])
lib.put(body,agg_geom=agg)
assert A.save_loaded_asset(mesh,False)
counts=[mesh.get_num_triangles(i) for i in range(3)]
assert all(c>.96*sum(n for _,last,n in doc['batches'] if last>=i) for i,c in enumerate(counts)),counts
u.log(f'ELECTRONICS_IMPORT PASS triangles={counts} boxes={len(shapes)} materials={len(mats)} bounds={mesh.get_bounding_box()}')


# Items are native meshes at true scale with a shared atlas. All displays use the same local pivots.
manifest=json.loads((D/'products.json').read_text())
with gzip.open(D/'products.bin.gz','rb') as stream:
    for key,levels in manifest['meshes'].items():
        asset=target+'/SM_Product_'+key
        product=A.load_asset(asset) if A.does_asset_exist(asset) else None
        for level_id,sections in enumerate(levels):
            slots=[slot for slot,_ in sections]
            parts=[]
            for slot,n in sections:
                buf=array.array('f');buf.frombytes(stream.read(n*96))
                assert len(buf)==n*24
                parts.append((slot,0,buf))
            model=geometry(0,slots,parts)
            if not product:
                ops=u.GeometryScriptCreateNewStaticMeshAssetOptions();ops.enable_collision=False
                product,outcome=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(model,asset,ops)
                assert product and outcome==ok
            opt=u.GeometryScriptCopyMeshToAssetOptions();level=u.GeometryScriptMeshWriteLOD()
            opt.replace_materials=True
            opt.new_materials=[finish(k) for k in slots]
            opt.new_material_slot_names=slots
            level.lod_index=level_id
            _,outcome=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(model,product,opt,level)
            assert outcome==ok
        assert lib.sm.set_lod_screen_sizes(product,[1.,.049,.016]) and lib.sm.get_lod_count(product)==3
        assert A.save_loaded_asset(product,False)
        u.log(f'ES_PRODUCT {key} lods={[product.get_num_triangles(i) for i in range(3)]}')
    assert stream.read(1)==b''
u.log(f"ELECTRONICS_PRODUCTS PASS models={len(manifest['meshes'])}")
