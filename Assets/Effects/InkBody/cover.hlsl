// Metres from the feet, y up. One where the ink already covers the body.
float3 p=LWCToFloat(P).xzy*.01;
float front=lerp(Tall+.5,-.5,smoothstep(0.,.5,T));
float col=N.n(float3(atan2(p.z,p.x)*4.,1.,3.)),fine=N.n(p*24.);
return smoothstep(front-.02,front+.02,p.y+(col-.5)*.75+(fine-.5)*.06);
