"""Source regression and optional native package inspection for Porto openings."""
from pathlib import Path
import math,sys,json,gzip
root=next(p for p in Path(__file__).resolve().parents if (p/'Pryors.uproject').is_file())
pg=root/'Assets/Maps/PortoGaia'
f=pg/'River/Facades'
d=pg/'Districts/Depth'
sys.path[:0]=[str(f),str(d)]
import joinery,facades
import bake_depth as b
control=json.loads((f/'kit.json').read_bytes())
def bounds(faces):
    return [fn(axis) for fn in (min,max) for axis in zip(*(p for tri,uv in faces for p in tri))]
def same(a,b):
    return len(a)==len(b) and all(abs(x-y)<1e-5 for x,y in zip(a,b))
for k in joinery.KEYS:
    for near in (True,False):
        faces=joinery.build(k,near)
        assert same(bounds(faces),bounds(control[k])),(k,bounds(faces),bounds(control[k]))
        limit=(900-len(b.r.MODELS['Portal']) if k=='Door0' else 300) if near else len(control[k])
        assert 0<len(faces)<=min(limit,len(control[k])),(k,len(faces),limit)
        for tri,uv in faces:
            assert len(tri)==len(uv)==3 and len(set(map(tuple,tri)))==3
            assert all(0<=v<=1 for pair in uv for v in pair)
            assert all(math.isfinite(v) for p in tri for v in p)
assert same(bounds(b.r.MODELS['Portal']),[-1.232,-.016,-.31,1.232,.502,3.033]),bounds(b.r.MODELS['Portal'])
assert same(bounds(b.r.MODELS['Return']),[-.9615,-.024,-.143,.9615,.381,2.1395])
assert len(b.r.MODELS['Return'])<=80 and len(b.r.MODELS['Portal'])<=530
reserved=set(json.loads((pg/'River/game.json').read_bytes())['reserved'])
blocked=reserved|set(facades.RUNTIME_SITES)|set(b.plan.outlines())
for path in [d/'street.json.gz',b.r.depth.FRONT]:
    for row in json.loads(gzip.decompress(path.read_bytes())):
        if any(part[0] in (*joinery.KEYS,'Portal') for part in row['parts']):
            assert row['lot'] not in blocked,(path,row['lot'])
import relief_finish
for key,limit in [('Shutters',40),('Portal',470),('Return',80),('Fillet',60)]:
    faces=b.r.MODELS[key]
    assert len(faces)==limit
    coords=relief_finish.stone_uv(key,faces)
    assert len(coords)==limit*3 and all(0<=u<=9 and 0<=v<=5 for u,v in coords)
config=json.loads((f/'bays.json').read_bytes())
assert len(config['offset'])==len(config['hash'])==3
for k in ('Color','DX','ORM','Index'):
    assert (f/('T_Opening'+k+'.png')).is_file()
print('PASS: closed openings preserve local extents and origin, budgets and dedicated lots')
try:
    import unreal as u
except ImportError:
    print('Run as an Unreal Python script to inspect saved sections and bounds')
else:
    sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    for k in joinery.KEYS+sorted(relief_finish.PROFILE):
        wood=k in joinery.KEYS
        mesh=u.EditorAssetLibrary.load_asset(b.r.depth.ART+('SM_' if wood else 'Depth/SM_Portico01_')+k)
        assert mesh and all(slot.material_interface for slot in mesh.static_materials)
        assert mesh.get_num_lods()==(2 if wood else 1)
        for i in range(mesh.get_num_lods()):
            assert mesh.get_num_sections(i)==1
            assert sub.get_lod_material_slot(mesh,i,0)==int(wood)
            assert mesh.get_num_triangles(i)==len(joinery.build(k,i==0) if wood else b.r.MODELS[k])
        assert mesh.get_material(int(wood)).get_name()==('M_Opening' if wood else 'M_Portico01_Stone')
        box=mesh.get_bounding_box()
        assert same([getattr(v,axis)/100 for v in (box.min,box.max) for axis in 'xyz'],bounds(control[k] if wood else b.r.MODELS[k]))
    # Match the saved instances to the surveyed door bays in world centimetres.
    # A level check also catches overrides that mask the new material.
    buildings=json.loads((pg/'River/layout.json').read_bytes())['buildings']
    allowed=[(100*p[0],100*p[1]) for lot,house in enumerate(buildings)
             if lot not in blocked for key,p in facades.parts(lot,house) if key=='Door0']
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/Pryors/Maps/PortoGaia')
    seen=0
    stone={}
    paths={b.r.depth.ART+'SM_'+key for key in joinery.KEYS}
    for actor in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        for component in actor.get_components_by_class(u.StaticMeshComponent):
            mesh=component.static_mesh
            if not mesh or not component.is_visible():
                continue
            mat=component.get_material(0)
            if mat and mat.get_name()=='M_Portico01_Stone':
                key=mesh.get_name()
                count=component.get_instance_count() if isinstance(component,u.InstancedStaticMeshComponent) else 1
                stone[key]=stone.get(key,0)+count
            if mesh.get_path_name().split('.')[0] not in paths:
                continue
            assert component.get_material(1).get_name()=='M_Opening'
            if mesh.get_name()!='SM_Door0':
                continue
            assert isinstance(component,u.InstancedStaticMeshComponent)
            for index in range(component.get_instance_count()):
                v=component.get_instance_transform(index,True).translation
                assert any(math.dist((v.x,v.y),p)<.1 for p in allowed),(v.x,v.y)
                seen+=1
    print('Stone consumers',stone)
    assert all(stone.get('SM_Portico01_'+k,0)>0 for k in relief_finish.PROFILE)
    assert seen
    print('PASS: Unreal packages and assigned sections, eligible door bays',seen)


