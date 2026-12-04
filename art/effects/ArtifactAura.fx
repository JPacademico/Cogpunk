// ArtifactAura.fx - Cogpunk 0.16.0: the light-bending aura round an artifact lying on the ground (ps_3_0). A scene filter
// (Filters.Scene "Cogpunk:ArtifactAura", Content/Artifacts/ArtifactAura.cs) run on the finished world image, the way screen
// post-processing mods bend and light the scene (a filter samples the captured screen): round each artifact (uArtifacts:
// centre and radius in world px, strength) the scene is pulled in towards it and twisted round it, shimmering like heat over
// a value noise that drifts, its colours parting a little where it bends most, with a breathing ring of light and slow rays
// in the artifacts' jade and gold. The item itself (the inner fifth) stays sharp; every bend is snapped to whole 2 px steps
// so the sprites' pixels stay whole. Vanilla's ScreenShaderData sets the u* uniforms below (decompiled Apply).
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/ArtifactAura.fxc art/effects/ArtifactAura.fx

sampler uImage0 : register(s0);
float3 uColor;             // jade
float3 uSecondaryColor;    // gold
float uOpacity;
float uTime;
float2 uViewTopLeft;       // the view's top-left, world px (zoom folded in): set by ArtifactAuraShaderData (0.17.0); vanilla's
                           // uScreenPosition is shifted by offScreenRange (decompiled ScreenShaderData.Apply) and put the bend
                           // 192 px off the item
float2 uViewSize;          // the view's size, world px
float uIntensity;
float4 uArtifacts[2];      // xy centre, z radius (world px), w strength (0: unused)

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
    float2 offset = float2(0.0, 0.0);
    float3 glow = float3(0.0, 0.0, 0.0);
    float n = Noise(cell * 0.045 + float2(uTime * 0.9, -uTime * 0.7));
    [unroll] for (int k = 0; k < 2; k++)
    {
        float4 a = uArtifacts[k];
        float2 d = cell - a.xy;
        float r = length(d);
        float t = r / max(a.z, 1.0);
        float w = a.w * step(t, 1.0);
        float ang = atan2(d.y, d.x);
        float2 dir = d / max(r, 0.001);
        float2 tang = float2(-dir.y, dir.x);
        float inner = smoothstep(0.2, 0.36, t);
        float outer = 1.0 - smoothstep(0.7, 1.0, t);
        float band = inner * outer * w;
        float swirl = sin(ang * 3.0 + uTime * 1.8 - t * 6.0);
        offset += (-dir * (5.0 + 7.0 * n) + tang * (6.0 * swirl)) * band;
        float ring = exp(-pow((t - 0.56 - 0.05 * sin(uTime * 2.3)) * 10.0, 2.0));
        float rays = pow(saturate(cos(ang * 5.0 + uTime * 0.8 + n * 1.5)), 10.0) * (1.0 - t) * inner;
        float3 c = lerp(uColor, uSecondaryColor, 0.5 + 0.5 * sin(uTime * 2.4 + ang * 2.0));
        glow += c * (ring * 0.24 + rays * 0.32) * w;
    }
    offset = round(offset * 0.5) * 2.0;
    float2 uv = coords + offset / uViewSize;
    float2 split = offset / uViewSize * 0.45;
    float4 colour;
    colour.r = tex2D(uImage0, uv + split).r;
    colour.g = tex2D(uImage0, uv).g;
    colour.b = tex2D(uImage0, uv - split).b;
    colour.a = 1.0;
    colour.rgb += glow * uIntensity * uOpacity;
    return colour;
}

technique Technique1
{
    pass ArtifactAuraPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
