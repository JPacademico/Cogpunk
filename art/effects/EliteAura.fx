// EliteAura.fx - Cogpunk 0.18.0: an elite's aura (ps_3_0; user: "rework the aura visual effect of the elite enemies, it is
// stiff and ugly currently. make it more visualy appealing but not overwelming"; until then a dashed ring sprite scaled five
// times up). Drawn additively over a square quad round the enemy (Content/Elites/EliteAuras.cs), its texture coordinates
// running 0..1 across it, the aura's colour in the vertex colour (its alpha the strength).
// The rim at uRadius px: two pixels of light, two brighter arcs sweeping slowly round it; inside it three bands of glow fading
// in over 10 px, brightened where the arcs pass; inside that a faint field (clear round the enemy itself, so its sprite isn't
// tinted) with thin pulses running outward from the middle every few seconds. uCalm (Reduce flashing) stops the arcs and the
// pulses. Every sample on the 2 px grid, every value in 64ths.
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/EliteAura.fxc art/effects/EliteAura.fx

sampler uImage0 : register(s0);
float uTime;
float uRadius;             // px: the aura's reach
float uQuad;               // px: the quad's side
float uSeed;               // the aura's own phase
float uCalm;               // 1: reduced flashing

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = (coords - 0.5) * uQuad;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float r = length(p);
    if (r > uRadius + 1.5)
        return float4(0.0, 0.0, 0.0, 0.0);
    float t = r / uRadius;
    float ang = atan2(p.y, p.x);
    float sweep = (1.0 - uCalm) * pow(saturate(cos(2.0 * (ang - uTime * 0.35 - uSeed))), 6.0);
    float glow = 0.0;
    float rim = abs(r - uRadius);
    if (rim < 1.5)
    {
        glow = 0.32 + 0.38 * sweep;
    }
    else if (r > uRadius - 10.0)
    {
        float d = uRadius - r;
        glow = (d < 4.0 ? 0.14 : (d < 7.0 ? 0.08 : 0.04)) * (1.0 + 0.8 * sweep);
    }
    else if (t > 0.22)
    {
        glow = 0.022 * saturate((t - 0.22) / 0.2);
        float wave = frac(t - uTime * 0.22 + uSeed * 0.1);
        if (uCalm < 0.5 && wave < 0.025)
            glow += 0.05 * t;
    }
    if (glow <= 0.0)
        return float4(0.0, 0.0, 0.0, 0.0);
    glow = floor(glow * 64.0 + 0.5) / 64.0;
    return float4(tint.rgb * glow, tint.a);
}

technique Technique1
{
    pass EliteAuraPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
