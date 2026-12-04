// ArtifactBloom.fx - Cogpunk 0.16.0: the glow under an artifact lying on the ground (ps_3_0), drawn additively on a quad
// round it before the items (Content/Artifacts/ArtifactAura.cs): a soft halo and a hot core, two sets of slow rays turning
// opposite ways and a breathing ring, cut into flat bands (pixel art's way: no smooth gradient) on the 2 px grid
// (uCells = the quad's half size in 2 px cells). The vertex colour is its hue, its alpha its strength. Works with or without
// the scene filter (ArtifactAura.fx), which does the bending.
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/ArtifactBloom.fxc art/effects/ArtifactBloom.fx

float uTime;
float uCells;

float4 MainPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float2 p = uv * 2.0 - 1.0;
    p = (floor(p * uCells) + 0.5) / uCells;
    float r = length(p);
    if (r >= 1.0)
        return float4(0.0, 0.0, 0.0, 0.0);
    float ang = atan2(p.y, p.x);
    float halo = pow(saturate(1.0 - r), 2.4);
    float core = pow(saturate(1.0 - r * 2.6), 2.0);
    float rays = pow(saturate(cos(ang * 4.0 + uTime * 0.6)), 16.0) * (1.0 - r);
    float rays2 = pow(saturate(cos(ang * 6.0 - uTime * 0.9 + 1.3)), 22.0) * (1.0 - r) * 0.7;
    float ring = exp(-pow((r - 0.62 - 0.04 * sin(uTime * 2.1)) * 12.0, 2.0)) * 0.45;
    float v = halo * 0.5 + core * 0.7 + (rays + rays2) * 0.65 + ring;
    v = floor(saturate(v) * 6.0) / 6.0;
    return float4(tint.rgb * v, tint.a);
}

technique Technique1
{
    pass ArtifactBloom
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
