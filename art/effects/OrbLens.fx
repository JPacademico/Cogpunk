// OrbLens.fx - Cogpunk 0.95.0: the Orbullom's black hole bends the picture round itself (user: "summons a black hole ... and them implodes (cool effect)").
// A scene filter (Filters.Scene "Cogpunk:OrbLens", Content/Artifacts/Orbullom/OrbHole.cs) run on the finished world image, the hole's own picture in it: inside of its body (uShock.w) nothing moves. Round it (uHole:
// centre and reach in world px, strength 0..1.6) the world is drawn in: what is seen at a spot lies further out and a little further round, the more so the nearer it is, and darker. As it bursts a wave runs out
// (uShock: where its ring stands, how wide it is, how many px it pushes), its colours parted. Every bend is a whole 2 px step (the sprites' pixels stay whole). Branch-free (no early returns, no if: the 0.19.1
// lesson, cogpunk-dev skill 3.15).
// Compile: python -P tools/compile_fx.py art/effects/OrbLens.fx Assets/Effects/OrbLens.fxc --op --gfa

sampler uImage0 : register(s0);
float3 uColor;             // its violet
float uOpacity;
float uTime;
float uIntensity;
float2 uViewTopLeft;       // the view's top-left, world px (SceneFilterView)
float2 uViewSize;          // the view's size, world px
float4 uHole;              // xy centre, z reach (world px), w strength
float4 uShock;             // x the wave's radius, y its width, z how far it pushes, w the hole's body (world px)

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float2 world = uViewTopLeft + coords * uViewSize;
    float2 cell = (floor(world * 0.5) + 0.5) * 2.0;
    float2 d = cell - uHole.xy;
    float r = max(length(d), 1.0);
    float2 dir = d / r;
    float t = r / max(uHole.z, 1.0);
    float s = max(uHole.w, 0.0) * uIntensity * uOpacity;
    float body = max(uShock.w, 1.0);
    float inside = 1.0 - smoothstep(0.40, 1.0, t);
    float near = exp(-max(r - body, 0.0) / 95.0) * smoothstep(body * 0.92, body * 1.16, r) * inside * s;
    float turn = 0.62 * near;
    float c = cos(turn);
    float n = sin(turn);
    float2 from = float2(dir.x * c - dir.y * n, dir.x * n + dir.y * c) * (r + 54.0 * near);
    float q = (r - uShock.x) / max(uShock.y, 1.0);
    float push = uShock.z * exp(-q * q) * uOpacity;
    from -= dir * push;
    float2 offset = round((from - d) * 0.5) * 2.0;
    float2 split = round(dir * push * 0.18) * 2.0 / uViewSize;
    float2 uv = coords + offset / uViewSize;
    float4 col;
    col.r = tex2D(uImage0, uv - split).r;
    col.g = tex2D(uImage0, uv).g;
    col.b = tex2D(uImage0, uv + split).b;
    col.a = 1.0;
    float dark = saturate(s) * inside * (1.0 - t) * smoothstep(body * 0.92, body * 1.16, r);
    col.rgb *= 1.0 - 0.45 * dark;
    col.rgb += uColor * (0.10 * dark + 0.012 * push);
    return col;
}

technique Technique1
{
    pass OrbLensPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
