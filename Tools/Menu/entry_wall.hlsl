// The whole opening in one pass: wall, paint, marks, number and crowbar. Body of the Custom node of M_EntryWall.
// Same numbers as cena.js of the approved preview. One unit is half the height of the picture, the wall is z = 0 and Eye looks along -z.
const float K = 2. / 942., DIST = 4.1, THICK = .046, SMALL = (DIST - THICK) / DIST * K;
float2 s = float2((UV.x * 2 - 1) * Fit.x, (1 - UV.y * 2) * Fit.y);
float sr, cr;
sincos(Fit.z, sr, cr);
float3 ray = float3((s.x * cr - s.y * sr) / DIST, (s.x * sr + s.y * cr) / DIST, -1);
float2 at = Eye.xy + ray.xy * Eye.z;
float2 px = float2(at.x / K + 835, 471 - at.y / K);
float point_ = max(length(ddx(px)), length(ddy(px)));
float2 beyond = max(max(-px, px - float2(1670, 942)), 0);

// The lamp hangs from above: only its patch of the picture turns, and the shadows of the bars follow by a hair.
float2 q = px;
q.x += Sway * (px.y + 60) * (1 - smoothstep(120, 215, length((px - float2(836, 40)) * float2(1, 1.35))));
float2 size = float2(1670, 942);
float3 raw = Texture2DSample(Wall, WallSampler, q / size).rgb;
float3 lit = Texture2DSample(Light, LightSampler, q / size).rgb;
lit *= lit;
if (abs(Sway) > .0005)
{
    float3 moved = Texture2DSampleLevel(Light, LightSampler, (q - float2(Sway * 150 * smoothstep(130, 260, px.y), 0)) / size, 0).rgb;
    raw *= lerp(1, clamp((moved * moved + .004) / (lit + .004), .6, 1.6), .8);
}
float bright = dot(lit, .33);
float3 c = raw;
float3 done = Texture2DSample(Painted, PaintedSampler, px / size).rgb;

float2 lp = px - float2(77, 214), lu = lp / float2(1572, 672);
float3 m = Texture2DSample(Ink, InkSampler, lu).rgb;
const float2 e = float2(1.6 / 1572, 1.6 / 672);
float2 slope = float2(Texture2DSample(Ink, InkSampler, lu + float2(e.x, 0)).g - Texture2DSample(Ink, InkSampler, lu - float2(e.x, 0)).g,
    Texture2DSample(Ink, InkSampler, lu - float2(0, e.y)).g - Texture2DSample(Ink, InkSampler, lu + float2(0, e.y)).g);
if (all(lu > 0) && all(lu < 1))
{
    float order = Order.SampleLevel(OrderSampler, lu, 0).r;
    int run = int(Runs.Load(int3(lp, 0)).r * 255 + .5);
    float past = smoothstep(-.0012, .0012, Brush - order) * step(.0005, Brush);
    float ink = m.r * past, wet = 1 - smoothstep(0, .30, Brush - order);
    if (run > 0)
    {
        // x: middle, y: how far down it has come, z: half width, w: 0 not born, else how much of it is out.
        float4 d = Drips.Load(int3(run - 1, 0, 0)) * float4(1572, 672, 16, 2);
        float dx = lp.x - d.x, r = d.z, cap = sqrt(max(r * r - dx * dx, 0)), out_ = d.w - 1;
        bool born = d.w > .5;
        float keep = born ? 1 - smoothstep(-.6, .6, lp.y - (d.y - r + cap)) : 0;
        float drop = born && out_ < .995 ? 1 - smoothstep(r - .7, r + .5, length(float2(dx, (lp.y - (d.y - r)) * .8))) : 0;
        ink = max(m.r * keep, drop);
        wet = born ? 1 - .75 * out_ : 0;
    }
    // Knife cuts: the bare concrete of the approved picture shows once the letter is there.
    c = lerp(c, done, m.b * past * (1 - ink));
    float3 n = normalize(float3(-slope * 2.2, 1));
    float3 l = normalize(float3((836 - px.x) / 471, (px.y - 60) / 471, .75));
    float shine = pow(max(dot(n, normalize(l + float3(0, 0, 1))), 0), 46) * (wet * (1 - .8 * Dry) + .05);
    float front = (1 - smoothstep(0, .02, Brush - order)) * (run == 0);
    c = lerp(c, raw * .022 + float3(.0016, .0014, .0012) + (shine * .62 + front * .012) * (lit * 1.25 + .01), saturate(ink));
}

// Ten scratches, one for every ten per cent, and the number beside them.
float2 ru = (px - float2(1310, 790)) / float2(230, 114);
if (all(ru > 0) && all(ru < 1))
{
    float2 r = Texture2DSampleLevel(Marks, MarksSampler, ru, 0).rg;
    c = lerp(c, done, r.r * smoothstep(-.004, .004, Count / 100 - r.g));
}
float2 nu = (px - float2(1160, 848)) / float2(146, 69.5);
if (all(nu > 0) && all(nu < 1) && NumberOn > 0)
{
    float many = Count > 99.5 ? 3 : Count > 9.5 ? 2 : 1;
    float x = (nu.x * 420 - 400) / 1.42 + (many + 1) * 74 - 8 + 3, cell = floor(x / 74);
    if (cell >= 0 && cell <= many)
    {
        float digit = 10;
        if (cell < many) digit = fmod(floor(Count / pow(10, many - 1 - cell) + .01), 10);
        float grain = point_ / 146 * 420 / 1.42 / 814 * 1024, mip = max(0, log2(grain));
        float ink = Texture2DSampleLevel(Number, NumberSampler, float2((digit * 74 + x - cell * 74) / 814, nu.y), mip).r * NumberOn;
        c = lerp(c, float3(.62, .58, .52) * (bright * 2.2 + .34), ink * .92);
    }
}

if (BarX.w > 0)
{
    float3 X = BarX.xyz, Y = BarY.xyz, Z = cross(X, Y);
    const float3 lamp = float3(.0021, 1.02, .95);
    const float2 box = float2(546, 7), wide = float2(382, 663);
    // Its shadow on the wall: from each point to the lamp, through three heights of the bar.
    float3 from = float3(at, 0) - BarAt.xyz, way = lamp - float3(at, 0);
    float3 lo = float3(dot(from, X), dot(from, Y), dot(from, Z)), ld = float3(dot(way, X), dot(way, Y), dot(way, Z));
    float shade = 0;
    for (int i = 0; i < 3; i++)
    {
        float t = (THICK * .5 * i - lo.z) / (abs(ld.z) > 1e-4 ? ld.z : 1e-4);
        if (t < 0 || t > .97) continue;
        float2 p = float2((lo.x + ld.x * t) / SMALL + 622, 622 - (lo.y + ld.y * t) / SMALL);
        float d = (Texture2DSampleLevel(Bar, BarSampler, (p - box) / wide, 0).a * 2 - 1) * 32, blur = 2.5 + 26 * t;
        shade = max(shade, smoothstep(-blur, blur, d));
    }
    c *= pow(1 - .62 * shade, 2.2);

    // The bar itself: its flat outline with thickness, walked from the front face to the back one.
    from = Eye.xyz - BarAt.xyz;
    lo = float3(dot(from, X), dot(from, Y), dot(from, Z));
    ld = float3(dot(ray, X), dot(ray, Y), dot(ray, Z));
    float depth = abs(ld.z) > 1e-4 ? ld.z : -1e-4, ta = (THICK - lo.z) / depth, tb = -lo.z / depth;
    float t = min(ta, tb), end = max(ta, tb), pace = max(length(ld.xy) / SMALL, 1e-3), best = -32, first = -32;
    float across = (end - t) * pace;
    float2 p = 0;
    for (int k = 0; k < 48; k++)
    {
        p = float2((lo.x + ld.x * t) / SMALL + 622, 622 - (lo.y + ld.y * t) / SMALL);
        float d = (Texture2DSampleLevel(Bar, BarSampler, (p - box) / wide, 0).a * 2 - 1) * 32;
        if (k == 0) first = d;
        best = max(best, d);
        if (d > (k == 0 ? 0 : -.8) || t >= end) break;
        t = min(end, t + max(-d, .8) / pace);
    }
    float cover = t > 0 ? saturate(best / clamp(point_ * t / Eye.z, .3, 4) + .5) : 0;
    // The side is met at an angle: there the first point inside is all of it.
    if (first <= 0 && best > -.8) cover = max(cover, smoothstep(4, 9, across));
    if (cover > 0)
    {
        float2 u = (p - box) / wide, g = float2(1.5, 0);
        float2 rise = float2(Texture2DSampleLevel(Bar, BarSampler, u + g.xy / wide, 0).a - Texture2DSampleLevel(Bar, BarSampler, u - g.xy / wide, 0).a,
            Texture2DSampleLevel(Bar, BarSampler, u - g.yx / wide, 0).a - Texture2DSampleLevel(Bar, BarSampler, u + g.yx / wide, 0).a);
        rise = -rise / max(length(rise), 1e-4);
        // Three points of bevel around the face, then the side.
        float edge = first > 0 ? saturate(1 - first / 3.3) : 1;
        float3 n = normalize(float3(rise * edge, first > 0 ? sqrt(max(1 - edge * edge, 0)) + .02 : 0));
        n = X * n.x + Y * n.y + Z * n.z;
        float3 view = -normalize(ray), spot = lamp - (Eye.xyz + ray * t), axis = normalize(float3(.0976, 1.22, .95));
        float mip = max(first > 0 ? 0 : 2.6, log2(point_ * 1.45));
        float3 tone = Texture2DSampleLevel(Bar, BarSampler, u, mip).rgb, gloss = lerp(.04, tone, .30);
        float3 soft = tone * .70 * .75 * float3(1, .905, .79), hard = 0;
        spot = normalize(spot);
        for (int j = 0; j < 2; j++)
        {
            float3 l = j == 0 ? spot : normalize(float3(-.5, 1.1, 3));
            float3 power = j == 0 ? 5 * smoothstep(.7317, .9305, dot(l, axis)) * float3(1, .896, .776) : 1.15 * float3(1, .888, .745);
            float nl = saturate(dot(n, l)), nv = saturate(dot(n, view)) + 1e-3;
            float3 h = normalize(l + view);
            float nh = saturate(dot(n, h)), a2 = .0311, f = nh * nh * (a2 - 1) + 1;
            float vis = .5 / (nl * sqrt(nv * nv * (1 - a2) + a2) + nv * sqrt(nl * nl * (1 - a2) + a2) + 1e-4);
            soft += tone * .70 * power * nl;
            hard += power * nl * a2 / (f * f) * vis * (gloss + (1 - gloss) * pow(1 - saturate(dot(view, h)), 5));
        }
        // The dark room it mirrors: one strip of light above and in front.
        float3 back = reflect(-view, n);
        float room = .30 * (.03 + 1.9 * exp((dot(back, float3(0, .894, .447)) - 1) / .13) + .12 * saturate(-back.x));
        float clear = smoothstep(.03, .30, dot(tone, .33));
        float3 steel = (soft / 3.14159 + tone * .70 * .30 * .25) * lerp(.45, 1.05, clear) + (hard / 3.14159 + room * gloss) * lerp(.10, 1, clear);
        c = lerp(c, steel, cover);
    }
}
// Lamp off: a cold trace of the cell, never pure black.
c = lerp(dot(c, float3(.3, .5, .2)) * float3(.030, .038, .052), c, On);
return c * exp(-max(beyond.x, beyond.y) / 40);
