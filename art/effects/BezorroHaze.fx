// BezorroHaze.fx - Cogpunk 0.44.0: the distortion round Bezorro as he charges his last dash behind his shield (user: "cool
// visual increasing distorcion arround him for the charge effect"). A scene filter (Filters.Scene "Cogpunk:BezorroHaze",
// Content/Bosses/Bezorro/BezorroHaze.cs) run on the finished world image: round him (uHaze: centre and radius in world px,
// the charge 0..1) the scene ripples in rings that run inwards, shimmers over a drifting value noise and parts its colours,
// harder as the charge grows, while a ring of his violet light closes in on him. Every bend is a whole 2 px step (the
// sprites' pixels stay whole). Branch-free (no early returns, no if: the 0.19.1 lesson, cogpunk-dev skill §3.15).
// Compile: python -P tools/compile_fx.py art/effects/BezorroHaze.fx Assets/Effects/BezorroHaze.fxc --op --gfa

sampler uImage0 : register(s0);
float3 uColor;             // his violet
float uOpacity;
float uTime;
float uIntensity;
float2 uViewTopLeft;       // the view's top-left, world px (SceneFilterView)
float2 uViewSize;          // the view's size, world px
float4 uHaze;              // xy centre, z radius (world px), w the charge 0..1

float Hash(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

float Noise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = Hash(i);
    float b = Hash(i + float2(1.0, 0.0));
    float c = Hash(i + float2(0.0, 1.0));
    float d = Hash(i + float2(1.0, 1.0));
    return lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y);
}

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float2 world = uViewTopLeft + coords * uViewSize;
    float2 cell = (floor(world * 0.5) + 0.5) * 2.0;
    float2 d = cell - uHaze.xy;
    float r = length(d);
    float t = r / max(uHaze.z, 1.0);
    float s = saturate(uHaze.w);
    float2 dir = d / max(r, 0.001);
    float2 tang = float2(-dir.y, dir.x);
    float inside = 1.0 - smoothstep(0.82, 1.0, t);
    float fall = inside * smoothstep(0.04, 0.22, t);
    float rings = sin(t * 24.0 + uTime * 9.0);
    float n = Noise(cell * 0.055 + float2(uTime * 1.7, -uTime * 1.3)) - 0.5;
    float amount = s * s * fall * uIntensity;
    float2 offset = dir * rings * (2.0 + 9.0 * s) * amount + tang * n * 16.0 * amount;
    offset = round(offset * 0.5) * 2.0;
    float2 uv = coords + offset / uViewSize;
    float2 split = offset / uViewSize * 0.6;
    float4 c;
    c.r = tex2D(uImage0, uv + split).r;
    c.g = tex2D(uImage0, uv).g;
    c.b = tex2D(uImage0, uv - split).b;
    c.a = 1.0;
    float q = (t - (1.0 - s) * 0.85 - 0.08) * 11.0;
    float ring = exp(-q * q) * s * inside;
    c.rgb += uColor * (ring * 0.38 + amount * 0.07) * uOpacity;
    return c;
}

technique Technique1
{
    pass BezorroHazePass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
