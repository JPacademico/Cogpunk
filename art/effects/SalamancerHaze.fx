// SalamancerHaze.fx - Cogpunk 0.78.0: what the Salamancer's last charge does to the air of her hall (user: "ensure a very cool effect for this attack"; and, a
// day later, up to the quality of XG-07 Mars' beam). A scene filter (Filters.Scene "Cogpunk:SalamancerHaze", Content/DisposalFacility/Boss/SalamancerHaze.cs) run
// on the finished picture of the world:
//   uSun    xy the light over her mouth, z how far it reaches (world px), w 0..1: everything near it is drawn in and round, in ripples that run inwards
//   uShock  xy where it went off, z how far its front has come (px), w 0..1: a wall of bent light, its crest bright, its colours parted
//   uBeam   x the beam's axis, y her mouth (world px), z half its width, w 0..1: the air beside it boils
// Every bend is a whole 2 px step (the sprites' pixels stay whole). Branch-free (no early returns, no if: the 0.19.1 lesson, cogpunk-dev skill, 3.15).
// Compile: python -P tools/compile_fx.py art/effects/SalamancerHaze.fx Assets/Effects/SalamancerHaze.fxc --op --gfa

sampler uImage0 : register(s0);
float3 uColor;             // her green
float uOpacity;
float uTime;
float uIntensity;
float2 uViewTopLeft;       // the view's top-left, world px (SceneFilterView)
float2 uViewSize;          // the view's size, world px
float4 uSun;
float4 uShock;
float4 uBeam;

float Hash(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

float Noise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(Hash(i), Hash(i + float2(1.0, 0.0)), f.x), lerp(Hash(i + float2(0.0, 1.0)), Hash(i + float2(1.0, 1.0)), f.x), f.y);
}

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float2 world = uViewTopLeft + coords * uViewSize;
    float2 cell = (floor(world * 0.5) + 0.5) * 2.0;

    // drawn in: seen from here, what is further out, turned a little
    float2 d = cell - uSun.xy;
    float r = max(length(d), 0.001);
    float2 dir = d / r;
    float near = saturate(1.0 - r / max(uSun.z, 1.0)) * smoothstep(70.0, 150.0, r);       // not the sun itself: it stays sharp
    float pull = near * near * (3.0 - 2.0 * near) * uSun.w;
    float ripple = sin(r * 0.050 + uTime * 13.0) * near * uSun.w;
    float2 bend = dir * (pull * 30.0 + ripple * 5.0) + float2(-dir.y, dir.x) * pull * 20.0;

    // the front of it
    float2 e = cell - uShock.xy;
    float s = max(length(e), 0.001);
    float band = (s - uShock.z) / 62.0;
    float crest = exp(-band * band) * uShock.w;
    float wake = exp(-max(0.0, -band) * 0.55) * step(band, 0.0) * uShock.w;       // what it has just passed over still rings
    bend -= e / s * (crest * 34.0 + sin(band * 9.0) * wake * 6.0);

    // the heat beside the beam
    float above = saturate((uBeam.y + 40.0 - cell.y) / 90.0);
    float away = max(0.0, abs(cell.x - uBeam.x) - uBeam.z);
    float hot = exp(-away / 120.0) * smoothstep(4.0, 36.0, away) * above * uBeam.w;       // the air, not the beam
    float n = Noise(float2(cell.x * 0.045, cell.y * 0.020 + uTime * 14.0)) - 0.5;
    float n2 = Noise(float2(cell.x * 0.030 + 7.0, cell.y * 0.055 + uTime * 9.0)) - 0.5;
    bend += float2(n * 22.0, n2 * 10.0) * hot;

    float2 margin = min(coords, 1.0 - coords) * uViewSize;
    bend *= saturate(min(margin.x, margin.y) / 60.0);                 // there is nothing past the edge of the screen to bend in
    bend = round(clamp(bend * uIntensity, -44.0, 44.0) * 0.5) * 2.0;
    float2 uv = coords + bend / uViewSize;
    float2 split = bend / uViewSize * (0.10 + 0.55 * crest + 0.06 * pull);
    float4 c;
    c.r = tex2D(uImage0, uv + split).r;
    c.g = tex2D(uImage0, uv).g;
    c.b = tex2D(uImage0, uv - split).b;
    c.a = 1.0;
    c.rgb += uColor * (crest * 0.42 + wake * 0.05) * uOpacity;
    return c;
}

technique Technique1
{
    pass SalamancerHazePass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
