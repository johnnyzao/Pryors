// World normal in rgb, roughness in a.
float3 p=LWCToFloat(P).xzy*.01,w=LWCToFloat(Now);
float3 e=float3(N.n(p*14.),N.n(p*14.+5.),N.n(p*14.+9.))-.5;
float3 facet=normalize(cross(ddy(w),ddx(w)));
if (dot(facet,Out)<0.) facet=-facet;
return float4(normalize(lerp(normalize(Out),facet,.25)+e.xzy*.35),.16+.12*N.n(p*24.));
