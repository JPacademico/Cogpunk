// JadeNova.fx - Cogpunk 0.34.0: the Jade Nova's burst (ps_3_0; user, 2026-12-10: "a quick jade aura explosion (ensure cool
// shader effect) arround it (same range as the elite enemies auras) instantly petrifiyng enemies and bosses"). Drawn
// additively over a square quad round the caster (Content/Research/Summons/JadeNova.cs), its texture coordinates running 0..1
// across it, the jade in the vertex colour (its alpha the strength).
// A shockwave eased out from the middle to uRadius over the burst (uProgress 0..1): a bright front with a white core, a
// glow band behind it thinning as it travels, a wake, a slower echo ring, a flash round the caster in the first moments,
// twelve shard streaks trailing the front and turning a little as they fly, and the reach's own dashed rim lighting as the
// wave arrives and fading with it. uCalm (Reduce flashing) dims the flash and the shards. Every sample on the 2 px grid,
// every value in 16ths.
// Branch-free (selects only: no if, no early return) for FNA (the cogpunk-dev skill §3.15, 0.19.1).
// Compile: python -P tools/compile_fx.py art/effects/JadeNova.fx Assets/Effects/JadeNova.fxc --op --gfa

sampler uImage0 : register(s0);
float uProgress;           // 0..1: the burst's age over its life
float uRadius;             // px: the nova's reach
float uQuad;               // px: the quad's side
float uSeed;               // the shards' phase
float uCalm;               // 1: reduced flashing

float Ease(float x)
{
    float v = 1.0 - saturate(x);
    return 1.0 - v * v * v;
}

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = (coords - 0.5) * uQuad;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float r = length(p);
    float ang = atan2(p.y, p.x);
    float t = saturate(uProgress);
    float u = 1.0 - t;
    float lively = 1.0 - uCalm * 0.7;
    // the main wave and a slower echo behind it
    float front = uRadius * Ease(t * 1.15);
    float d = front - r;
    float behind = step(0.0, d);
    float core = step(abs(d), 1.5);
    float edge = step(abs(d), 3.5);
    float band = behind * saturate(1.0 - d / lerp(22.0, 8.0, t));
    float wake = behind * saturate(1.0 - d / (uRadius * 0.6)) * 0.28 * u;
    float front2 = uRadius * Ease(t * 1.25 - 0.3) * step(0.3, t * 1.25);
    float echo = step(abs(front2 - r), 2.5) * 0.5 * u;
    // the opening flash round the caster
    float flash = lively * u * u * u * u * u * saturate(1.0 - r / (uRadius * 0.45)) * 1.1;
    // shard streaks behind the front, turning a little as they fly
    float spokes = pow(saturate(cos(ang * 12.0 + uSeed + t * 2.0)), 8.0);
    float shards = lively * spokes * behind * saturate(1.0 - d / 44.0) * u * 0.95;
    // the reach: a dashed rim lighting as the wave arrives, fading with it
    float dash = step(0.35, frac(ang * 3.8197 + uSeed));
    float rim = step(abs(r - uRadius), 2.5) * saturate((t - 0.4) * 4.0) * u * (0.55 + 0.45 * dash);
    float strength = u * 0.85 + 0.15;
    float glow = edge * strength + band * 0.7 * u + wake + echo + flash + shards + rim;
    glow *= step(r, uRadius + 4.0);
    glow = floor(saturate(glow) * 16.0 + 0.5) / 16.0;
    float white = saturate(core * strength + flash * 0.8 + shards * 0.3);
    float3 colour = lerp(tint.rgb, float3(0.86, 1.0, 0.92), white * 0.75);
    return float4(colour * glow, tint.a);
}

technique Technique1
{
    pass JadeNovaPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
