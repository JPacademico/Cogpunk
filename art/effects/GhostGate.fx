// GhostGate.fx - Cogpunk 0.81.0: the Cursed Conductor's way in and out of the world (user: "now redesign/improve cursed conductor sprites and animations so it cooler
// and smoother").
//   Veil       (his own sprites, alpha blend)  he burns away from the bell up, and comes back the same way: ghost fire eats along a ragged line
//   Gate       (a quad, alpha blend)           a rift: a dark heart that turns, threads of light drawn into it, a ragged burning rim
//   GateLight  (a quad, added)                 its light on what is round it
// Every sample on the 2 px grid, every value in bands of the ghost ramp (art/palettes/cogpunk.gpl). s1: Assets/Effects/PlasmaNoise.png (red soft, green veins, blue
// grain), wrapped. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader).
// Compile: python -P tools/compile_fx.py art/effects/GhostGate.fx Assets/Effects/GhostGate.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds
float uSeed;
// Veil
float2 uPage;              // px: the sheet's page
float2 uShift;             // px on it where his origin is, for the box being drawn
float uGone;               // 0 there .. 1 gone
float uHigh;               // px: how tall he is
// Gate
float2 uQuad;              // px: the quad
float uSize;               // px: its radius, open
float uOpen;               // 0 .. 1
float uFlat;               // 1 round; more: seen from the side, lying on the ground
float uCalm;               // 1: reduced flashing

static const float PI = 3.14159265;
static const float3 G0 = float3(10.0, 34.0, 32.0) / 255.0;
static const float3 G1 = float3(18.0, 70.0, 58.0) / 255.0;
static const float3 G2 = float3(30.0, 114.0, 88.0) / 255.0;
static const float3 G3 = float3(58.0, 166.0, 118.0) / 255.0;
static const float3 G4 = float3(118.0, 220.0, 162.0) / 255.0;
static const float3 G5 = float3(196.0, 250.0, 214.0) / 255.0;

float3 Ramp(float v)
{
    float3 c = G0;
    c = lerp(c, G1, step(0.14, v));
    c = lerp(c, G2, step(0.30, v));
    c = lerp(c, G3, step(0.47, v));
    c = lerp(c, G4, step(0.65, v));
    c = lerp(c, G5, step(0.83, v));
    return c;
}

float4 VeilPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor((coords * uPage - uShift) * 0.5) * 2.0 + 1.0;       // px from under his bell, on his own grid
    float4 c = tex2D(uImage0, coords);
    float up = saturate(-p.y / uHigh);
    float n = tex2D(uNoise, p * 0.0042 + float2(uSeed, uTime * 0.22)).r * 0.62 + tex2D(uNoise, p * 0.0105 + float2(uTime * 0.10, uTime * 0.55)).b * 0.38;
    float left = n * 0.62 + up * 0.62 - uGone * 1.30 + 0.02;             // under 0: burnt
    float on = step(0.0, left);
    float burn = step(left, 0.13) * step(0.001, uGone);
    float white = step(left, 0.055) * burn;
    float3 lit = c.rgb * tint.rgb;
    lit = lerp(lit, G3 * c.a, burn);
    lit = lerp(lit, lerp(G4, G5, step(left, 0.028)) * c.a, white);
    float a = c.a * lerp(tint.a, 1.0, burn);
    return float4(lit, a) * on;
}

struct Rift
{
    float r;               // from its middle, 1 at its rim when open
    float in_;             // how far inside its ragged rim (under 0: outside)
    float threads;
};

Rift At(float2 coords)
{
    Rift w;
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0 - uQuad * 0.5;
    p.y *= uFlat;
    w.r = length(p) / max(1.0, uSize);
    float turn = atan2(p.y, p.x) / (2.0 * PI);
    float pull = turn + uTime * 0.42 - 0.34 * log(w.r + 0.16);
    float rag = tex2D(uNoise, float2(turn * 2.0 + uSeed + uTime * 0.16, w.r * 0.35 - uTime * 0.45)).r;
    float open = pow(saturate(uOpen), 0.65);
    w.in_ = open * (0.62 + 0.62 * rag) - w.r;
    float a = tex2D(uNoise, float2(pull * 1.0 + uSeed, w.r * 0.42 + uTime * 0.50)).g;
    float b = tex2D(uNoise, float2(pull * 2.0, w.r * 0.80 + uTime * 0.85)).r;
    w.threads = a * a * 1.15 + b * b * 0.45;
    return w;
}

float4 GatePS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    Rift w = At(coords);
    float deep = saturate(w.in_ / 0.55);
    float v = w.threads * (1.0 - 0.72 * deep) + exp(-w.in_ / 0.085) * 0.95 - 0.10 * deep;
    float on = step(0.0, w.in_);
    return float4(Ramp(saturate(v)) * on, on) * tint.a;
}

float4 GateLightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    Rift w = At(coords);
    float away = max(0.0, -w.in_);
    float beat = 1.0 - (1.0 - uCalm) * 0.14 * (0.5 + 0.5 * cos(uTime * 19.0 + uSeed * 9.0));
    float2 e = saturate(coords * 5.0) * saturate((1.0 - coords) * 5.0);
    e *= e * (3.0 - 2.0 * e);
    float v = (exp(-away / 0.13) * 0.42 + exp(-away / 0.42) * 0.20) * lerp(1.0, 0.35, step(0.0, w.in_)) * saturate(uOpen * 1.6) * beat * e.x * e.y;
    v = floor(v * 40.0 + 0.5) / 40.0;
    return float4(lerp(G2, G4, saturate(v * 1.6)) * v * tint.a, 1.0);
}

technique Veil { pass P0 { PixelShader = compile ps_3_0 VeilPS(); } }
technique Gate { pass P0 { PixelShader = compile ps_3_0 GatePS(); } }
technique GateLight { pass P0 { PixelShader = compile ps_3_0 GateLightPS(); } }
