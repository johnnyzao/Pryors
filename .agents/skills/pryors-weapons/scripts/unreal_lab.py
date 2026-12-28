"""Isolated project only. Imports the new weapon beside the present one and photographs both with the renderer the game uses (SM5: no Nanite).
env LAB = weapon folder, NAME, OLD = /Game path of the present weapon. Run with UnrealEditor.exe -ExecCmds="py <file>" -dx11 -RenderOffscreen (-ExecutePythonScript closes the editor before the pictures)"""
import unreal as ue,os,traceback,time
W,NAME=os.environ['LAB'],os.environ['NAME'];OUT=W+'/img/ue';os.makedirs(OUT,exist_ok=True);F='/Game/New';AT=ue.AssetToolsHelpers.get_asset_tools();LIB=ue.EditorAssetLibrary;ED=ue.MaterialEditingLibrary
OLD='/'+os.environ['OLD'].strip('/')
def ingest(file,name,opt=None):
    t=ue.AssetImportTask()
    for k,v in dict(filename=file,destination_path=F,destination_name=name,automated=True,save=False,replace_existing=True).items():t.set_editor_property(k,v)
    if opt:t.set_editor_property('options',opt)
    AT.import_asset_tasks([t]);return LIB.load_asset(F+'/'+name)
def tex(k,srgb,c):
    t=ingest(f'{W}/textures/T_{os.path.basename(W)}_{k}.png','T_'+k);t.set_editor_property('srgb',srgb);t.set_editor_property('compression_settings',c);t.set_editor_property('never_stream',True);return t
C=ue.TextureCompressionSettings;P=ue.MaterialProperty;S=ue.MaterialSamplerType
def _j0(w):import json;return [k for k in json.load(open(w+'/uv.json'))['assets'] if k]
def material(name,col,orm,nor):
    m=AT.create_asset(name,F,ue.Material,ue.MaterialFactoryNew())
    def s(t,k,y):e=ED.create_material_expression(m,ue.MaterialExpressionTextureSample,-500,y);e.set_editor_property('texture',t);e.set_editor_property('sampler_type',k);return e
    ED.connect_material_property(s(col,S.SAMPLERTYPE_COLOR,0),'RGB',P.MP_BASE_COLOR);ED.connect_material_property(s(nor,S.SAMPLERTYPE_NORMAL,300),'RGB',P.MP_NORMAL);o=s(orm,S.SAMPLERTYPE_MASKS,600)
    for c,p in(('R',P.MP_AMBIENT_OCCLUSION),('G',P.MP_ROUGHNESS),('B',P.MP_METALLIC)):ED.connect_material_property(o,c,p)
    ED.recompile_material(m);return m
def mesh(stem,mat):
    s=ue.FbxImportUI();s.set_editor_property('automated_import_should_detect_type',False);s.set_editor_property('mesh_type_to_import',ue.FBXImportType.FBXIT_STATIC_MESH)
    for k in('import_materials','import_textures','import_as_skeletal','import_animations'):s.set_editor_property(k,False)
    d=s.get_editor_property('static_mesh_import_data')
    for k,v in dict(combine_meshes=True,auto_generate_collision=False,normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,build_nanite=False).items():d.set_editor_property(k,v)
    sm=ingest(f'{W}/export/{stem}_LOD0.fbx',stem,s);sub=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
    for L in(1,2,3):ue.log_warning(f'LAB lod {L} -> {sub.import_lod(sm,L,f"{W}/export/{stem}_LOD{L}.fbx")}')
    for i in range(len(sm.get_editor_property('static_materials'))):sm.set_material(i,mat)
    b=sm.get_bounding_box();ue.log_warning(f'LAB {stem} tris={[sm.get_num_triangles(L) for L in range(sm.get_num_lods())]} min={b.min} max={b.max}');return sm
def build():
    ue.get_editor_subsystem(ue.LevelEditorSubsystem).new_level('/Game/Lab%d'%int(time.time()))
    for q in('BaseColor','NormalDX','ORM','TestSkin','TestSkinORM'):pass
    n=tex('NormalDX',False,C.TC_NORMALMAP);A=material('M_New',tex('BaseColor',True,C.TC_DEFAULT),tex('ORM',False,C.TC_MASKS),n);B=material('M_Skin',tex('TestSkin',True,C.TC_DEFAULT),tex('TestSkinORM',False,C.TC_MASKS),n)
    a=mesh('SM_'+NAME,A)
    for q in _j0(W):mesh('SM_'+NAME+q,A)
    oldm=LIB.load_asset(OLD);folder=OLD.rsplit('/',1)[0]
    for q in LIB.list_assets(folder):
        t=LIB.load_asset(q)
        if isinstance(t,ue.Texture2D):t.set_editor_property('never_stream',True);ue.log_warning(f'LAB old sheet {t.get_name()} {t.blueprint_get_size_x()}')
    ue.log_warning(f'LAB old tris drawn {oldm.get_num_triangles(0)} materials {[str(x.get_editor_property("material_interface").get_path_name()) for x in oldm.get_editor_property("static_materials")]}')
    act=ue.get_editor_subsystem(ue.EditorActorSubsystem);sp=lambda c,p,r=(0,0,0):act.spawn_actor_from_class(c,ue.Vector(*p),ue.Rotator(roll=r[0],pitch=r[1],yaw=r[2]))
    def put(m,y,mat=None,lod=0):
        o=sp(ue.StaticMeshActor,(0,y,0));k=o.static_mesh_component;k.set_mobility(ue.ComponentMobility.MOVABLE);k.set_static_mesh(m);k.set_forced_lod_model(lod+1 if m is a else 0)
        if mat:k.set_material(0,mat)
        return o
    put(LIB.load_asset(OLD),0);put(a,1000);put(a,2000,B)
    for L in(1,2,3):put(a,2000+1000*L,None,L)
    l=sp(ue.DirectionalLight,(0,0,500),(0,-42,65)).get_component_by_class(ue.DirectionalLightComponent);l.set_mobility(ue.ComponentMobility.MOVABLE);l.set_intensity(3.2)
    l=sp(ue.DirectionalLight,(0,0,500),(0,-15,-150)).get_component_by_class(ue.DirectionalLightComponent);l.set_mobility(ue.ComponentMobility.MOVABLE);l.set_intensity(1.2);l.set_cast_shadows(False)
    k=sp(ue.SkyLight,(0,0,500)).get_component_by_class(ue.SkyLightComponent);k.set_mobility(ue.ComponentMobility.MOVABLE);k.set_editor_property('source_type',ue.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP);k.set_editor_property('cubemap',LIB.load_asset('/Engine/MapTemplates/Sky/DaylightAmbientCubemap'));k.set_intensity(1.);k.recapture_sky()
    wall=AT.create_asset('M_Wall',F,ue.Material,ue.MaterialFactoryNew());e=ED.create_material_expression(wall,ue.MaterialExpressionConstant3Vector);e.set_editor_property('constant',ue.LinearColor(.1,.108,.118));ED.connect_material_property(e,'',P.MP_BASE_COLOR);ED.recompile_material(wall)
    for i in range(6):
        w=sp(ue.StaticMeshActor,(16,i*1000+500,0));c=w.static_mesh_component;c.set_mobility(ue.ComponentMobility.MOVABLE);c.set_static_mesh(LIB.load_asset('/Engine/BasicShapes/Cube'));c.set_world_scale3d(ue.Vector(9.8,.1,20));c.set_material(0,wall);c.set_cast_shadow(False)
    cap=sp(ue.SceneCapture2D,(0,0,0));q=cap.capture_component2d;q.set_editor_property('capture_every_frame',False);q.set_editor_property('capture_on_movement',False);q.set_editor_property('capture_source',ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR);q.set_editor_property('always_persist_rendering_state',True)
    p=q.get_editor_property('post_process_settings')
    for k_,v in dict(auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,auto_exposure_apply_physical_camera_exposure=False,auto_exposure_bias=float(os.environ.get('BIAS','0')),motion_blur_amount=0.,bloom_intensity=0.,vignette_intensity=0.).items():p.set_editor_property('override_'+k_,True);p.set_editor_property(k_,v)
    q.set_editor_property('post_process_settings',p);return cap,q
VIEWS=dict(full=((16.7,0,8),(-.32,-1,.16),92,(3840,2000)),body=((11,0,7),(-.25,-1,.10),30,(3200,2400)),front=((42,0,14),(.42,-1,.34),36,(3200,2400)))
import json as _j;_u=_j.load(open(W+'/box.json'));_a,_b=_u['min'],_u['max'];_s=(_b[0]-_a[0])/83.91;_A,_B=(-25.25,-4.8,-10.16),(58.66,4.8,22.25)   # box.json is written by make.py
VIEWS={k:(tuple(_a[i]+(v[0][i]-_A[i])/(_B[i]-_A[i])*(_b[i]-_a[i]) for i in range(3)),v[1],v[2]*_s,v[3]) for k,v in VIEWS.items()}
VIEWS['full']=(*VIEWS['full'][:2],VIEWS['full'][2]*float(os.environ.get('WIDE',1)),VIEWS['full'][3])   # WIDE: a short and tall weapon needs a wider picture
if os.path.exists(W+'/shots.json'):VIEWS.update({k:(tuple(v[0]),tuple(v[1]),v[2],(v[3]*2,v[4]*2)) for k,v in _j.load(open(W+'/shots.json')).items() if k in VIEWS})   # own cameras, the same as beauty.py
JOBS=[('old','full',0),('old','body',0),('old','front',0),('new','full',1000),('new','body',1000),('new','front',1000),('skin','full',2000),('skin','body',2000),('lod1','full',3000),('lod2','full',4000),('lod3','full',5000)]
st=dict(t=0,i=0,warm=0)
def tick(dt):
    try:
        st['t']+=1
        if st['t']<60:return
        if 'cap' not in st:st['cap']=build();st['at']=time.time();return
        if time.time()-st['at']<float(os.environ.get('WAIT','60')):return   # shaders and sheets
        if st['i']>=len(JOBS):ue.unregister_slate_post_tick_callback(H);ue.log_warning('LAB DONE');ue.SystemLibrary.quit_editor();return
        n,v,y=JOBS[st['i']];c,d,w,(rx,ry)=VIEWS[v];cap,q=st['cap'];d=ue.Vector(*d);d.normalize();c=ue.Vector(c[0],c[1]+y,c[2]);loc=c+d*(w*70/36)
        cap.set_actor_location_and_rotation(loc,ue.MathLibrary.find_look_at_rotation(loc,c),False,False);q.set_editor_property('fov_angle',2*57.29578*__import__('math').atan(18/70))
        if st['warm']==0:st['rt']=ue.RenderingLibrary.create_render_target2d(ue.EditorLevelLibrary.get_editor_world(),rx,ry,ue.TextureRenderTargetFormat.RTF_RGBA8_SRGB);q.set_editor_property('texture_target',st['rt'])
        q.capture_scene();st['warm']+=1
        if st['warm']<12:return
        ue.RenderingLibrary.export_render_target(ue.EditorLevelLibrary.get_editor_world(),st['rt'],OUT,f'{n}_{v}.png');ue.log_warning(f'LAB shot {n}_{v}');st['warm']=0;st['i']+=1
    except Exception:
        ue.log_error('LAB FAIL '+traceback.format_exc());ue.unregister_slate_post_tick_callback(H);ue.SystemLibrary.quit_editor()
H=ue.register_slate_post_tick_callback(tick)
