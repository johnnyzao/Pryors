"""Private, single-section V3 surface graphs. Dock 07 and Town textures are read only."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
import relief

DOCK='/Game/Pryors/Environments/PortoBridge/Textures/'
TOWN='/Game/Pryors/Art/Town/T_Town_RoofTile_'
TEXTURES={
    'Stone':tuple(DOCK+'stone_'+k for k in ('basecolor','dx','orm')),
    'Iron':tuple(DOCK+'lamp_'+k for k in ('basecolor','dx','orm')),
    'Tile':tuple(TOWN+k for k in ('BaseColor','Normal','ORM'))
}
# Centimetres per repeat, normal gain, colour contrast, midpoint, exposure,
# followed by roughness scale and bias. The paint stays dielectric.
VALUES={
    'Stone':(80.,1.24,2.95,.330,.89,1.,0.),
    'Iron':(100.,1.30,11.,.045,.92,.79,.106),
    'Tile':(200.,.19,.67,.5,.98,1.,0.),
}
TARGETS={k:relief.ART+'/M_Portico01_'+k for k in TEXTURES}
FRAME="""
float3 N=normalize(Face);
float2 side=float2(-N.y,N.x);
float3 T=dot(side,side)<.0001 ? float3(1,0,0) : float3(normalize(side),0);
float3 B=cross(N,T);
"""
PIGMENT="""
float2 packedInk=floor(PaletteUV+.5);
float3 ink=float3(floor(packedInk.x/32.),fmod(packedInk.x,32.),fmod(packedInk.y,32.))/31.;
float grey=dot(C,float3(.2126,.7152,.0722));
// Two slow variations in the weathering of stone and paint. Keep the approved
// frontage of 401 at its measured pigment values. No additional samplers.
float2 phase=frac(float2(dot(P.xy,float2(.000173,.000087)),dot(P.xy,float2(-.000101,.000129))));
float2 ref=P.xy-float2(4838.,29450.);
float amount=saturate((dot(ref,ref)-3062500.)/2200000.);
float age=amount*dot(abs(phase-.5)-.25,float2(2.,2.));
ink*=1.+age*float3(.037,.024,.011);
"""

def _make(ue,key):
    size,gain,contrast,centre,bias,scale,extra=VALUES[key]
    textures=[relief.depth._load(ue,p) for p in TEXTURES[key]]
    edit=ue.MaterialEditingLibrary
    tools=ue.AssetToolsHelpers.get_asset_tools()
    target=TARGETS[key]
    m=tools.create_asset(target.split('/')[-1],relief.ART,ue.Material,ue.MaterialFactoryNew())
    assert m, target
    def node(kind,x,y,**attrs):
        expr=edit.create_material_expression(m,kind,x,y)
        for k,v in attrs.items():expr.set_editor_property(k,v)
        return expr
    def bind(src,n,pin):
        if not edit.connect_material_expressions(*src,n,pin):
            raise RuntimeError(f'Missing facade input {pin}')
    def code(x,y,dtype,text,**pins):
        args=[]
        for label in pins:
            a=ue.CustomInput()
            a.set_editor_property('input_name',label)
            args.append(a)
        n=node(ue.MaterialExpressionCustom,x,y,code=text,inputs=args,output_type=dtype)
        for pin,source in pins.items():bind(source,n,pin)
        return n,''
    dims=ue.CustomMaterialOutputType
    pos=node(ue.MaterialExpressionWorldPosition,-1600,0),''
    normal=node(ue.MaterialExpressionVertexNormalWS,-1600,180),''
    ink=node(ue.MaterialExpressionTextureCoordinate,-780,-220),''
    uv=code(-1230,0,dims.CMOT_FLOAT2,
            FRAME+f'return float2(dot(P,T),-dot(P,B))/{size};',P=pos,Face=normal)
    sampler=ue.MaterialSamplerType
    samplers=(sampler.SAMPLERTYPE_COLOR,sampler.SAMPLERTYPE_NORMAL,sampler.SAMPLERTYPE_MASKS)
    samples=[]
    for i,tex in enumerate(textures):
        sample=node(ue.MaterialExpressionTextureSample,-830,i*272,
                    texture=tex,sampler_type=samplers[i])
        bind(uv,sample,'UVs')
        samples.append(sample)
    base,nrm,masks=samples
    prop=ue.MaterialProperty
    channels={
        prop.MP_BASE_COLOR:code(-360,0,dims.CMOT_FLOAT3,PIGMENT+
          f'return saturate(ink*ink*clamp({bias}+{contrast}*(grey-{centre}),.38,1.45));',
          PaletteUV=ink,C=(base,'RGB'),P=pos),
        prop.MP_NORMAL:code(-360,275,dims.CMOT_FLOAT3,
          FRAME+f'return normalize(N*D.z+{gain}*(T*D.x-B*D.y));',Face=normal,D=(nrm,'RGB')),
        prop.MP_ROUGHNESS:code(-360,550,dims.CMOT_FLOAT1,
          f'return saturate({scale}*R+{extra});',R=(masks,'G')),
        prop.MP_AMBIENT_OCCLUSION:(masks,'R'),
        prop.MP_METALLIC:(masks,'B'),
    }
    m.set_editor_property('tangent_space_normal',False)
    for pin,source in channels.items():
        if not edit.connect_material_property(*source,pin):
            raise RuntimeError(f'Missing facade output {pin}')
    edit.set_material_usage(m,ue.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
    if '-nullrhi' not in ue.SystemLibrary.get_command_line().lower():
        edit.recompile_material(m)
    assert ue.EditorAssetLibrary.save_loaded_asset(m,only_if_is_dirty=False)
    return m

def build(ue):
    created=[]
    for kind,path in TARGETS.items():
        if not ue.EditorAssetLibrary.does_asset_exist(path):
            _make(ue,kind)
            created.append(path)
    return created
