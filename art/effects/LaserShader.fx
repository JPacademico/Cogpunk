// LaserShader.fx - Cogpunk 0.20.0: Batched dynamic laser illuminance, plasma harmonics, and lens bloom (ps_3_0).
// One deferred additive batch. COLOR0 stores RGB and strength, or alpha zero for rainbow beams (R strength, G telegraph).
// TEXCOORD0 runs along the whole beam and across its aura.
// Compile: fxc /T fx_2_0 /Op /Gfa /Fo Assets/Effects/LaserShader.fxc art/effects/LaserShader.fx

float uTime;

float3 PrismaticSpectrum(float phase)
{
    float3 hue = saturate(abs(frac(phase + float3(0.0, 0.666667, 0.333333)) * 6.0 - 3.0) - 1.0);
    return lerp(float3(0.16, 0.20, 0.18), float3(0.98, 0.91, 0.96), hue);
}

float4 MainPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float rainbow = 1.0 - step(0.02, tint.a);
    float strength = lerp(tint.a, tint.r, rainbow);
    float telegraph = rainbow * step(0.5, tint.g);
    float3 baseCol = lerp(tint.rgb, PrismaticSpectrum(uv.x * 5.5 - uTime * 2.8), rainbow);

    // Lateral distance from beam centerline (0 = axis, 1 = outer aura edge)
    float d = abs(uv.y - 0.5) * 2.0;

    // Smooth cap fade at the ends + muzzle/impact radial lens flare near uv.x = 0.04 and 0.96
    float endFade = smoothstep(0.0, 0.045, uv.x) * smoothstep(0.0, 0.045, 1.0 - uv.x);

    // Travelling plasma harmonics along the laser
    float waveFast = sin(uv.x * 46.0 - uTime * 24.0) * 0.5 + 0.5;
    float waveFine = sin(uv.x * 110.0 + uTime * 16.0 + d * 5.0) * 0.5 + 0.5;
    float pulse = 0.82 + 0.18 * (waveFast * 0.65 + waveFine * 0.35);

    float dash = step(0.42, frac(uv.x * 28.0 - uTime * 4.5));
    float teleGlow = pow(saturate(1.0 - d), 3.2) * (0.20 + 0.45 * dash);

    // Crisp inner plasma sheath (kept controlled so underlying 2x sprite core stays razor-sharp)
    float innerCore = (d < 0.11) ? 0.36 : ((d < 0.23) ? 0.24 : 0.0);
    // Deep exponential atmospheric scatter bloom around the beam
    float outerBloom = pow(max(0.0, 1.0 - d), 2.55) * 0.64 * pulse;
    float wideScatter = pow(max(0.0, 1.0 - d), 4.6) * 0.32;

    // Subtle endpoint lens/impact flare
    float dStart = length(float2((uv.x - 0.045) * 9.0, (uv.y - 0.5) * 2.1));
    float dEnd = length(float2((uv.x - 0.955) * 9.0, (uv.y - 0.5) * 2.1));
    float endFlare = (pow(max(0.0, 1.0 - min(1.0, dStart)), 3.0) + pow(max(0.0, 1.0 - min(1.0, dEnd)), 3.0)) * 0.34;

    float3 hotCol = lerp(baseCol, float3(1.0, 0.99, 0.96), 0.58);
    float3 glow = hotCol * (innerCore + endFlare) + baseCol * (outerBloom + wideScatter);
    // SpriteBatch Additive multiplies the source RGB by alpha. The beam's fade is already in RGB.
    return float4(lerp(glow, baseCol * teleGlow, telegraph) * (strength * endFade * 0.65), 1.0);
}

technique Technique1
{
    pass LaserPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
