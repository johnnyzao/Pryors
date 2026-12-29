"""Build the two E1 packages from the dedicated Blender export using existing materials."""
from pathlib import Path
import array,json,sys,os,gzip
import unreal as u
R=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
D=R/'Assets/Environments/Electronics/E1'
sys.dont_write_bytecode=True
class lib:
    @staticmethod
    def put(obj,**fields):
        for key,value in fields.items():obj.set_editor_property(key,value)
        return obj
A=u.EditorAssetLibrary
target='/Game/Pryors/Environments/Electronics'
def finish(k):
    if k in ['M_Camera','M_ShopFurniture','M_SteelProps','ES_clear']:
        return A.load_asset('/Game/Pryors/Environments/Interiors/'+('M_ShopGlass' if k=='ES_clear' else k))
    return A.load_asset(target+'/'+{'M_StockroomRender':'M_ES_ivory','M_HomeKitchen_PBR':'M_HomeKitchen'}.get(k,'M_'+k))
for name in ['Ground','Hall']:
    doc=json.loads((D/(name+'.json')).read_text())
    boxes=json.loads((D/'boxes.json').read_text()) if name=='Hall' else []
    labels=sorted({k for k,l,n in doc['batches']})
    mats=[]
    for k in labels:
        mat=finish(k)
        assert mat,k
        mats.append(mat)
        u.log(f'ES_SURFACE {k} {mat.get_path_name()}')
    batches=[]
    with gzip.open(D/(name+'.bin.gz'),'rb') as f:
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
    path=target+'/SM_E1'+name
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

    shapes=[]
    for x,y,z,X,Y,Z in boxes:
        assert X>x and Y>y and Z>z
        shapes.append(lib.put(u.KBoxElem(),center=u.Vector((x+X)*.5,(y+Y)*.5,(z+Z)*.5),x=X-x,y=Y-y,z=Z-z))
    body=mesh.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    lib.put(agg,box_elems=shapes,convex_elems=[])
    lib.put(body,agg_geom=agg)
    if name=='Ground':
        lib.put(body,collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert A.save_loaded_asset(mesh,False)
    counts=[mesh.get_num_triangles(i) for i in range(3)]
    assert all(c>.96*sum(n for _,last,n in doc['batches'] if last>=i) for i,c in enumerate(counts)),counts
    u.log(f'ELECTRONICS_IMPORT PASS triangles={counts} boxes={len(shapes)} materials={len(mats)} bounds={mesh.get_bounding_box()}')


