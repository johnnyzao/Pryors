"""Check serialized FBX arrays, support, normals, topology and input freshness."""
from audit import *
from io_scene_fbx.parse_fbx import parse

folder=HERE/"Exports"
report=json.loads((HERE/"report.json").read_text())
assert report["zone_sha256"]==hashlib.sha256(ZONE.read_bytes()).hexdigest()
def geom(node,key):
    return next(e for e in node.elems if e.id==key)

contact=json.loads((HERE/"contact.json").read_text())
assert contact["zone_sha256"]==report["zone_sha256"]
before=json.loads((HERE/"before.json").read_text())
if before["zone_sha256"]==report["zone_sha256"]:
    report["unchanged_sha256"]={}
    for path,sha in before["sha256"].items():
        if path=="hulls.json":continue
        assert hashlib.sha256((HERE/path).read_bytes()).hexdigest()==sha,path
        report["unchanged_sha256"][path]=sha
stats=[]
for lod in range(3):
    suffix="" if not lod else f"_LOD{lod}"
    v,f=load(lod)
    for name in (("Land","Cards") if lod else ("Land","Cards","Contact")):
        file=folder/f"SM_Pipas_Miradouro_{name}{suffix}.fbx"
        root,_=parse(str(file))
        meshes=[e for e in geom(root,b"Objects").elems if e.id==b"Geometry"]
        assert len(meshes)==1
        if name=="Contact":
            points=np.asarray(contact["vertices"])
            faces=np.asarray(contact["faces"])
        elif name=="Cards":
            c=json.loads((HERE/f"cards{lod}.json").read_text())
            points=np.asarray(c["vertices"])[:,:3]
            faces=np.asarray(c["faces"])
        else:
            points,faces=v,f
        for mesh in meshes:
            key=mesh.props[1].split(b"\0")[0].decode()
            p=np.asarray(geom(mesh,b"Vertices").props[0]).reshape(-1,3)
            xyh=p[:,[1,0,2]]*[-1,1,1]
            assert not key.startswith("UCX_")
            assert np.array_equal(points.astype(np.float32),xyh),file
            idx=np.asarray(geom(mesh,b"PolygonVertexIndex").props[0]).reshape(-1,3)
            assert np.array_equal(np.where(idx<0,-1-idx,idx),faces)
            if name=="Land":
                layer=geom(mesh,b"LayerElementNormal")
                normals=np.asarray(geom(layer,b"Normals").props[0]).reshape(-1,3)
                normals=normals[np.asarray(geom(layer,b"NormalsIndex").props[0])]
                if geom(layer,b"MappingInformationType").props[0]==b"ByVertice":
                    assert len(normals)==len(xyh)
                    normals=normals[faces.ravel()]
                assert np.isfinite(normals).all() and normals[:,2].min()>0
                assert len(normals)==faces.size
                per_vertex=np.empty_like(xyh)
                per_vertex[faces.ravel()]=normals
                assert np.abs(per_vertex[faces.ravel()]-normals).max()<.0001
        stats.append(dict(name=file.name,triangles=len(faces),ucx=0,bytes=file.stat().st_size))
    mask=(v[:,0]>=toe-1e-5)&(v[:,0]<=x1+1e-5)&(v[:,1]>=y0-1e-5)&(v[:,1]<=y1+1e-5)
    assert np.abs(v[mask,2]-floor).max()<.00001
    for x in np.linspace(toe,x1,12):
        for y in (y0,y1):
            assert abs(height(x,y)-floor)<.00001
    assert report["levels"][lod]["changed_collision_faces"]==0

report["fbx"]=stats
report["collision"]["fbx_error_bound_cm"]=report["collision"]["max_error_cm"]
assert report["collision"]["fbx_error_bound_cm"] < 2
assert report["walk"]["knot_error_cm"]<.1
assert report["walk"]["waiting_height_error_cm"]<.1
for key in ("way_up","fighters_way","second_exit"):
    assert report["walk"][key]["grade_error_cm"]<2,report["walk"][key]
assert report["zone_sha256"]==hashlib.sha256(ZONE.read_bytes()).hexdigest()
(HERE/"report.json").write_text(json.dumps(report,indent=2))
print("GROUND_FBX_PASS",report["zone_sha256"])
