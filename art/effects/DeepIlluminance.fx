// DeepIlluminance.fx — Cogpunk 0.11.0 Batched Dynamic Shader Illuminance (ps_3_0)
// Renders all visible light-emitting props across Coghaven, Westworld, Fundamental Ruins,
// and the five Fundamental Stones in ONE single SpriteBatch pass with zero uniform flushes.
//
// Atlas quadrant encoding via TEXCOORD0.x:
//   [0.00 .. 0.25): Profile 0 — Paper Lantern warm silk diffusion & rose-amber shadow scatter (Coghaven)
//   [0.25 .. 0.50): Profile 1 — Hooded Metal Light incandescent bulb + downward volumetric gaslight cone (Westworld)
//   [0.50 .. 0.75): Profile 2 — Arcane Monolith & Puzzle Rune vertical pillar + caustic wave (Fundamental Stones & Ruins)
//   [0.75 .. 1.00]: Profile 3 — Bioluminescent Flora dome & drifting spore shimmer (Ruins & Coghaven foliage)

sampler2D uAtlas : register(s0);

float uTime;        // Main.GlobalTimeWrappedHourly (0 when ReduceFlashing is enabled)
float uExposure;    // Global exposure * CogpunkClientConfig.EffectDensity

float4 MainPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    // Decode profile index (0..3) and local [-1..+1]x[-1..+1] coordinates
    float clampedX = clamp(uv.x, 0.0005, 0.9995);
    float mode = floor(clampedX * 4.0);
    float2 local01 = float2(clampedX * 4.0 - mode, clamp(uv.y, 0.0, 1.0));
    float2 p = local01 * 2.0 - 1.0;

    // Subtle 2x pixel-art grid quantization + Bayer-like micro-step so bloom respects Terraria's pixel aesthetic
    float2 qp = round(p * 36.0) / 36.0;
    float r2 = dot(qp, qp);
    if (r2 >= 1.0)
        return float4(0.0, 0.0, 0.0, 0.0);

    float fall = saturate(1.0 - r2);
    float deepScatter = fall * fall;
    float midHalo = deepScatter * fall;
    float core = 0.0;
    float shapeMask = 1.0;
    float shimmer = 1.0;

    float3 baseCol = tint.rgb;
    float3 deepCol = baseCol * float3(0.72, 0.52, 0.88);
    float3 hotCol = saturate(baseCol * 1.45 + float3(0.32, 0.30, 0.26));

    if (mode < 0.5)
    {
        // Profile 0: Paper Lantern — rounded warm oiled-paper box core + wide cinnabar-peach bounce scatter
        float2 boxP = abs(qp) * float2(1.18, 0.96);
        float boxDist = pow(boxP.x, 2.2) + pow(boxP.y, 1.8);
        float silkCore = saturate(1.0 - boxDist * 2.4);
        core = silkCore * silkCore;
        shimmer = 0.94 + 0.06 * sin(uTime * 3.4 + qp.y * 4.0);
        deepCol = float3(baseCol.r * 0.95, baseCol.g * 0.44, baseCol.b * 0.36);
        hotCol = float3(1.0, 0.95, 0.80);
    }
    else if (mode < 1.5)
    {
        // Profile 1: Westworld Hooded Metal Light — top brass filament + downward volumetric gaslight cone
        float2 bulbDelta = qp - float2(0.0, -0.36);
        float bulbFall = saturate(1.0 - dot(bulbDelta, bulbDelta) * 5.2);
        core = bulbFall * bulbFall * bulbFall;

        // Downward widening cone below the metal shade (attenuated above y = -0.38)
        float downY = saturate((qp.y + 0.42) / 1.42);
        float halfWidth = 0.16 + downY * 0.78;
        float coneX = saturate(1.0 - abs(qp.x) / halfWidth);
        float hoodCut = smoothstep(-0.55, -0.26, qp.y);
        float coneRay = coneX * coneX * hoodCut * (1.0 - downY * 0.45);

        shapeMask = lerp(0.38, 1.32, coneRay);
        shimmer = 0.93 + 0.07 * sin(uTime * 4.8 + qp.x * 9.0 - qp.y * 5.0);
        deepCol = float3(baseCol.r * 0.92, baseCol.g * 0.54, baseCol.b * 0.22);
        hotCol = float3(1.0, 0.94, 0.74);
    }
    else if (mode < 2.5)
    {
        // Profile 2: Fundamental Stone & Puzzle Runes — anisotropic vertical arcane pillar + caustic wave
        // Soft inner core preserves crisp carved _Glow/_Awake rune linework while casting deep outer illuminance!
        float2 pillar = qp * float2(1.28, 0.82);
        float pFall = saturate(1.0 - dot(pillar, pillar));
        core = pow(saturate(1.0 - dot(qp * float2(1.7, 1.15), qp * float2(1.7, 1.15))), 3.0) * 0.34;
        midHalo = pFall * pFall * pFall * 0.72;
        deepScatter = pFall * pFall * 1.15;
        float caustic = sin(qp.y * 8.5 + uTime * 2.1) * cos(qp.x * 7.0 - uTime * 1.6);
        shimmer = 0.90 + 0.12 * caustic;
        deepCol = (baseCol.r > baseCol.b)
            ? float3(baseCol.r * 0.90, baseCol.g * 0.52, baseCol.b * 0.20)
            : float3(baseCol.r * 0.52 + 0.08, baseCol.g * 0.58, baseCol.b * 1.08);
        hotCol = saturate(baseCol * 1.20 + float3(0.20, 0.24, 0.30));
    }
    else
    {
        // Profile 3: Bioluminescent Ruins & Coghaven Foliage — ground-hugged botanical dome + gentle spore breath
        float2 domeP = float2(qp.x * 1.08, (qp.y - 0.14) * 1.16);
        float dFall = saturate(1.0 - dot(domeP, domeP));
        deepScatter = dFall * dFall;
        midHalo = deepScatter * dFall;
        core = midHalo * dFall * 0.75;
        shimmer = 0.90 + 0.10 * sin(uTime * 2.3 + qp.x * 5.0 - qp.y * 4.0);
        deepCol = baseCol * float3(0.48, 0.82, 0.94);
        hotCol = saturate(baseCol * 1.30 + float3(0.24, 0.36, 0.34));
    }

    float3 col = deepCol * (deepScatter * 0.42)
               + baseCol * (midHalo * 0.78)
               + hotCol  * (core * 0.95);

    float intensity = tint.a * uExposure * shapeMask * shimmer;
    return float4(col * intensity, 0.0);
}

technique Technique1
{
    pass Pass1
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
