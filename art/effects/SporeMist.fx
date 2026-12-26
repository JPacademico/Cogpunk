// SporeMist.fx - Cogpunk 0.82.0: the spores of the Fungimancer, his toadstools and his falling mushrooms (user: "rework/improve the spore mist effect from toadstools and
// falling mushrooms to better match our current quality"). A gas: it bursts out, turns slowly round itself, light comes up in it where it is thick, and it thins out in
// patches; motes swim in it. Content/Bosses/Fungimancer/SporeArt.cs draws it over a quad of uQuad px, two passes:
//   Mist (alpha blend)  the gas, see-through: a few flat steps of thickness, their edges dithered
//   MistLight (added)   its glow on the air, the motes
// uHalf is the part of it that hurts (SporeCloud.Reach): there it is thick, past it only wisps. s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain),
// wrapped. Every sample on the 2 px grid, every value in bands. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Colours of art/palettes/cogpunk.gpl (Amethyst; the motes Spectrum's cyan).
// Compile: python -P tools/compile_fx.py art/effects/SporeMist.fx Assets/Effects/SporeMist.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds since it burst
float uSeed;
float2 uQuad;
float2 uHalf;              // px: half the thick of it, across and up
float uBurst;              // 0 let go .. 1 as wide as it gets
float uThin;               // 0 whole .. 1 gone
float uDense;              // how see-through its thickest part is (1: not at all)
float uCalm;

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233)) + uSeed * 41.3) * 43758.5453);
}

// A dozen puffs of it: one in the middle, five round that, six smaller ones on its rim, all swimming round it, some nearer the eye than others. What is seen at c (px
// from its middle): the puff in front, and how thick the whole of it is there.
struct Puff
{
    float rise;            // how near the eye its surface is (in halves)
    float behind;          // and the next one's: under -5 there is none
    float edge;            // px inside its outline
    float2 faces;          // -1 .. 1 across and down
    float who;
    float thick;           // px inside the thickest one here
    float ring;            // that one: 0 in the middle, 1 on the rim: there it is thin
};

Puff Seen(float2 c)
{
    Puff b;
    b.rise = b.behind = -9.0;
    b.edge = b.thick = -99.0;
    b.faces = 0.0;
    b.who = 0.0;
    b.ring = 1.0;
    float t = uTime;
    float2 n = c / uHalf;
    [unroll] for (int k = 0; k < 12; k++)
    {
        float inner = step(k, 5.5);
        float first = step(k, 0.5);
        float ring = 1.0 - inner;
        float h = Hash(float2(k, 3.0)), h2 = Hash(float2(k, 17.0)), h3 = Hash(float2(k, 41.0));
        float turn = lerp((k - 6.0) / 6.0, (k - 1.0) / 5.0, inner) * 2.0 * PI + (h - 0.5) * 0.7 + uSeed * 9.0;
        turn += t * lerp(0.42, 0.75, inner) + 0.16 * sin(t * (1.3 + h2) + h * 6.0);
        float far = lerp(0.98 + 0.26 * h2, 0.46 + 0.12 * h2, inner) * (1.0 - first) * (0.30 + 0.70 * uBurst);
        float2 at = float2(cos(turn), sin(turn)) * far + float2(0.0, -(0.05 + 0.10 * ring) * t * (0.5 + h3));
        float wide = lerp(0.40 + 0.16 * h3, 0.48 + 0.12 * h3, inner) + first * 0.14;
        wide *= (0.62 + 0.38 * uBurst) * (1.0 + 0.05 * sin(t * 2.6 + h * 9.0));
        wide *= 1.0 - smoothstep(0.55 * h2 * inner, 0.72 + 0.28 * h3, uThin);         // the rim goes first, each in its turn
        float2 off = (n - at) / max(0.001, wide);
        float r2 = dot(off, off);
        float deep = lerp(-99.0, (1.0 - sqrt(r2)) * wide * uHalf.x, step(0.01, wide));
        float more = step(b.thick, deep);
        b.thick = lerp(b.thick, deep, more);
        b.ring = lerp(b.ring, ring, more);
        float rise = lerp(-9.0, sqrt(saturate(1.0 - r2)) * wide + (h2 - 0.5) * 0.52 - 0.22 * ring, step(0.0, deep));
        float win = step(b.rise, rise);
        b.behind = max(b.behind, lerp(rise, b.rise, win));
        b.rise = lerp(b.rise, rise, win);
        b.edge = lerp(b.edge, deep, win);
        b.faces = lerp(b.faces, off, win);
        b.who = lerp(b.who, h, win);
    }
    return b;
}

float4 MistPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uTime;
    float grid = Bayer(p * 0.5);
    float size = sqrt(max(0.5, uHalf.x / 26.0));
    // nothing in it is quite round
    float2 at = c / size * 0.0021;                                   // its broad swells only: a small cloud is a few billows, not grain
    float2 bend = float2(tex2D(uNoise, at + float2(uSeed, -t * 0.035)).r, tex2D(uNoise, at + float2(0.43 - t * 0.030, uSeed + 0.29)).r) - 0.5;
    // the bigger it is, the more there is on its billows
    float fine = tex2D(uNoise, c * 0.0062 + float2(uSeed * 1.9, -t * 0.10)).r - 0.5, fine2 = tex2D(uNoise, c * 0.0062 + float2(0.37 + t * 0.08, uSeed * 1.3)).r - 0.5;
    Puff b = Seen(c + bend * float2(18.0, 16.0) * size + float2(fine, fine2) * max(0.0, uHalf.x * 0.42 - 6.0));

    // thin at its edge and on its rim, thick in the middle: three steps, the outer one dithered
    float a = 0.30 * step(0.6 + grid * 3.4 * size, b.thick) + 0.24 * step(3.2 * size + grid * 2.0, b.thick) + 0.20 * step(6.0 * size, b.thick) * (1.0 - b.ring);
    a *= 1.0 - 0.46 * b.ring * step(uDense, 0.9);                    // (his puffs are thick all over: he is behind them)
    // each a ball of it, lit from the top left; where one stands before another its rim is in the shade; light comes and goes in them
    float lit = 0.50 - dot(b.faces, float2(0.42, 0.60)) * 0.56 + (b.who - 0.5) * 0.20 + 0.08 * sin(t * 3.1 + b.who * 20.0);
    lit -= 0.22 * saturate(1.0 - b.edge / (4.0 * size)) * step(-5.0, b.behind) * step(-0.2, b.faces.x + b.faces.y);
    lit += (fine - fine2) * 0.42 * saturate(size - 0.9);
    lit += 0.50 * exp(-t * 8.0) - 0.16 * b.ring - 0.16 * smoothstep(0.3, 1.0, uThin) + grid * 0.10;
    float3 col = float3(0.306, 0.086, 0.345);                        // Amethyst 1
    col = lerp(col, float3(0.502, 0.141, 0.549), step(0.17, lit));   // 2
    col = lerp(col, float3(0.722, 0.227, 0.745), step(0.36, lit));   // 3
    col = lerp(col, float3(0.894, 0.439, 0.902), step(0.56, lit));   // 4
    col = lerp(col, float3(0.973, 0.722, 0.973), step(0.75, lit));   // 5
    col = lerp(col, float3(1.000, 0.945, 1.000), step(1.02, lit));
    a *= uDense / 0.74;
    return float4(col * a, a);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uTime;
    float live = 1.0 - uThin;
    float r = length(c / uHalf);
    float edge = saturate((1.0 - length(c / (uQuad * 0.5))) * 3.0);
    float air = (exp(-r * r * 0.55) * 0.17 + exp(-t * 13.0) * exp(-r * r * 1.1) * 0.75) * live * edge;

    // the ring of it as it bursts: spores flung out
    float turn = atan2(c.y, c.x) / (2.0 * PI) + 0.5;
    float rush = 1.0 - exp(-t * 9.0);
    float3 motes = float3(0.0, 0.0, 0.0);
    [unroll] for (int j = 0; j < 2; j++)
    {
        float count = 15.0;
        float lay = turn * count + j * 0.5;
        float id = fmod(floor(lay), count);
        float h = Hash(float2(id, 2.0 + j * 5.0)), h2 = Hash(float2(id, 11.0 + j * 3.0)), h3 = Hash(float2(id, 29.0 + j));
        // each swims round its own way: out with the burst, then up and to and fro
        float far = (0.35 + 1.05 * h) * rush + 0.05 * t;
        float angle = (id + 0.5 + (h3 - 0.5) * 0.5 - j * 0.5) / count * 2.0 * PI - PI + 0.10 * sin(t * (1.6 + h) + h2 * 6.0);
        float2 o = float2(cos(angle), sin(angle)) * uHalf * far + float2(0.0, -10.0 * t * (0.4 + h2));
        float2 m = abs(c - floor(o / 2.0) * 2.0 - 1.0);
        float wink = saturate(0.55 + 0.6 * sin(t * (4.0 + 5.0 * h2) + h * 20.0));
        float big = lerp(1.2, 3.0, step(0.72, h3));
        float3 hue = lerp(float3(0.973, 0.722, 0.973), float3(0.263, 0.867, 0.973), step(0.62, h2));
        motes += hue * (step(max(m.x, m.y), big) * lerp(1.0, 0.75, uCalm) + exp(-length(m) / 4.0) * 0.40) * wink;
    }
    float v = floor(air * 28.0 + 0.5 + Bayer(p * 0.5)) / 28.0;
    float3 sum = lerp(float3(0.62, 0.22, 0.70), float3(1.0, 0.86, 1.0), saturate(exp(-t * 14.0))) * v + motes * saturate(live * 2.2) * edge;
    return float4(saturate(sum), 1.0);
}

technique Mist { pass P0 { PixelShader = compile ps_3_0 MistPS(); } }
technique MistLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
