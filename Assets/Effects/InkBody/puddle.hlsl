float2 v=(UV-.5)*3.2;
float r=length(v),a=atan2(v.y,v.x);
float arm=N.n(float3(cos(a)*2.4,sin(a)*2.4,Seed)),thin=pow(N.n(float3(cos(a)*7.,sin(a)*7.,Seed+3.)),3.);
float R=Amount*(.36+arm*.42+thin*1.1),k=smoothstep(R,R-.025,r);
float spot=N.n(float3(v*7.,Seed+9.));
k=max(k,smoothstep(.80,.83,spot)*step(r,Amount*1.15));
if (Dry>0.) k*=smoothstep(Dry*1.5-.12,Dry*1.5,1.2-r*.8+(N.n(float3(v*16.,2.))-.5)*.5);
return k*step(.001,Amount);
