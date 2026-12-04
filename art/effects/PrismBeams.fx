// PrismBeams.fx - Cogpunk 0.16.0: the Fungimancer's prism volleys (ps_3_0), one quad over the part of a volley's box that is
// on screen (Content/Bosses/Fungimancer/Projectiles/PrismVolley.cs). Every beam comes from the same comb math the C# hit test
// uses: beams uWidth wide every uPeriod across uNormal (offset uOffset), running along uDir from the box's side uAlongMin.
// The telegraph (uMode 0) is a 2 px dashed line down each beam's middle whose dashes run the way the beams will go; the
// beams (uMode 1) are three flat bands of their rainbow colour (a step down at the edges, the colour, a hot core) that sweep
// across the box up to uFront, with a white head while they sweep. Every pixel is snapped to the sprites' 2 px grid. Drawn
// additively (the alpha is the strength).
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/PrismBeams.fxc art/effects/PrismBeams.fx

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
    if (abs(rel.x) > uHalf.x || abs(rel.y) > uHalf.y)
        return float4(0.0, 0.0, 0.0, 0.0);

    float along = dot(rel, uDir) - uAlongMin;
    float s = dot(rel, uNormal) - uOffset;
    float k = floor(s / uPeriod);
    float r = s - k * uPeriod;
    float3 col = Rainbow(k + floor(uTime * 6.0));

    if (uMode < 0.5)
    {
        float mid = abs(r - uWidth * 0.5);
        float dash = frac((along - uTime * 220.0) / 28.0);
        if (mid < 1.5 && dash < 0.55)
            return float4(col, uStrength);
        return float4(0.0, 0.0, 0.0, 0.0);
    }

    if (r >= uWidth || along > uFront)
        return float4(0.0, 0.0, 0.0, 0.0);
    float t = r / uWidth;
    float edge = min(t, 1.0 - t);
    float3 c = col * 0.55;
    if (edge > 0.12)
        c = col;
    if (edge > 0.30)
        c = lerp(col, float3(1.0, 1.0, 1.0), 0.55);
    if (uHead > 0.5 && uFront - along < 24.0)
        c = float3(1.0, 0.97, 0.92);
    return float4(c, uStrength);
}

technique Technique1
{
    pass PrismBeams
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
