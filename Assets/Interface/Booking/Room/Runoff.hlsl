// The matte stays fixed. Dry column boundaries isolate the different fall speeds.
float2 second = float2(1.0 - Pane.x, Pane.y * 0.81 + 0.37);
float2 lanes = floor(float2(Pane.x, second.x) * 16.0);
float2 rates = float2(0.008, 0.016) + frac(lanes * float2(0.61803, 0.41421) + 0.17) * float2(0.009, 0.011);
float2 travel = frac(Clock * rates);
float3 first = Rivulets.SampleGrad(RivuletsSampler, Pane - float2(0,travel.x), ddx(Pane), ddy(Pane)).rgb;
float3 other = Rivulets.SampleGrad(RivuletsSampler, second - float2(0,travel.y), ddx(second), ddy(second)).rgb;
float2 slope = (first.rg - 128.0/255.0) + (other.rg - 128.0/255.0) * float2(-0.67,0.67);
float2 refracted = clamp(Pane + slope * 0.028, 0.002, 0.998);
float3 bank = River.SampleGrad(RiverSampler, refracted, ddx(Pane), ddy(Pane)).rgb;
float glint = dot(slope,float2(-0.13,0.24)) + 0.023*(first.b + 0.67*other.b);
return 5.0 * max(0.0, bank + glint);
