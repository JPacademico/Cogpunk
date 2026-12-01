// Draw on a SpriteBatch quad with Additive blending. The vertex tint supplies
// the halo colour and its alpha controls the intensity of the pulse.
float4 JadeSpiritGlow(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float2 offset = uv * 2.0 - 1.0;
    float falloff = saturate(1.0 - dot(offset, offset));
    float halo = falloff * falloff;
    float core = halo * halo;
    return float4(tint.rgb * (0.8 + 0.2 * core), tint.a * (0.65 * halo + 0.35 * core));
}

technique Technique1
{
    pass Pass1
    {
        PixelShader = compile ps_2_0 JadeSpiritGlow();
    }
}
