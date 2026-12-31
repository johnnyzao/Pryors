// The magazine shares its local origin with the intact and split KA-47.
// GLB X,Y,Z metres = Unreal X,Z,Y centimetres / 100.
// The thin magazine is 13% shorter in height from 2 cm above the pivot down. The arc is still the one of the film.
float2 axis = float2(350.,25.) - float2(Position.x,2.+(Position.z-2.)/.87)*10.;
float a = atan2(axis.y,axis.x);
float v = (a-.045)/.896;
float u = (230.9-3.1*a+3.2*(1.-smoothstep(0.,.26,a))-length(axis))/68.;
float mask = smoothstep(.015,.057,u)*(1.-smoothstep(.95,.991,u)) *
    smoothstep(-.02,.024,v)*(1.-smoothstep(.965,1.,v))*smoothstep(.1,.75,abs(LocalNormal.y));
float frameIndex = clamp(floor(Exposure+.5),0.,30.);
bool reverse = Position.y < 0.;
float tile = frameIndex + (reverse && frameIndex>0. ? 30. : 0.);
// Cut the exposure at both ends instead of squeezing it.
float w = .5+(v-.5)*.87;
float2 uv = saturate(float2(u,w));
bool counting = Phase>=.73 && Phase<.995;
float dial = 0., ExposureWedge = 0.;
if (counting) {
    float progress = saturate((Phase-.73)/.265)*3.;
    tile = 61.+min(2.,floor(progress));
    if (reverse) uv.x=1.-uv.x;
    float2 q=(uv-.5)*float2(1./.768,2.34);
    dial = frac(atan2(q.x,-q.y+.00001)*.15915494+1.);
    float gate = smoothstep(.105,.136,u)*(1.-smoothstep(.864,.895,u));
    ExposureWedge = gate*(step(dial,.5)-step(dial,frac(progress)));
}
float2 origin=float2(fmod(tile,8.),floor(tile*.125));
float2 filmUV=(origin+(uv*float2(240.,488.)+float2(8.,12.))/float2(256.,512.))*.125;
float3 printColor=Texture2DSample(Atlas,AtlasSampler,filmUV).rgb;
float edge = min(u,1.-u);
float hole = (1.-smoothstep(.021,.029,abs(edge-.077))) *
    (1.-smoothstep(.19,.235,abs(frac(w*16.+Impulse*.84)-.5)));
float burnEnd = 1.096-.526*pow(frameIndex/30.,1.56)+.049*sin(8.*u)+.021*sin(21.*u)+.009*cos(64.*u);
hole*=1.-smoothstep(burnEnd-.008,burnEnd+.008,w);
printColor=lerp(printColor,float3(.878,.554,.257),hole);
if(counting) printColor *= 1.+(ExposureWedge>0.?.44:.33)*ExposureWedge;
float sweep=(v-1.+Reflection)*9.;
printColor+=float3(1.,.77,.5)*.414*Reflection*exp(-sweep*sweep)*(counting?1.-smoothstep(.09,.13,edge):1.);
printColor*=1.+Impulse*.136;
float3 rim = BaseColor*(.38+.48*saturate(abs(LocalNormal.y)))+.01;
return lerp(rim,printColor,mask);
