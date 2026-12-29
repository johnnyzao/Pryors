// The body melts from the head down and spreads at the feet. Returns the offset in centimetres.
float3 p=LWCToFloat(P).xzy*.01,q=p;
float k=smoothstep(.22,1.,T);
float level=lerp(Tall+.25,-.02,k)+(N.n(float3(p.xz*9.,1.))-.5)*.3*(1.-k);
float over=max(0.,p.y-level);
q.y=min(p.y,level)+min(over,.05)*.3;
float low=exp(-max(q.y,0.)*3.2)*k;
q.xz*=1.+low*.75+(N.n(float3(p.xz*5.,T*2.))-.4)*low*.8;
q.y=max(q.y*(1.-.15*k),.004);
// Just outside the skin, so both never share a surface.
return ((q-p)*100.).xzy+normalize(Out)*.3;
