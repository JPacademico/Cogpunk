// MenuRuinsLighting.fx — Cogpunk 0.6.3 Fundamental Ruins Main Menu Shader (ps_3_0 since 0.7.0: the sharp sampling below
// pushed it past ps_2_0's 64 slots)
// Combines:
//   1. Strong abyssal shadows & cavity occlusion on 2x pixel-art stonework (s0 = Albedo)
//   2. Analytic 3D unit surface normals + subterranean water flag (s1 = Normal+Water map)
//   3. Multi-scale rune/coral illuminance & bloom halo boosted on strong shadows (s2 = Light/Bloom, s3 = Crisp _Glow)
//   4. Dynamic 3D cursor point-light illumination + animated water ripple reflections.
//   5. (0.7.0) "Sharp bilinear" sampling: the planes scroll at sub-pixel positions (the samplers are linear), each texel
//      crisp, blended only over the one screen pixel where a texel edge falls inside it, so a slow scroll glides instead of
//      stepping a whole pixel every few frames. The soft light field (s2) keeps plain linear sampling.

sampler2D uAlbedo : register(s0);
sampler2D uNormal : register(s1);
sampler2D uLight  : register(s2);
sampler2D uGlow   : register(s3);

float4 uLayerRect;      // (drawX, drawY, drawW, drawH) of the drawn quad in screen pixels
float2 uCursorPos;      // (mouseX, mouseY) in screen pixels
float4 uLightParams;    // x = 1.0 / (cursorRadiusPx^2), y = cursorZHeightPx, z = cursorIntensity, w = waterWaveTime
float4 uGlowParams;     // x = glowStrength, y = shadowGlowBoost, z = cursorSpecBoost, w = layerOpacity
float3 uAmbientTint;    // pre-scaled deep shadow ambient tint (cool abyssal blue-teal * ambientStrength)
float3 uCursorColor;    // warm lantern-brass / pale aether-gold cursor light colour
float2 uTexSize;        // the plane texture's size in texels
float uTexelPx;         // screen pixels per texel (the menu's integer art scale)

// RetroArch's sharp-bilinear-simple: inside a texel (|centre distance| <= 0.5 - 0.5 / scale) sample its centre; at its
// edges move the sample towards the neighbour by the share of the screen pixel past the edge.
float2 SharpUV(float2 uv)
{
    float2 t = uv * uTexSize;
    float2 centre = frac(t) - 0.5;
    float range = 0.5 - 0.5 / uTexelPx;
    float2 f = (centre - clamp(centre, -range, range)) * uTexelPx + 0.5;
    return (floor(t) + f) / uTexSize;
}

float4 MainPS(float4 sampleColor : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 sharp = SharpUV(coords);
    float4 baseCol = tex2D(uAlbedo, sharp);
    clip(baseCol.a - 0.5);

    float4 normData = tex2D(uNormal, sharp);
    float3 lightField = tex2D(uLight, coords).rgb;
    float4 glowCore = tex2D(uGlow, sharp);

    float2 screenPx = uLayerRect.xy + coords * uLayerRect.zw;

    // Unit 3D surface normal (+X right, +Y down, +Z towards viewer); normData.a < 0.6 marks subterranean water
    float3 N = normData.rgb * 2.0 - 1.0;
    float isWater = step(normData.a, 0.6);

    // Fast triangle-wave water ripple perturbation on the sanctum floor pool
    float ripplePhase = frac(screenPx.y * 0.035 - uLightParams.w + screenPx.x * 0.007);
    N.x += (abs(ripplePhase * 2.0 - 1.0) * 2.0 - 1.0) * (0.30 * isWater);

    // 1. Deep shadow ambient base (crevices & downward-facing stone fall into strong abyssal shadow)
    float skyFacing = saturate(-N.y * 0.38 + 0.62);
    float3 lit = baseCol.rgb * uAmbientTint * (0.50 + 0.70 * skyFacing);

    // 2. Glow shader on strong shadows / illuminance:
    //    Darker base stone & deeper shadow regions amplify local bioluminescent rune illuminance and rim contrast!
    float baseLum = dot(baseCol.rgb, float3(0.30, 0.59, 0.11));
    float shadowContrast = 1.0 + uGlowParams.y * saturate(1.0 - baseLum * 1.6);
    float3 runeIllum = lightField * (uGlowParams.x * shadowContrast);

    lit += baseCol.rgb * runeIllum * (1.85 + 1.35 * saturate(N.z));
    lit += runeIllum * (0.44 + 0.28 * isWater) + glowCore.rgb * (glowCore.a * 1.25 * uGlowParams.x);

    // 3. Dynamic 3D Cursor Illumination (cubic smooth spotlight + 3D directional normal dot + water specular glint)
    float2 toCursor = uCursorPos - screenPx;
    float normFall = saturate(1.0 - dot(toCursor, toCursor) * uLightParams.x);
    float falloff = normFall * normFall * normFall;

    float3 Lvec = float3(toCursor.x, toCursor.y, uLightParams.y);
    float3 L = Lvec * rsqrt(dot(Lvec, Lvec));
    float ndotl = saturate(dot(N, L));
    float spec2 = ndotl * ndotl;
    float spec = spec2 * spec2 * (0.28 + uGlowParams.z * isWater);

    float3 cursorIllum = uCursorColor * (falloff * uLightParams.z);
    lit += baseCol.rgb * cursorIllum * (ndotl * 2.75 + 0.24) + cursorIllum * spec;

    return float4(saturate(lit) * uGlowParams.w, uGlowParams.w);
}

technique Technique1
{
    pass Pass1
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
