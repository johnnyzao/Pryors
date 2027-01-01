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
    'Stone':(32.,.65,.43,.330,.89,.16,.71),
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

PROFILE={'Return','Portal','Shutters','Fillet'}

def stone_uv(key,faces):
    """Encode face dimensions and pigment in UV0 without adding a mesh section."""
    if key not in PROFILE:
        return [uv for tri,uv in faces for _ in tri]
    tones=[relief._decode(k) for k in ('stone','edge','lip','pale','stain')]
    result=[]
    for j in range(0,len(faces),2):
        tri,uv=faces[j]
        pair=faces[j+1][0]
        assert tri[0]==pair[0] and tri[2]==pair[1]
        a,b,c=tri
        import math
        width,height=math.dist(a,b),math.dist(b,c)
        # Length and height in metres. Only actual broad faces receive joints.
        index=tones.index(tuple(uv))
        row=2 if width>1.55 else 1 if height>.3 else 0
        for x,y in [(0,0),(1,0),(1,1),(0,0),(1,1),(0,1)]:
            result.append((index*2+x,row*2+y))
    return result

GRANITE="""
float3 colour=ink*ink;
// Use the filtered granite normal at the same projection as its colour.
float fleck=clamp(dot(D.xy,float2(.81,.57)),-.36,.36);
float grain=clamp(.875+.62*(grey-.33)+fleck*.52,.625,1.08);
if(PaletteUV.x<12.) {
    float2 code=floor(PaletteUV*.5+.01);
    float2 q=saturate(PaletteUV-2.*code);
    float tone=code.x<.5?.71:code.x<1.5?.755:code.x<2.5?.56:code.x<3.5?.82:.45;
    float2 edges=min(q,1.-q);
    float joint=1.;
    if(code.y>1.5) {
        float block=floor(q.x*3.+.01);
        float cut=abs(frac(q.x*3.+.5)-.5);
        float aa=max(.003,fwidth(q.x)*1.5);
        joint=lerp(.54,1.,smoothstep(.004,.012+aa,cut));
        joint=lerp(joint,1.,saturate(aa*24.));
        tone+=.019*(block-1.);
    }
    float soften=1.-smoothstep(.003,.042,min(edges.x,edges.y));
    float drip=frac(q.x*(code.y>1.5?37.:7.)+.18*grey);
    float runoff=pow(saturate(1.-abs(drip-.5)*3.),2.);
    float stain=saturate(.34+(.35-grey)*3.+runoff*.57);
    float streak=stain*pow(saturate(1.-q.y),2.);
    colour=tone*tone*float3(1.,.94,.855)*joint*(1.+.07*soften-.25*streak);
}
return saturate(colour*grain);
"""

def _make(ue,key):
    size,gain,contrast,centre,bias,scale,extra=VALUES[key]
    textures=[relief.depth._load(ue,p) for p in TEXTURES[key]]
    edit=ue.MaterialEditingLibrary
    tools=ue.AssetToolsHelpers.get_asset_tools()
    target=TARGETS[key]
    existing=ue.EditorAssetLibrary.does_asset_exist(target)
    m=ue.EditorAssetLibrary.load_asset(target) if existing else tools.create_asset(target.split('/')[-1],relief.ART,ue.Material,ue.MaterialFactoryNew())
    assert m, target
    if existing:edit.delete_all_material_expressions(m)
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
          (GRANITE if key=="Stone" else f'return saturate(ink*ink*clamp({bias}+{contrast}*(grey-{centre}),.38,1.45));'),
          PaletteUV=ink,C=(base,'RGB'),P=pos,**({'D':(nrm,'RGB')} if key=='Stone' else {})),
        prop.MP_NORMAL:code(-360,275,dims.CMOT_FLOAT3,
          FRAME+f'return normalize(N*D.z+{gain}*(T*D.x-B*D.y));',Face=normal,D=(nrm,'RGB')),
        prop.MP_ROUGHNESS:code(-360,550,dims.CMOT_FLOAT1,
          f'return saturate({scale}*R+{extra});',R=(masks,'G')),
        prop.MP_AMBIENT_OCCLUSION:code(-360,740,dims.CMOT_FLOAT1,'return .85+.15*A;',A=(masks,'R')) if key=='Stone' else (masks,'R'),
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
