// BubbleShield.fx - Cogpunk 0.18.0: the Fundamental Stones' shields as lit bubbles that mirror the world round them (ps_3_0;
// user: "remove the internal lines grid from the shield of the fundamental stones, so they look more like a bubble visualy
// pleasing shield. Also improve the shield visuals adding shadder light effects and reflection to it (like a mirror
// reflection, but weaker like water reflection)"). A scene filter (Filters.Scene "Cogpunk:FundamentalShield",
// Content/Secrets/FundamentalShieldFilter.cs) run on the finished world image.
// uBubbles: up to four bubbles in world px (centre x, y; half width, half height; 0: none), each an ellipse standing on the
// floor uSink of its half height under its centre and cut flat there. Inside one: what's behind it, shimmering a little more
// towards the rim (a film of aether); the world round it mirrored through its centre and out past its rim (a convex mirror),
// weak (10% in the middle to 42% at the rim, like the water's reflection); a faint fill of aether light; a banded rim whose
// hue drifts round it (a soap film); the light from the top-left: a curved window, a glint, a dim echo low on the right.
// Every sample on the 2 px grid, the rim in four bands. uViewTopLeft / uViewSize: the view in world px (vanilla's
// uScreenPosition is shifted by offScreenRange, Core/Visuals/SceneFilterView.cs).
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/BubbleShield.fxc art/effects/BubbleShield.fx

sampler uImage0 : register(s0);
float uOpacity;
float uTime;
float2 uViewTopLeft;
float2 uViewSize;
float4 uBubbles[4];
float uSink;
float uStrength;           // 0..1: the bubbles' pulse
float3 uFilm;              // the aether light
float3 uFilm2;             // the film's second hue

float3 SceneAt(float2 world)
{
    float2 uv = saturate((world - uViewTopLeft) / uViewSize);
    return tex2Dlod(uImage0, float4(uv, 0.0, 0.0)).rgb;
}

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float4 scene = tex2D(uImage0, coords);
    float2 world = uViewTopLeft + coords * uViewSize;
    world = floor(world / 2.0) * 2.0 + 1.0;
    [unroll]
    for (int k = 0; k < 4; k++)
    {
        float4 b = uBubbles[k];
        if (b.z > 0.0 && world.y <= b.y + uSink * b.w)
        {
            float2 q = (world - b.xy) / b.zw;
            float r2 = dot(q, q);
            if (r2 < 1.0)
            {
                float r = sqrt(r2);
                float nz = sqrt(1.0 - r2);
                float fres = (1.0 - nz) * (1.0 - nz);
                float wob = sin(world.y * 0.21 + uTime * 1.7) * sin(world.x * 0.13 - uTime * 1.1);
                float2 behind = floor((world + float2(wob, -wob) * (0.5 + 2.0 * fres)) / 2.0) * 2.0 + 1.0;
                float3 col = SceneAt(behind);
                float2 mir = floor((b.xy - q * b.zw * (1.25 + fres)) / 2.0) * 2.0 + 1.0;
                float3 refl = SceneAt(mir) * float3(0.86, 0.90, 1.0);
                col = lerp(col, refl, uStrength * (0.10 + 0.32 * fres));
                col += uFilm * 0.05 * uStrength;
                float rim = floor(saturate((r - 0.82) / 0.18) * 4.0 + 0.5) / 4.0;
                float ang = atan2(q.y, q.x);
                float hue = 0.5 + 0.5 * sin(ang * 2.0 + uTime * 0.6 + r * 5.0);
                col += lerp(uFilm, uFilm2, hue * 0.6) * rim * 0.55 * uStrength;
                float spec = 0.0;
                if (r > 0.68 && r < 0.79 && ang > -2.79 && ang < -1.88)
                    spec = 0.55;
                if (length(q - float2(-0.34, -0.38)) < 0.06)
                    spec = 0.8;
                if (length(q - float2(0.44, 0.36)) < 0.07)
                    spec = max(spec, 0.25);
                col += spec * uStrength;
                scene.rgb = lerp(scene.rgb, saturate(col), uOpacity);
                return scene;
            }
        }
    }
    return scene;
}

technique Technique1
{
    pass BubbleShieldPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
