// PrismBeams.fx - Cogpunk 0.20.0: the Fungimancer's prism volleys (ps_3_0), upgraded with lateral shader bloom & travelling
// harmonic shimmer while keeping the 2px-grid core and safe-lane clarity intact.
// Compile: fxc /T fx_2_0 /Op /Gfa /Fo Assets/Effects/PrismBeams.fxc art/effects/PrismBeams.fx

float2 uQuadTopLeft;      // world px
float2 uQuadSize;         // world px
float2 uScreenPosition;   // Main.screenPosition
float2 uCenter;           // the comb's centre (world px)
float2 uHalf;             // the box's half size
float2 uDir;              // along the beams, away from the side they come from
float2 uNormal;           // across the beams
float uPeriod;            // a beam and a safe lane
float uWidth;             // a beam
float uOffset;            // where the comb starts across
float uAlongMin;          // the box's edge on the beams' own side, along uDir
float uFront;             // how far along the beams have swept
float uHead;              // 1 while they sweep (the white head)
float uMode;              // 0 telegraph, 1 beams
float uStrength;          // 0..1
float uTime;              // Main.GlobalTimeWrappedHourly
float3 uColors[8];        // the fight's palette rainbow (Spectrum.Colors)

float3 Rainbow(float index)
{
    float i = index - floor(index / 8.0) * 8.0;
    float3 c = uColors[0];
    [unroll] for (int k = 1; k < 8; k++)
    {
        c = (i >= k - 0.5) ? uColors[k] : c;
    }
    return c;
}

float4 MainPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float2 world = uQuadTopLeft + uv * uQuadSize;
    float2 screen = floor((world - uScreenPosition) * 0.5) * 2.0 + 1.0;
    world = screen + uScreenPosition;
    float2 rel = world - uCenter;
    float inside = step(abs(rel.x), uHalf.x) * step(abs(rel.y), uHalf.y);

    float along = dot(rel, uDir) - uAlongMin;
    float s = dot(rel, uNormal) - uOffset;
    float k = floor(s / uPeriod);
    float r = s - k * uPeriod;
    float index = k + floor(uTime * 6.0);
    float3 col = Rainbow(index);

    float mid = abs(r - uWidth * 0.5);
    float dash = frac((along - uTime * 220.0) / 28.0);
    float teleCore = step(mid, 1.5) * step(dash, 0.55);
    float teleHalo = pow(saturate(1.0 - mid / 5.5), 2.4) * 0.28 * step(dash, 0.65);

    float pulse = 0.86 + 0.14 * sin(along * 0.09 - uTime * 22.0);
    float distLeft = r - uWidth;
    float distRight = uPeriod - r;
    float haloDist = min(distLeft, distRight);
    float3 neighborCol = Rainbow(index + step(distRight, distLeft));
    float halo = pow(saturate(1.0 - haloDist / 12.0), 2.5) * 0.42 * pulse;

    float t = r / uWidth;
    float edge = min(t, 1.0 - t);
    float3 core = col * lerp(0.62, 1.0, step(0.12, edge));
    core = lerp(core, lerp(col, float3(1.0, 1.0, 1.0), 0.62), step(0.30, edge)) * pulse;
    core = lerp(core, float3(1.0, 0.98, 0.94), uHead * step(uFront - along, 24.0));
    float3 beam = lerp(core, neighborCol * halo * halo, step(uWidth, r)) * step(along, uFront);
    float3 telegraph = col * lerp(teleHalo * teleHalo, 1.0, teleCore);
    return float4(lerp(telegraph, beam, uMode), uStrength * inside);
}

technique Technique1
{
    pass PrismBeams
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
