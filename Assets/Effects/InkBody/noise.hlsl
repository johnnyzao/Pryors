struct FInk
{
    float h(float3 p) { p=frac(p*.3183099+.1); p*=17.; return frac(p.x*p.y*p.z*(p.x+p.y+p.z)); }
    float n(float3 x)
    {
        float3 i=floor(x),f=frac(x);
        f=f*f*(3.-2.*f);
        return lerp(lerp(lerp(h(i),h(i+float3(1,0,0)),f.x),lerp(h(i+float3(0,1,0)),h(i+float3(1,1,0)),f.x),f.y),
            lerp(lerp(h(i+float3(0,0,1)),h(i+float3(1,0,1)),f.x),lerp(h(i+float3(0,1,1)),h(i+float3(1,1,1)),f.x),f.y),f.z);
    }
};
FInk N;
