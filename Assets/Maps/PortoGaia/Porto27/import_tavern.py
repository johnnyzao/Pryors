"""Import only the lot 253 building, without loading or saving the level."""
import json, sys, os, math
from pathlib import Path
import unreal as u
D=Path(__file__).resolve().parent
root=D.parents[3]
sys.path.insert(0,str(root/'Tools'))
sys.dont_write_bytecode=True
# Select no market groups. Reuse its legacy FBX and PBR helpers only.
os.environ['MARKET_GROUP']='Porto27'
import import_corner_market as kit
kit.DEST='/Game/Pryors/Maps/Porto27'
data=json.loads((D/'manifest.json').read_text())
put=kit.put
name='SM_Porto27_Tavern'
def shared_texture(path,tag,directx):
    n=path.stem.split('_')[0]
    if n=='glass':
        return original(path,tag,directx)
    ref='/Game/Pryors/Environments/Interiors/CornerMarket/T_Market_'+path.stem+'_'+tag
    asset=kit.LIB.load_asset(ref)
    assert asset,ref
    return asset
original=kit.texture
kit.texture=shared_texture
mats={}
for k,s in data['materials'].items():
    if isinstance(s,str):
        mats[k]=kit.LIB.load_asset(s)
    else:
        n=s['source']
        maps={tag:str(root/'Assets/Shared/Materials/Dock07'/n/(n+'_'+suffix+'.png')) for tag,suffix in zip(('base','normal','orm'),('basecolor','normal','orm'))}
        mats[k]=kit.material(D,k,dict(color=s['tint'],**maps))
    assert mats[k],k
opts=put(u.FbxImportUI(),automated_import_should_detect_type=False,import_mesh=True,
         mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH,import_as_skeletal=False,
         import_materials=False,import_textures=False,import_animations=False)
put(opts.static_mesh_import_data,combine_meshes=True,auto_generate_collision=False,build_nanite=False,
    generate_lightmap_u_vs=False,convert_scene=True,force_front_x_axis=False,
    normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
obj=kit.asset(D/(name+'.fbx'),name,opts)
for i in (1,2):
    assert kit.SM.import_lod(obj,i,str(D/(name+'_LOD'+str(i)+'.fbx')))==i
assert kit.SM.set_lod_screen_sizes(obj,[1.,.51,.22])
slots=[str(m.get_editor_property('material_slot_name')).split('.')[0] for m in obj.get_editor_property('static_materials')]
u.log('TAVERN SLOTS '+str(slots))
for i,k in enumerate(slots):
    obj.set_material(i,mats[k])
assert set(slots)==set(mats)
body=obj.get_editor_property('body_setup')
agg=body.get_editor_property('agg_geom')
boxes=[put(u.KBoxElem(),center=u.Vector(x,y,z),x=a,y=b,z=c) for x,y,z,a,b,c in data['boxes']]
u.log('TAVERN ROOF '+str(len(agg.get_editor_property('convex_elems'))))
# One oriented hull per fixed seat or table. Decorative instances do not block.
for path,x,y,z,yaw,sx,sy,sz,solid in json.loads((D/'placements.json').read_text()):
    if not solid:
        continue
    limits=kit.LIB.load_asset(path).get_bounding_box()
    size=limits.max-limits.min
    mid=(limits.min+limits.max)*.5
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    center=u.Vector(x+c*mid.x*sx-s*mid.y*sy,y+s*mid.x*sx+c*mid.y*sy,z+mid.z*sz)
    boxes.append(put(u.KBoxElem(),center=center,rotation=u.Rotator(yaw=yaw),
                     x=size.x*sx,y=size.y*sy,z=size.z*sz))
    u.log(f'TAVERN FURNITURE {path} {center} {size}')
put(agg,box_elems=boxes)
put(body,agg_geom=agg)
bounds=obj.get_bounding_box()
u.log('TAVERN BOUNDS '+str(bounds.min)+' '+str(bounds.max))
assert 0<=bounds.min.y<5 and 1990<bounds.max.y<2000 and 1800<bounds.max.z<1802
assert kit.LIB.save_loaded_asset(obj,False)
u.log('TAVERN PASS '+str([obj.get_num_triangles(i) for i in range(3)])+' boxes='+str(len(boxes)))
