"""Import the chapel asset only. Run in queued Development UnrealEditor-Cmd."""
import json, sys, os
from pathlib import Path
import unreal as u
D=Path(__file__).resolve().parent
root=D.parents[2]
sys.path.insert(0,str(root/'Tools'))
sys.dont_write_bytecode=True
marker=root/'output/porto14/import-ok.txt'
package=root/'Content/Pryors/Environments/Porto14/SM_Chapel.uasset'
if marker.exists() and package.exists():
    u.log('CHAPEL PASS import already completed')
else:
    os.environ['MARKET_GROUP']='Porto14'
    import import_corner_market as kit
    kit.DEST='/Game/Pryors/Environments/Porto14'
    data=json.loads((D/'manifest.json').read_text())
    put=kit.put
    name='SM_Chapel'
    original=kit.texture
    def shared(path,tag,directx):
        if path.stem.startswith(('granite_', 'wood_')):
            tex=kit.LIB.load_asset('/Game/Pryors/Environments/Pharmacy/'+path.stem)
            assert tex,path
            return tex
        return original(path,tag,directx)
    kit.texture=shared
    mats={}
    for k,s in data['materials'].items():
        mats[k]=kit.LIB.load_asset(s) if isinstance(s,str) else kit.material(D,k,s)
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
    assert kit.SM.set_lod_screen_sizes(obj,[1.,.52,.23])
    slots=[str(m.get_editor_property('material_slot_name')).split('.')[0] for m in obj.get_editor_property('static_materials')]
    u.log('CHAPEL SLOTS '+str(slots))
    for i,k in enumerate(slots):
        obj.set_material(i,mats[k])
    assert set(slots)==set(mats)
    body=obj.get_editor_property('body_setup')
    agg=body.get_editor_property('agg_geom')
    boxes=[put(u.KBoxElem(),center=u.Vector(x,y,z),x=a,y=b,z=c) for x,y,z,a,b,c in data['boxes']]
    u.log('CHAPEL ROOF '+str(len(agg.get_editor_property('convex_elems'))))
    assert len(agg.get_editor_property('convex_elems'))==2
    put(agg,box_elems=boxes)
    put(body,agg_geom=agg)
    bounds=obj.get_bounding_box()
    u.log('CHAPEL BOUNDS '+str(bounds.min)+' '+str(bounds.max))
    assert -1306<bounds.min.x<-1304 and 620<bounds.max.y<661 and 2049<bounds.max.z<2051
    assert kit.LIB.save_loaded_asset(obj,False)
    u.log('CHAPEL PASS '+str([obj.get_num_triangles(i) for i in range(3)])+' boxes='+str(len(boxes)))
    marker.parent.mkdir(exist_ok=True,parents=True)
    marker.write_text('CHAPEL PASS')
