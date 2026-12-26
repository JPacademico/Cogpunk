// SlamWave.fx - Cogpunk 0.80.0: the waves the bosses' slams send along the ground (user: "improve the design/effects of every wave slam projectyle (trashtr0m,
// horacio) becouse currently it is bellow average, ensure cool look"). One breaker, two stuffs: its front face is hollow, its lip hangs over it, its back runs out
// behind; everything in it rolls round itself the way a breaking wave does. Core/Visuals/SlamWaveArt.cs draws it over a quad of uQuad px:
//   TideFire  (alpha blend)  fire, light, sludge: hottest in its throat, torn into tongues along its lip and back
//   TideEarth (alpha blend)  the ground itself on the move: lumps of soil lit from the top left, what burns under it showing in its cracks
//   TideLight (added)        its light on the air and on the ground before it
// The wave runs to the right (uFlip 1: to the left). s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the 2 px
// grid, every value in bands. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Colours: uC0 (dark) .. uC8 (bright), of art/palettes/cogpunk.gpl; uE0 .. uE3 what burns in the earth's cracks.
// Compile: python -P tools/compile_fx.py art/effects/SlamWave.fx Assets/Effects/SlamWave.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds since it rose
float uSeed;               // which wave
float2 uQuad;              // px: the quad
float uFlip;               // 1: it runs to the left
float uFront;              // px from the quad's rear edge to the foot of its front
float uBase;               // px from the quad's foot up to the ground
float uHigh;               // px: how high its crest stands
float uBack;               // px: how far its back runs out
float uLean;               // px its lip hangs out over its foot
float uBite;               // px: half the width of the barrel its lip hangs round
float uTorn;               // px its edges are torn
float uSpin;               // turns a second round itself
float uRise;               // 0 flat .. 1 up (a little over 1 as it shoots up)
float uFade;               // 0 whole .. 1 gone: it comes apart from its thin places on
float4 uGround;            // px: how much higher the ground is 24, 56, 92 and 132 px behind its foot (steps it has just gone over)
float uDip;                // px it reaches into the ground where that isn't level
float uGlow;               // how much light it gives
float uCalm;               // 1: reduced flashing
float3 uC0, uC1, uC2, uC3, uC4, uC5, uC6, uC7, uC8;
float3 uE0, uE1, uE2, uE3;

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float3 Ramp(float v)
{
    float3 c = uC0;
    c = lerp(c, uC1, step(0.10, v));
    c = lerp(c, uC2, step(0.21, v));
    c = lerp(c, uC3, step(0.33, v));
    c = lerp(c, uC4, step(0.45, v));
    c = lerp(c, uC5, step(0.57, v));
    c = lerp(c, uC6, step(0.69, v));
    c = lerp(c, uC7, step(0.81, v));
    c = lerp(c, uC8, step(0.93, v));
    return c;
}

// the wave at a pixel: x, how deep under its back and lip, how deep behind its face, how high up in it (0 .. 1)
struct Wave
{
    float2 at;             // x ahead of its foot, y over the ground
    float d;               // px inside it (under 0: outside)
    float top;             // px under the upper edge of its body
    float face;            // px behind its front face
    float claw;            // px inside its lip
    float along;           // along the lip: 0 at its crest, 1 at its tip
    float k;
    float2 roll;           // round itself: turns, and how far out
};

Wave At(float2 p)
{
    Wave w;
    float x = lerp(p.x, uQuad.x - p.x, uFlip) - uFront;
    float past = -x;
    float under = lerp(0.0, uGround.x, saturate((past - 6.0) / 18.0));
    under = lerp(under, uGround.y, saturate((past - 24.0) / 32.0));
    under = lerp(under, uGround.z, saturate((past - 56.0) / 36.0));
    under = lerp(under, uGround.w, saturate((past - 92.0) / 40.0));
    float y = uQuad.y - p.y - uBase - under;
    float t = uTime;
    float high = max(2.0, uHigh * uRise);
    w.at = float2(x, y);
    w.k = saturate(y / high);

    // its edges: slow swells, quick rags, and tongues thrown back off its crest
    float2 slow = tex2D(uNoise, float2(x * 0.0030 + t * 0.42 + uSeed, y * 0.0040 - t * 0.50)).rg - 0.5;
    float2 quick = tex2D(uNoise, float2(x * 0.0092 + t * 0.95, y * 0.0105 - t * 1.30 + uSeed)).rb - 0.5;
    float tongue = saturate(tex2D(uNoise, float2(x * 0.0070 + t * 0.70 + uSeed * 1.7, uSeed + t * 0.27)).r - 0.42);
    float2 rag = (slow * 1.1 + quick * 0.55) * uTorn;

    // its body: a back that runs out behind, a face hollowed into a barrel, tall and narrow
    float2 ring = float2(max(4.0, uBite), high * 0.385);
    float2 eye = float2(uLean - ring.x, high * 0.965 - ring.y * 1.14);
    float peak = eye.x - ring.x * 0.45;
    float behind = max(0.0, peak - x);
    float slope = high * exp(-pow(behind / max(1.0, uBack), 1.25));
    w.top = slope + tongue * uTorn * 3.2 * saturate(slope / high * 1.7 - 0.1) + rag.y - y;
    float2 c = float2(x, y) - eye;
    float2 n = c / ring;
    float bottom = max(1.0, eye.y - ring.y * 0.94);
    float hollow = eye.x - ring.x * sqrt(saturate(1.0 - n.y * n.y));                                                          // the barrel's back wall
    float low = lerp(0.0, eye.x - ring.x * 0.34, smoothstep(0.0, 1.0, saturate(y / bottom)));                                  // from its foot back to it
    w.face = min(lerp(low, hollow, step(bottom, y)), lerp(1000.0, eye.x + ring.x * 0.10, step(eye.y, y))) + rag.x * 0.40 * saturate(y / 14.0) - x;

    // its lip: a claw that goes round the barrel from the crest and comes to a point over its foot; smaller claws hang from it
    float turned = atan2(n.x, n.y) / PI;                     // 0 straight up, 0.5 ahead, 1 straight down
    w.along = saturate((turned + 0.22) / 0.86);
    float thick = (high * 0.085 + 3.0) * pow(1.0 - w.along, 0.60);
    float hang = saturate(sin(turned * 31.0 + uSeed * 20.0 - t * 4.0) - 0.30) * uTorn * 0.60 * saturate(w.along * 4.0) * (1.0 - w.along);
    float size = max(0.05, length(n));
    float out1 = length(c) * (1.0 - 1.0 / size) - thick * 0.45 - (rag.x + rag.y) * 0.32 * (1.0 - w.along * 0.6);
    w.claw = min(thick + hang * step(out1, 0.0) - abs(out1), 46.0 * min(turned + 0.36, 0.64 - turned));
    w.d = max(min(w.top, w.face), w.claw);

    float2 q = c + float2(ring.x * 0.7, ring.y * 0.25);
    w.roll = float2(atan2(q.y, q.x) / (2.0 * PI), length(q) / high);
    return w;
}

// where it has come apart: its thin places first
float Whole(Wave w, float2 p)
{
    float hole = tex2D(uNoise, float2(p.x * 0.0060 + uSeed, p.y * 0.0060 + uTime * 0.3)).r * 0.75 + tex2D(uNoise, p * 0.017).b * 0.25;
    return step(uFade * 1.05 - 0.02, hole);
}

float4 FirePS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    Wave w = At(p);
    float t = uTime, high = max(2.0, uHigh * uRise);
    float d = w.d;
    float grid = Bayer(p * 0.5);

    // it rolls: bands of it race round the barrel, the inner ones faster, dark between them
    float turn = t * uSpin;
    float bend = tex2D(uNoise, float2(w.roll.x * 1.0 - turn * 0.6, w.roll.y * 0.35 + uSeed)).r - 0.5;
    float bands = tex2D(uNoise, float2(w.roll.x * 1.0 - turn * 1.1, w.roll.y * 0.95 + bend * 0.34 + uSeed)).r;
    float threads = tex2D(uNoise, float2(w.roll.x * 1.0 - turn * 1.45, w.roll.y * 0.72 + bend * 0.30 + uSeed * 1.3)).g;
    float fine = tex2D(uNoise, float2(w.roll.x * 2.0 - turn * 2.3, w.roll.y * 1.35 + bend * 0.40)).g;

    float throat = exp(-max(0.0, w.face) / (high * 0.105)) * saturate(w.at.y / 5.0);
    float foot = exp(-max(0.0, w.at.y) / (high * 0.13)) * exp(-max(0.0, -w.at.x) / max(1.0, uBack * 0.75));
    float cool = saturate((-w.at.x - uBite * 0.6) / max(1.0, uBack * 1.7));
    float heat = 0.13 + 0.62 * smoothstep(0.40, 0.72, bands) * (1.0 - 0.70 * cool) + 0.62 * throat + 0.36 * foot * (1.0 - cool);
    heat += threads * threads * 0.74 * (1.0 - 0.45 * cool) + fine * fine * fine * 0.36 - 0.16 * cool;
    // its lip: white where it bends over, cooling to its point; a bright line under the crest behind it
    float claw = step(0.0, w.claw);
    heat = lerp(heat, 1.02 - w.along * 0.50 - saturate(1.0 - w.claw / 6.0) * 0.40 + threads * 0.25, claw * 0.85);
    heat = max(heat, (0.80 - abs(w.top - 6.0) * 0.085) * saturate(1.0 - cool * 2.2) * step(0.30, w.k) * (1.0 - claw));
    // its rim: two pixels of the dark, then the light comes up
    heat = min(heat, 0.05 + d * 0.115);
    heat = max(heat, 0.05) + grid * 0.045;
    float on = step(0.0, d) * step(-uDip * saturate(-w.at.x / 12.0), w.at.y) * Whole(w, p);
    return float4(Ramp(saturate(heat)) * on, on);
}

float4 EarthPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    Wave w = At(p);
    float t = uTime, high = max(2.0, uHigh * uRise);
    float d = w.d;
    float grid = Bayer(p * 0.5);
    float turn = t * uSpin;

    // sheets of soil that slide over each other round the barrel: each a step of tone, dark where one goes under the next
    float bend = tex2D(uNoise, float2(w.roll.x * 1.0 - turn * 0.8, w.roll.y * 0.40 + uSeed)).r - 0.5;
    float sheet = w.roll.y * 5.2 + bend * 3.0 + uSeed * 4.0;
    float edge = frac(sheet);
    float lump = tex2D(uNoise, float2(w.roll.x * 2.0 - turn * 1.1, floor(sheet) * 0.37 + edge * 0.10)).r;
    float tone = 0.18 + 0.30 * edge + (lump - 0.5) * 0.75 + 0.30 * w.k;
    tone -= 0.26 * exp(-max(0.0, w.at.y) / 8.0) + 0.24 * exp(-max(0.0, w.face) / (high * 0.16)) * (1.0 - step(0.0, w.claw));      // in shadow at its foot and in its throat
    tone += 0.24 * saturate(1.0 - abs(lerp(w.top, w.claw, step(0.0, w.claw)) - 5.0) / 4.0) * step(0.25, w.k);                          // its crest catches the light
    float3 c = Ramp(saturate(tone + grid * 0.06));

    // under it, it burns: where one sheet parts from the next, low down and in its throat
    float veins = tex2D(uNoise, float2(w.roll.x * 1.0 - turn * 0.95, w.roll.y * 0.80 + bend * 0.25 + uSeed + 0.4)).g;
    float hot = saturate(1.15 - w.at.y / (high * 0.70)) + 0.35 * exp(-max(0.0, w.face) / (high * 0.18));
    float crack = veins * veins * 0.60 * hot + saturate(0.16 - edge) * 2.2 * hot * step(0.42, lump) + grid * 0.03;
    c = lerp(c, uE0, step(0.26, crack));
    c = lerp(c, uE1, step(0.36, crack));
    c = lerp(c, uE2, step(0.48, crack));
    c = lerp(c, uE3, step(0.64, crack));
    c = lerp(c, uC0, step(d, 2.0));
    float on = step(0.0, d) * step(-uDip * saturate(-w.at.x / 12.0), w.at.y) * Whole(w, p);
    return float4(c * on, on);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    Wave w = At(p);
    float high = max(2.0, uHigh * uRise);
    float d = w.d;
    // how far off the wave: round its corners (the greater of "above it" and "ahead of it" would light up a box)
    float2 off = max(0.0, -float2(w.top, w.face));
    float away = min(length(off), max(0.0, -w.claw));
    float wide = saturate(1.0 - away / 50.0);
    float beat = 1.0 - (1.0 - uCalm) * 0.12 * (0.5 + 0.5 * cos(uTime * 41.0 + uSeed * 9.0));
    float air = (exp(-away / 9.0) * 0.42 + wide * wide * 0.27) * step(0.0, w.at.y);
    // on the ground: a pool of it that runs before the wave
    float2 g = float2((w.at.x - 4.0) / (high * 0.95 + 18.0), w.at.y / 9.0);
    float pool = exp(-dot(g, g)) * 0.55;
    float glare = exp(-length(float2(w.at.x + uBite * 0.7, (w.at.y - high * 0.20) * 1.1)) / (high * 0.24)) * 0.38;
    float2 near = saturate(coords * float2(7.0, 6.0)), far = saturate((1.0 - coords) * float2(6.0, 12.0));
    near *= near * (3.0 - 2.0 * near);
    far *= far * (3.0 - 2.0 * far);
    float window = near.x * near.y * far.x * far.y;
    float v = (air * lerp(1.0, 0.16, step(0.0, d)) + pool + glare) * uGlow * beat * window * (1.0 - uFade) * saturate(uRise);
    v = floor(v * 36.0 + 0.5 + Bayer(p * 0.5)) / 36.0;
    float3 c = lerp(uE1, uE3, saturate(v * 1.1)) * v;
    return float4(saturate(c), 1.0);
}

technique TideFire { pass P0 { PixelShader = compile ps_3_0 FirePS(); } }
technique TideEarth { pass P0 { PixelShader = compile ps_3_0 EarthPS(); } }
technique TideLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
