"""Rebuild closed joinery in place. Never load or save a level."""
from pathlib import Path
import sys,json
import unreal as u
HERE=Path(__file__).resolve().parent
ROOT=next(p for p in HERE.parents if (p/'Pryors.uproject').is_file())
sys.path[:0]=[str(HERE),str(ROOT/'Assets/Maps/PortoGaia/Districts/Depth')]
sys.dont_write_bytecode=True
import joinery
import relief,relief_finish
ART=relief.depth.ART
lib=u.EditorAssetLibrary
sub=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary

def textures(refresh):
    for suffix in ('Color','DX','ORM','Index','Room'):
        key='T_Opening'+suffix
        path=ART+key
        if not refresh and lib.does_asset_exist(path):
            yield lib.load_asset(path)
            continue
        if refresh or not lib.does_asset_exist(path):
            t=u.AssetImportTask()
            t.filename=str(HERE/(key+'.png'))
            t.destination_path=ART.rstrip('/')
            t.automated=True
            t.replace_existing=True
            t.replace_existing_settings=True
            t.save=False
            tools.import_asset_tasks([t])
        tex=lib.load_asset(path)
        assert tex,path
        modes=u.TextureCompressionSettings
        tex.set_editor_property('compression_settings',dict(Color=modes.TC_DEFAULT,DX=modes.TC_NORMALMAP,ORM=modes.TC_MASKS,Index=next(getattr(modes,k) for k in dir(modes) if k.replace('_','')=='TCVECTORDISPLACEMENTMAP'),Room=modes.TC_DEFAULT)[suffix])
        tex.set_editor_property('srgb',suffix in ('Color','Room'))
        if suffix=='Index':
            tex.set_editor_property('filter',u.TextureFilter.TF_NEAREST)
            tex.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            tex.set_editor_property('never_stream',True)
        assert lib.save_loaded_asset(tex,False)
        yield tex

def material(refresh=False):
    path=ART+'M_Opening'
    tex=list(textures(refresh))
    m=lib.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_Opening',ART.rstrip('/'),u.Material,u.MaterialFactoryNew())
    assert m
    edit.delete_all_material_expressions(m)
    def node(cls,x,y,**attrs):
        n=edit.create_material_expression(m,cls,x,y)
        for k,v in attrs.items():n.set_editor_property(k,v)
        return n
    def custom(x,y,kind,code,**pins):
        args=[]
        for key in pins:
            a=u.CustomInput()
            a.set_editor_property('input_name',key)
            args.append(a)
        n=node(u.MaterialExpressionCustom,x,y,inputs=args,output_type=kind,code=code)
        for key,pair in pins.items():assert edit.connect_material_expressions(*pair,n,key)
        return n
    dims=u.CustomMaterialOutputType
    uv=node(u.MaterialExpressionTextureCoordinate,-1620,0),''
    seed=node(u.MaterialExpressionPerInstanceRandom,-1620,230),''
    # Resolve the original instance pivot once per vertex. Camera movement,
    # HISM ordering, visible instance count and LOD cannot change the design.
    space=u.MaterialPositionTransformSource
    origin=node(u.MaterialExpressionTransformPosition,-2400,820,
                transform_source_type=space.TRANSFORMPOSSOURCE_INSTANCE,
                transform_type=space.TRANSFORMPOSSOURCE_WORLD)
    zero=node(u.MaterialExpressionConstant3Vector,-2700,820,constant=u.LinearColor(0,0,0,0))
    assert edit.connect_material_expressions(zero,'',origin,'')
    cfg=json.loads((HERE/'bays.json').read_bytes())
    off,x,y,z=[','.join(map(str,v)) for v in [cfg['offset'],*zip(*cfg['hash'])]]
    st=u.MaterialSamplerType
    lookup=node(u.MaterialExpressionTextureObject,-2450,1200,texture=tex[3],
                sampler_type=st.SAMPLERTYPE_LINEAR_COLOR)
    key=custom(-2100,820,dims.CMOT_FLOAT3,f"""
float3 cell=floor((P+float3({off}))/64.);
float h=dot(cell,float3({z}));
float bucket=h-floor(h/509.)*509.;
float2 shift=round(Texture2DSampleLevel(Lut,LutSampler,float2(bucket+.5,.5)/512.,0).rg*255.);
float2 address=float2(dot(cell,float3({x})),dot(cell,float3({y})))+shift;
return Texture2DSampleLevel(Lut,LutSampler,frac((address+.5)/512.),0).rgb;
""",P=(origin,''),Lut=(lookup,''))
    interp=node(u.MaterialExpressionVertexInterpolator,-1830,820)
    assert edit.connect_material_expressions(key,'',interp,'')
    coord=custom(-1300,0,dims.CMOT_FLOAT2,"""
float2 px=U*1024.;
float variant=fmod(round(Index.r*255.),16.);
float slot=variant;
if(px.y>512.) {
    px.y-=512.;
    if(px.x>=352. && px.x<600.)
        return float2(1364.+2.*(px.x-356.),1536.+px.y)/2048.;
    slot=15.+variant;
    if(px.x>=688.) {
        float kind=fmod(round(Index.g*255.),3.);
        slot=px.x>=856.?21.:(kind<.5?20.:9.+kind);
        px.x-=px.x>=856.?856.:688.;
    }
} else px.x-=floor(px.x/344.)*344.;
return (px+float2(fmod(slot,6.)*340.,floor(slot/6.)*512.))/2048.;
""",U=uv,Index=(interp,''))
    behind=custom(-1300,-500,dims.CMOT_FLOAT2,"""
float2 px=U*1024.;
float code=round(Index.b*255.);
float room=fmod(code,8.);
if(room==6. && code>=64.) room=7.+floor(code/64.);
return (float2(fmod(px.x,344.),px.y)+float2(fmod(room,6.)*340.,floor(room/6.)*512.))/float2(2048.,1024.);
""",U=uv,Index=(interp,''))
    room=node(u.MaterialExpressionTextureSample,-900,-550,texture=tex[4],sampler_type=st.SAMPLERTYPE_COLOR)
    assert edit.connect_material_expressions(behind,'',room,'UVs')
    samples=[]
    for i,typ in enumerate((st.SAMPLERTYPE_COLOR,st.SAMPLERTYPE_NORMAL,st.SAMPLERTYPE_MASKS)):
        s=node(u.MaterialExpressionTextureSample,-900,290*i,texture=tex[i],sampler_type=typ)
        assert edit.connect_material_expressions(coord,'',s,'UVs')
        samples.append(s)
    color,norm,orm=samples
    base=custom(-430,0,dims.CMOT_FLOAT3,"""
float3 code=round(Index*255.);
float2 px=U*1024.;
bool sash=px.y<512.;
bool door=!sash && px.x<344.;
bool shutter=!sash && px.x>=688. && px.x<856.;
float age=floor(code.g/18.);
float glass=1.-smoothstep(.20,.36,R);
float cosine=saturate(abs(dot(Eye,Face)));
float grazing=(1.-cosine)*(1.-cosine);
float pane=clamp((R-.155)*3.,-.13,.13);
float3 veil=(.009+.31*grazing+.029*smoothstep(.055,.30,1.-cosine))*float3(.94,.97,1.)*(1.+pane);
if(sash) {
    // The pane is a neutral backing. Keep the recessed edge occlusion.
    C=lerp(C,Room*clamp(C.g/.133,.32,1.08),glass);
}
float3 paint=1.;
if(sash || shutter || door) {
    float frame=floor(code.r/16.);
    float blind=fmod(floor(code.g/3.),6.);
    float entry=floor(code.b/8.);
    // Shared palette, indexed independently of the five panel layouts.
    float p=sash?(frame<.5?8.:frame<1.5?9.:frame<2.5?0.:frame<3.5?2.:1.):
            shutter?(blind<.5?0.:blind<1.5?2.:blind<2.5?1.:blind<3.5?4.:blind<4.5?3.:10.):entry;
    paint=p<.5?float3(.126,.328,.224):
          p<1.5?float3(.361,.084,.067):
          p<2.5?float3(.29,.156,.082):
          p<3.5?float3(.23,.44,.59):
          p<4.5?float3(.42,.445,.414):
          p<5.5?float3(.94,.575,.199):
          p<6.5?float3(.065,.078,.073):
          p<7.5?float3(.58,.299,.142):
          p<8.5?float3(1.48,1.297,.927):
          p<9.5?float3(1.85,1.815,1.69):float3(1.24,1.2,1.02);
    float wood=smoothstep(.39,.55,R)*(1.-smoothstep(.02,.23,M));
    float worn=saturate((age-.5)*.49);
    float chipped=smoothstep(.67,.75,R)*worn;
    if(door && entry==7.) C*=lerp(1.,clamp(1.+(C.g-.28)*1.6,.57,1.5),wood);
    if(door && fmod(code.r,16.)==2.) {
        float2 uv=(px-float2(4.,520.))/float2(328.,496.);
        float fringe=smoothstep(.86,.95,uv.y)*(1.-smoothstep(.955,.969,uv.y));
        float dry=frac(Seed*71.);
        float wear=saturate(.6+3.*(R-.60)+.28*sin(23.*uv.x+dry*20.));
        chipped=lerp(chipped,.23*wear,fringe);
        C*=1.-fringe*(.03+.09*dry)*wear;
    }
    paint=lerp(paint,float3(.53,.369,.234),chipped);
    paint=lerp(paint,float3(.66,.62,.56),worn*.22);
    C*=lerp(float3(1.,1.,1.),paint*(1.055-.055*age),wood);
}
float3 backing=lerp(float3(1.,1.,1.),float3(1.31,1.15,.88)*(.96+.1*Seed),glass);
return saturate(C*backing+glass*veil);
""",Index=(interp,''),U=uv,Room=(room,'RGB'),M=(orm,'B'),C=(color,'RGB'),R=(orm,'G'),Seed=seed,Eye=(node(u.MaterialExpressionCameraVectorWS,-820,-330),''),Face=(node(u.MaterialExpressionVertexNormalWS,-820,-185),''))
    # Reduce the front-facing opaque sky lobe independently of the baked room.
    rough=custom(-410,650,dims.CMOT_FLOAT1,'return R+.27*(1.-smoothstep(.20,.30,R));',R=(orm,'G'))
    spec=custom(-410,850,dims.CMOT_FLOAT1,'return lerp(.085,.5,smoothstep(.20,.30,R));',R=(orm,'G'))
    p=u.MaterialProperty
    for target,pins in [(p.MP_BASE_COLOR,(base,'')),(p.MP_NORMAL,(norm,'RGB')),(p.MP_ROUGHNESS,(rough,'')),(p.MP_SPECULAR,(spec,'')),(p.MP_METALLIC,(orm,'B')),(p.MP_AMBIENT_OCCLUSION,(orm,'R'))]:
        assert edit.connect_material_property(*pins,target)
    edit.set_material_usage(m,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    assert lib.save_loaded_asset(m,False)
    return m

def update(key,finish=None):
    wood=key in joinery.KEYS
    path=ART+'SM_'+key if wood else relief.ART+'/SM_Portico01_'+key
    old=lib.load_asset(relief.depth.MATERIAL if wood else relief.ART+'/M_Portico01_Stone')
    assert old
    model=lib.load_asset(path) if lib.does_asset_exist(path) else None
    original=model.get_bounding_box() if model else None
    levels=[joinery.build(key,True),joinery.build(key,False)] if wood else [relief.MODELS[key]]
    for i,faces in enumerate(levels):
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(x*100,y*100,z*100) for tri,uv in faces for x,y,z in tri]
        coords=([p for tri,uv in faces for p in uv] if wood else relief_finish.stone_uv(key,faces))
        buf.uv0=[u.Vector2D(*p) for p in coords]
        buf.triangles=[u.IntVector(j,j+1,j+2) for j in range(0,len(faces)*3,3)]
        if key=='Door0':
            buf.normals=[u.Vector(*v) for v in joinery.door_normals(faces)]
        mesh=u.DynamicMesh()
        mesh.append_buffers_to_mesh(buf,0)
        if key!='Door0':mesh.set_per_face_normals()
        if not model:
            settings=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            settings.enable_collision=False
            model,state=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh,path,settings)
            assert model and state==u.GeometryScriptOutcomePins.SUCCESS
        opts=u.GeometryScriptCopyMeshToAssetOptions()
        opts.replace_materials=True
        opts.new_materials=[old,finish] if wood else [old]
        opts.new_material_slot_names=['Street','Joinery'] if wood else ['Stone']
        target=u.GeometryScriptMeshWriteLOD()
        target.lod_index=i
        _,state=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(mesh,model,opts,target)
        assert state==u.GeometryScriptOutcomePins.SUCCESS
    if wood:
        assert sub.set_lod_screen_sizes(model,[1.,.165])
        assert model.get_material(1)==finish
        for i in range(2):sub.set_lod_material_slot(model,1,i,0)
    assert model.get_num_lods()==len(levels)
    for i,faces in enumerate(levels):
        assert model.get_num_triangles(i)==len(faces),(key,i,model.get_num_triangles(i),len(faces))
        assert model.get_num_sections(i)==1 and sub.get_lod_material_slot(model,i,0)==int(wood)
    if original:
        now=model.get_bounding_box()
        for a,b in [(original.min,now.min),(original.max,now.max)]:
            assert max(abs(getattr(a,c)-getattr(b,c)) for c in 'xyz')<.01,(key,a,b)
    assert lib.save_loaded_asset(model,False)
    u.log_warning('OPENING '+key+' '+str([len(q) for q in levels]))
    return model

def rebuild(keys):
    finish=material(True)
    relief_finish._make(u,"Stone")
    for key in keys:update(key,finish)
    u.log_warning('OPENINGS SAVED')

if __name__=='__main__':rebuild(joinery.KEYS+['Portal','Return','Shutters','Fillet'])

