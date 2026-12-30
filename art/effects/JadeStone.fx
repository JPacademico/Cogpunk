// JadeStone.fx - Cogpunk 0.93.0: whoever the jade curse has (user: "improve/rework the visual effects for jade curse and jade petrification so it looks cooler and not just a green paint on the target").
// The target's own picture, whatever it is, made over into the stone: its light and shade become a ramp of jade, milky clouds and veins run through it, its edges catch the light, a polish goes over it.
//   uAmount   how much of it is stone, from the feet up: the curse climbs with every stack; 1: a statue. Where the stone ends it burns, and thin veins of it run ahead
//   uCrack    0..1: a statue about to wake splits along its veins
//   uFlash    0..1: the moment it turns
// It is laid over sprites as the game draws them (Content/Gems/JadeStoneArt.cs): Stone for an enemy (s0 its sheet, uFrame the part of it that is drawn), Worn for a player's pieces, one call each (uFrame
// from the piece's own rectangle). Patterns are measured in the sprite's px, on its 2 px grid, from how fast the sheet passes under the screen's px: no picture needs to say how large it is.
// s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every value in bands. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader).
// uC0 (dark) .. uC6 (bright): art/palettes/cogpunk.gpl.
// Compile: python -P tools/compile_fx.py art/effects/JadeStone.fx Assets/Effects/JadeStone.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds
float uSeed;               // which target
float uAmount;
float uCrack;
float uFlash;
float uZoom;               // screen px a game px
float4 uFrame;             // the drawn part of the sheet: left, top, wide, high (uv); 0 high: the pictures come from several sheets, the stone takes it patch by patch
float uDown;               // 1: drawn upside down
float uCalm;               // 1: reduced flashing
float3 uC0, uC1, uC2, uC3, uC4, uC5, uC6;
float3 uHot;               // where it burns
float3 uVein;              // the veins that run ahead of it

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float3 Ramp(float v)
{
    float3 c = uC0;
    c = lerp(c, uC1, step(0.14, v));
    c = lerp(c, uC2, step(0.29, v));
    c = lerp(c, uC3, step(0.45, v));
    c = lerp(c, uC4, step(0.62, v));
    c = lerp(c, uC5, step(0.79, v));
    c = lerp(c, uC6, step(0.95, v));
    return c;
}

float4 StonePS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float4 c = tex2D(uImage0, uv);
    float2 rate = float2(length(float2(ddx(uv.x), ddy(uv.x))), length(float2(ddx(uv.y), ddy(uv.y))));
    float2 size = floor(0.5 / max(rate * uZoom, 0.00001) + 0.5) * 2.0;                                                   // the sheet, game px
    float2 cell = floor(uv * size * 0.5);
    float2 p = cell * 2.0 + 1.0;
    float2 t = 2.0 / size;
    float grid = Bayer(cell);

    float4 slow = tex2D(uNoise, p * 0.0046 + float2(uSeed, uSeed * 1.7));
    float clouds = slow.r - 0.5;
    float veins = tex2D(uNoise, p * float2(0.0068, 0.0092) + clouds * 0.10 + uSeed * 2.3).g;
    float seams = tex2D(uNoise, p * float2(0.0105, 0.0074) - clouds * 0.12 + uSeed * 3.1 + 0.4).g;

    // how far a px lies inside the stone (px): from the feet up, its edge ragged; or patch by patch
    float whole = step(uFrame.w, 0.0);
    float tall = max(8.0, uFrame.w * size.y);
    float foot = (1.0 - saturate((uv.y - uFrame.y) / max(uFrame.w, 0.00001)));
    foot = lerp(foot, 1.0 - foot, uDown) * tall;
    float ragged = (tex2D(uNoise, float2(p.x * 0.013 + uSeed, p.y * 0.004 + uTime * 0.05)).r - 0.5) * min(26.0, tall * 0.42) + (tex2D(uNoise, float2(p.x * 0.047, uSeed)).b - 0.5) * 9.0;
    float full = step(0.999, uAmount);
    float d = lerp(uAmount * (tall + 14.0) - 7.0 + ragged - foot, (uAmount * 1.25 - 0.10 - tex2D(uNoise, p * 0.0085 + uSeed).r) * 46.0, whole);
    d = lerp(d, 60.0, full);
    float stone = step(0.0, d);

    // the stone: the sprite's own light and shade, spread over the whole ramp; milky clouds, pale veins, dark seams; its upper left edges lit, the lower right in shade
    float lum = dot(c.rgb, float3(0.30, 0.56, 0.14)) / max(c.a, 0.01);
    float v = saturate((lum - 0.06) * 1.45);
    v = lerp(v, v * v * (3.0 - 2.0 * v), 0.55) * 0.80 + 0.12;
    v += clouds * 0.55;
    v = lerp(v, max(v, 0.80), step(0.66, veins) * 0.85);
    v = lerp(v, min(v, 0.24), step(0.70, seams) * 0.80 * (1.0 - step(0.66, veins)));
    float ul = tex2D(uImage0, uv - t).a, dr = tex2D(uImage0, uv + t).a, up = tex2D(uImage0, uv - float2(0.0, t.y)).a;
    v += (1.0 - step(0.5, min(ul, up))) * 0.34 - (1.0 - step(0.5, dr)) * 0.30;
    // its polish: every two seconds a slanted light goes over it, a broad band and a thin one behind it
    float2 q = p - uFrame.xy * size;
    float way = frac(uTime * 0.5 + uSeed) * 420.0 - 60.0;
    float along = q.x + q.y * 0.6;
    float gleam = step(abs(along - way), 7.0) + step(abs(along - way + 17.0), 3.0) * 0.7;
    v += gleam * step(0.26, v) * 0.36 * (1.0 - 0.6 * uCalm);
    v = saturate(v + grid * 0.05);
    float3 light = 0.34 + 0.66 * tint.rgb;
    float3 jade = Ramp(v) * light;

    // about to wake: it splits, light in the cracks
    float split = abs(tex2D(uNoise, p * 0.0120 + uSeed + 0.7).r - 0.5) + abs(seams - 0.5) * 0.12;
    float crack = step(split, uCrack * 0.046 - 0.004);
    float lip = step(split, uCrack * 0.085 - 0.010) - crack;
    jade = lerp(jade, uC0 * light, lip);
    jade = lerp(jade, uHot, crack);

    // where the stone ends it burns; ahead of it veins climb, and the flesh between them pales
    float3 flesh = c.rgb / max(c.a, 0.01) * tint.rgb;
    float reach = min(26.0, tall * 0.45);
    float ahead = saturate(1.0 + d / reach) * (1.0 - stone);
    float thread = step(0.74 - 0.30 * ahead, veins) * step(0.04, ahead);
    float beat = 0.82 + 0.18 * sin(uTime * 5.0 + uSeed * 9.0) * (1.0 - uCalm);
    flesh = lerp(flesh, flesh * 0.70 + uC3 * 0.20, saturate(uAmount * 1.6) * (0.35 + 0.35 * ahead));
    flesh = lerp(flesh, uVein * beat, thread * (0.55 + 0.45 * ahead));
    float on = (1.0 - full) * step(0.01, uAmount);
    float3 outc = lerp(flesh, jade, stone);
    outc = lerp(outc, uVein * beat, step(abs(d - 3.0), 1.0) * on);
    outc = lerp(outc, uHot, step(abs(d), 1.5) * on);
    outc = lerp(outc, lerp(uC5, uC6, saturate(uFlash * 1.4 - 0.4)), saturate(uFlash) * (1.0 - 0.6 * uCalm));

    float a = c.a * tint.a;
    return float4(saturate(outc) * a, a);
}

technique Stone { pass P0 { PixelShader = compile ps_3_0 StonePS(); } }
