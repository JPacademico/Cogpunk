// MindBeam.fx - Cogpunk 0.88.0: the Lethal Learning Mechanism's whole attention (user: "it should be able to perform on any direction and also improves the effects so it looks cooler (like salamancer laser,
// but not so big and not green)"). Built as SalamancerOmega.fx is (a white thread at its heart, a dark plasma round it that light races through, rims white hot, flames torn off them), small, red, and in any
// direction: the quad lies straight on the screen and holds the beam, whichever way it points, so its pixels are the world's own 2 px squares and never turn with it.
//   uQuad  px; uFrom  px in it: where it leaves his eye; uDir  which way; uReach  px: how far
//   uHalf  px: half its width; uOpen  0 shut .. 1 open; uTime  seconds; uSeed; uCalm  1: reduced flashing
//   MindBeam (alpha blend)  the beam, opaque; MindBeamLight (added)  its light, the glare at his eye, two strands of signals winding round it
// s1: Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Branch-free. Colours: Crimson, Cortex, Ivory of art/palettes/cogpunk.gpl.
// Compile: python -P tools/compile_fx.py art/effects/MindBeam.fx Assets/Effects/MindBeam.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float2 uQuad;
float2 uFrom;
float2 uDir;
float uReach;
float uHalf;
float uOpen;
float uTime;
float uSeed;
float uCalm;

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float3 Heat(float h)
{
    float3 c = float3(0.071, 0.020, 0.063);
    c = lerp(c, float3(0.196, 0.027, 0.086), step(0.10, h));
    c = lerp(c, float3(0.400, 0.047, 0.118), step(0.22, h));
    c = lerp(c, float3(0.635, 0.078, 0.161), step(0.34, h));
    c = lerp(c, float3(0.847, 0.118, 0.243), step(0.46, h));
    c = lerp(c, float3(0.945, 0.282, 0.353), step(0.57, h));
    c = lerp(c, float3(0.980, 0.518, 0.514), step(0.68, h));
    c = lerp(c, float3(1.000, 0.776, 0.710), step(0.79, h));
    c = lerp(c, float3(1.000, 0.945, 0.890), step(0.89, h));
    c = lerp(c, float3(1.000, 1.000, 1.000), step(0.98, h));
    return c;
}

// half its width at a place along it: out of his pupil in a quarter circle, a pulse running down it, shut at its far end
float Shape(float y)
{
    float k = saturate(y / (uHalf * 1.7));
    float open = sqrt(max(0.0, k * (2.0 - k)));
    float pulse = 0.09 * pow(saturate(sin(y * 0.022 - uTime * 34.0 + uSeed)), 6.0) + 0.03 * sin(uTime * 61.0);
    return uHalf * open * uOpen * (1.0 + pulse * (1.0 - uCalm * 0.7)) * saturate((uReach - y) / 40.0 + 0.2) * step(y, uReach);
}

float4 BeamPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 rel = p - uFrom;
    float y = dot(rel, uDir), x = rel.x * -uDir.y + rel.y * uDir.x;
    float t = uTime, side = step(0.0, x);
    float grid = Bayer(p * 0.5);
    float h = max(1.0, Shape(max(0.0, y)));
    float2 torn = tex2D(uNoise, float2(y * 0.0026 - t * 2.3 + side * 0.37 + uSeed * 0.1, 0.21 + side * 0.4)).rg;
    float lick = tex2D(uNoise, float2(y * 0.0071 - t * 3.6, 0.63 + side * 0.2)).r;
    float reach = h + ((torn.r - 0.5) * 7.0 + saturate(lick - 0.45) * 13.0) * saturate(y / 50.0) * uOpen;
    float u = abs(x) / h;

    float a = asin(clamp(x / h, -0.999, 0.999)) / PI;
    float depth = sqrt(saturate(1.0 - u * u));
    float bend = tex2D(uNoise, float2(a * 0.7 + t * 0.5, y * 0.0020 - t * 2.6)).r - 0.5;
    float2 near = float2(a * 0.62 + t * 0.55 + y * 0.0008 + bend * 0.10, y * 0.0012 - t * 2.1);
    float threads = tex2D(uNoise, near).g;
    float fine = tex2D(uNoise, near * float2(1.9, 1.7) + float2(0.4, -t * 1.3)).g;
    float cloud = tex2D(uNoise, float2(a * 0.5 + t * 0.3, y * 0.0014 - t * 1.4)).r;

    float rim = smoothstep(0.70, 0.95, u + (torn.g - 0.3) * 0.10);
    float heat = 0.06 + 0.24 * cloud * cloud + rim * 0.92;
    heat += threads * threads * (0.46 + 0.30 * cloud) * depth + fine * fine * fine * 0.26;
    float sway = (tex2D(uNoise, float2(0.77, y * 0.0032 - t * 3.3)).r - 0.5) * uHalf * 0.55 * saturate(y / 90.0);
    float core = abs(x - sway) / (uHalf * 0.15 * uOpen + 1.0);
    heat = max(heat, 1.30 - core * 0.42) + 0.22 * exp(-core * 0.35);
    float foot = saturate(1.0 - y / (uHalf * 3.2));
    heat += 1.0 * foot * foot;
    float past = saturate((abs(x) - h) / max(1.0, reach - h + 3.0 * uOpen + 0.5));
    heat = lerp(heat, 0.74 - past * 0.62, step(h, abs(x)));
    heat += grid * 0.05;
    float on = step(0.0, y) * step(past, 0.94) * step(y, uReach) * step(0.03, uOpen);
    return float4(Heat(heat) * on, on);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 rel = p - uFrom;
    float y = dot(rel, uDir), x = rel.x * -uDir.y + rel.y * uDir.x;
    float t = uTime;
    float quick = 1.0 - (1.0 - uCalm) * 0.12 * (0.5 + 0.5 * cos(t * 85.0));
    float h = Shape(max(0.0, y));
    float over = max(0.0, y - uReach), before = max(0.0, -y);
    float out1 = length(float2(max(0.0, abs(x) - h), over + before));
    float outside = saturate((abs(x) - h + 5.0) / 5.0);
    float air = (exp(-out1 / 8.0) * 0.60 + exp(-out1 / 27.0) * 0.26) * lerp(0.10, 1.0, outside) * uOpen;
    float r = length(rel);
    float glare = (exp(-r / 24.0) * 1.1 + exp(-r / 58.0) * 0.32) * uOpen;
    float across = exp(-abs(y) / 2.6) * exp(-abs(x) / 70.0) * uOpen * 1.2;
    float v = (air + glare + across) * quick;
    v = floor(v * 26.0 + 0.5 + Bayer(p * 0.5)) / 26.0;
    float3 col = lerp(float3(0.86, 0.10, 0.22), float3(1.00, 0.66, 0.62), saturate(v * 0.8)) * v;

    // two strands of signals wind round it, half of each turn behind it; bright marks run along them
    float wide = uHalf * 1.62 * uOpen * saturate(y / 70.0);
    float turn = y * 0.034 - t * 17.0 + uSeed;
    float2 at = float2(sin(turn), sin(turn + PI)) * wide;
    float2 front = step(0.0, float2(cos(turn), cos(turn + PI)));
    float slope = sqrt(1.0 + wide * wide * 0.034 * 0.034 * 0.5);
    float2 d = abs(x - at) / slope;
    float mark = step(0.62, frac(y / 74.0 - t * 4.6));
    float2 seen = lerp(step(h + 2.0, abs(x)).xx * 0.45, 1.0, front) * step(0.0, y) * step(y, uReach - 20.0) * step(0.4, uOpen);
    float strand = dot((step(d, 1.5) + exp(-d / 3.5) * 0.5) * seen, float2(1.0, 1.0));
    col += lerp(float3(0.95, 0.35, 0.45), float3(1.0, 0.92, 0.86), mark) * strand * (0.40 + 0.75 * mark);
    float edge = saturate(min(min(p.x, uQuad.x - p.x), min(p.y, uQuad.y - p.y)) / 26.0);
    return float4(saturate(col) * edge, 1.0);
}

technique MindBeam { pass P0 { PixelShader = compile ps_3_0 BeamPS(); } }
technique MindBeamLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
