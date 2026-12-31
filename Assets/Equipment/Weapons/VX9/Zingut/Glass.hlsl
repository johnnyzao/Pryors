// Local centimetres to chamber millimetres. The web model is Y up.
float3 p = float3(Position.x, Position.z/.85, (Position.y-.0196)/.72) * 10 - float3(97.9,-16.2,-.7);
p.x -= .166 * p.y;
p.y = .103 * p.x - p.y;
float3 ray = -float3(LocalEye.x,LocalEye.z/.85,LocalEye.y/.72);
ray.x -= .166 * ray.y;
ray.y = .103 * ray.x - ray.y;
float2x2 refit = float2x2(1.179487882,-0.029294118,0.018487252,0.996982706);
ray.xy = mul(refit,ray.xy);
float3 d = normalize(ray);
float3 n = normalize(Wall), eye = normalize(Eye);
float3 refl = reflect(-eye,n);
float fresnel = pow(1.-clamp(dot(n,eye),0.,1.),3.);
float stripe = (refl.x+.22*refl.y-.33)*13.;
float strip = exp(-stripe*stripe);
float top = (refl.y-.47)*5.;
float overhead = exp(-top*top);
float gloss = .15*strip + .10*overhead + .31*fresnel;
float2 corner = abs(p.xy-float2(26.5,44.))-float2(18.,36.);
float inlay = 4.5-length(max(corner,float2(0,0)))-min(max(corner.x,corner.y),0.);
float aa = clamp(length(fwidth(p))*.36,.12,1.3);
float window = smoothstep(-aa,aa,inlay);
float rib = smoothstep(88.,91.,p.y)*(.5+.5*cos(p.x*2.15));
float3 frame = float3(.034,.009,.071)*(.84+.42*n.y+.38*rib);
frame += float3(.24,.055,.52)*(1.-smoothstep(.42,.42+aa,abs(inlay+1.6)));
frame += float3(.34,.58,.012)*(1.-smoothstep(.5,.5+aa,abs(p.y-90.)));
float3 inner = float3(.065,.046,.115);
float opacity = .29 + .34*fresnel;
if(window>0.) {
  // Intersect a finite cylinder per sweet. Only shade the closest hit.
  float4 spheres[16] = {
    Slice0, Slice1, Slice2, Slice3,
    Slice4, Slice5, Slice6, Slice7,
    Slice8, Slice9, Slice10, Slice11,
    Slice12, Slice13, Slice14, Slice15

  };
  static const float4 axes[16] = {
    float4(0.2167690, -0.2544680, 0.9424740, 0),
    float4(-0.2839794, 0.2515246, 0.9252519, 1),
    float4(0.1637874, 0.2119602, 0.9634555, 0),
    float4(-0.3285903, -0.1895714, 0.9252519, 2),
    float4(0.3142120, -0.2125552, 0.9252519, 1),
    float4(-0.1390423, 0.3529535, 0.9252519, 0),
    float4(-0.2516341, -0.2609539, 0.9319782, 2),
    float4(0.3304744, 0.1862674, 0.9252519, 0),
    float4(-0.2982978, 0.2050797, 0.9321806, 1),
    float4(0.2980722, -0.2346526, 0.9252519, 0),
    float4(0.1744369, 0.1744369, 0.9690942, 0),
    float4(-0.1608231, 0.3435766, 0.9252519, 2),
    float4(0.3281524, 0.1903284, 0.9252519, 1),
    float4(0.1799756, -0.2652272, 0.9472399, 0),
    float4(-0.2682433, -0.2682433, 0.9252519, 1),
    float4(-0.1225216, 0.3110164, 0.9424740, 2)

  };
  float spin[16] = {
    Spin0.x, Spin0.y, Spin0.z, Spin0.w,
    Spin1.x, Spin1.y, Spin1.z, Spin1.w,
    Spin2.x, Spin2.y, Spin2.z, Spin2.w,
    Spin3.x, Spin3.y, Spin3.z, Spin3.w

  };
  float nearest = 1000.;
  float3 q = float3(0.,0.,0.), axis = float3(0.,0.,1.);
  float flavour = 0., seed = 0., height = 0.;
  [loop] for(int i=0;i<16;++i) {
    if(spheres[i].w <= 0.) continue;
    float3 o = p-spheres[i].xyz, a = axes[i].xyz;
    o.xy = mul(refit,o.xy);
    float radius = spheres[i].w;
    float dz = dot(d,a), oz = dot(o,a);
    float3 od = o-oz*a, dd = d-dz*a;
    float A = max(dot(dd,dd),.000001), B = dot(dd,od);
    float det = B*B-A*(dot(od,od)-radius*radius);
    if(det<0.) continue;
    float h = radius*.315, dt = sqrt(det);
    float safeZ = abs(dz)<.00001 ? .00001 : dz;
    float2 caps = (float2(-h,h)-oz)/safeZ;
    float t = max((-B-dt)/A,min(caps.x,caps.y));
    if(t<0. || t>=nearest || t>min((-B+dt)/A,max(caps.x,caps.y))) continue;
    nearest=t; q=(o+t*d)/radius; axis=a; flavour=axes[i].w;
    seed=(float)i*2.39996+spin[i]; height=(oz+t*dz)/radius;
  }
  if(nearest<999.) {
    float3 radial = q-height*axis;
    float r = length(radial);
    float3 u = normalize(cross(axis,float3(0.,1.,0.)));
    float2 st = float2(dot(radial,u),dot(radial,cross(axis,u)));
    float angle = atan2(st.y,st.x+.00001)+seed;
    float wedge = abs(sin(4.*angle))*r;
    float membrane = 1.-smoothstep(.028,.070,wedge);
    float rind = smoothstep(.70,.75,r)-smoothstep(.82,.87,r);
    float3 juice = flavour<.5 ? float3(.52,.98,.009) :
                 flavour<1.5 ? float3(.42,.032,.86) : float3(1.,.32,.012);
    float3 pulp = juice*(.82+.13*sin(angle*8.+.8)+.12*cos(r*24.));
    pulp = lerp(pulp,float3(1.,.93,.56),max(rind,membrane*(1.-smoothstep(.65,.78,r))));
    pulp = lerp(pulp,juice*.58,smoothstep(.845,.90,r));
    float3 face = axis*sign(height);
    float3 normal = normalize(face*(.015+max(0.,abs(height)-.20))+
                            radial*(.033+max(0.,r-.875)));
    float3 key = normalize(float3(-.44,-.72,.63*sign(-d.z)));
    float glint = pow(max(dot(reflect(d,normal),key),0.),26.);
    float diffuse = .54+.48*max(dot(normal,key),0.);
    inner = (pulp*diffuse+(.62*glint))*exp(-.029*nearest);
    opacity = .982;
  }
  // An internal reflection sweeps the fixed window as the old load clears.
  float fade = 1.-smoothstep(.26,.45,ReloadPhase);
  if(ReloadPhase < .71) {
    inner = lerp(float3(.065,.046,.115),inner,fade);
    opacity = lerp(.29+.34*fresnel,opacity,fade);
  }
  float sweep = (p.y + .32*(p.x-26.5) - lerp(112.,-22.,ReloadPhase/.71))/10.;
  float pulse = exp(-((ReloadPhase-.71)*(ReloadPhase-.71)/.004356));
  float glimmer = exp(-(sweep*sweep))*.46 + exp(-(sweep*sweep*.1369))*.13 + pulse*.16;
  inner += float3(.73,.64,1.)*glimmer;
  opacity += .8*glimmer;
  inner *= .53+.47*smoothstep(0.,4.,inlay);
  inner += float3(.22,.24,.31)*exp(-((inlay-.75)*(inlay-.75)*3.24));
}
float3 colour = lerp(frame,inner,window)+float3(.84,.9,1.)*gloss*(.45+.55*window);

return float4(colour, lerp(1., min(1., opacity+gloss), window));
