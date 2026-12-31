// AscensionCircle.fx - Cogpunk 0.101.0: the power in the Ascension Table's basin (user, 2026-12-31: "ensure cool ascention table menu and tabs"). It wells up under the item, turns with the cog ring and runs out along the
// carved lines: arms of plasma wound round the middle, in the colour of the tab that is open. While the table works (uWork) it rises and whitens; when it has worked a ring of light runs outwards (uFlash).
// Content/Ascension/UI/AscensionFx.cs draws it as light (added) over the window's art, under the ring and the slot. s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. On the window's own 2 px grid,
// in bands with a dithered edge. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader).
// Compile: python -P tools/compile_fx.py art/effects/AscensionCircle.fx Assets/Effects/AscensionCircle.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds
float uSize;               // px: the quad's side
float3 uColor;             // the tab's
float3 uHot;               // what it goes to where it is strongest
float uTurn;               // turns the ring has made
float uWork;               // 0 at rest .. 1 at work
float uFlash;              // 0 .. 1: how far the ring of light has run (0: none)
float uCalm;               // 1: reduced flashing

static const float TAU = 6.28318531;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float4 CirclePS(float2 coords : TEXCOORD0) : COLOR0
{
    float2 cell = floor(coords * uSize * 0.5);
    float2 p = (cell * 2.0 + 1.0) / uSize * 2.0 - 1.0;                 // -1..1
    float r = length(p) + 0.0001;
    float a = atan2(p.y, p.x) / TAU;

    // three arms wound round the middle, torn by the noise that streams inwards
    float wind = a * 3.0 + r * 1.35 - uTurn * 3.0 - uTime * 0.05;
    float soft = tex2D(uNoise, float2(a * 2.0 + r * 0.7 - uTurn * 0.6, r * 0.9 + uTime * (0.05 + 0.10 * uWork))).r;
    float vein = tex2D(uNoise, float2(a * 3.0 - r * 0.5 + uTime * 0.03, r * 1.3 + uTime * 0.12)).g;
    float arm = 0.5 + 0.5 * cos((wind + (soft - 0.5) * 0.9) * TAU);
    float inside = saturate((0.985 - r) * 9.0) * saturate((r - 0.20) * 4.0);
    float body = arm * arm * (0.30 + 0.75 * soft) + vein * vein * (0.22 + 0.5 * uWork);
    body *= inside * (0.74 + 0.40 * uWork) * (1.12 - 0.50 * r);

    // the well in the middle, behind the item
    float well = saturate(1.0 - r * 2.3);
    well = well * well * (0.62 + 0.75 * uWork) * (0.90 + 0.10 * sin(uTime * 2.1));

    // the ring of light that runs out when it is done
    float front = (r - uFlash * 1.15) * 11.0;
    float ring = exp(-front * front) * saturate(uFlash * 40.0) * (1.0 - uFlash) * (1.25 - 0.75 * uCalm);
    float after = saturate(uFlash * 40.0) * (1.0 - uFlash) * (1.0 - uFlash) * saturate(1.0 - r) * (0.55 - 0.40 * uCalm);

    float v = body + well + ring + after;
    v = floor(saturate(v) * 7.0 + 0.5 + Bayer(cell) * 0.75) / 7.0;     // in bands
    float hot = saturate((v - 0.42) * 1.7);
    float3 c = lerp(uColor * (0.55 + 0.45 * v), uHot, hot * hot) * v;
    return float4(c * step(r, 1.0), 1.0);
}

technique Circle
{
    pass P0
    {
        PixelShader = compile ps_3_0 CirclePS();
    }
}
