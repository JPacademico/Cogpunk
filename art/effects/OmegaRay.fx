// OmegaRay.fx - Cogpunk 0.99.0: the last step of the Irradiated Scales' chain: her last light (SalamancerOmega.fx, the beam she dies with), as much of it as a player's back can hold, in any direction. The same turning
// cylinder of plasma, near and far side, round a white-hot thread, its rims torn by flames, rings of electrons that climb it: drawn anew for a beam a sixth as wide, so that what is on it stays as big as a pixel is.
// Content/DisposalFacility/Scales/ScalesArt.cs draws it over a quad of uQuad px (along the beam, across it) turned the way it runs:
//   Ray (alpha blend)   the beam, opaque: every pixel is fire, the dark between the fire, or nothing
//   RayLight (added)    its light on the air, the glare where it leaves the sun, the rings
// s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the screen's 2 px grid whichever way it runs, every value in bands. Branch-free (FNA's MojoShader mistranslates
// real branches next to a preshader: the 0.19.1 JadeWish bug). Colours from art/palettes/cogpunk.gpl (Fellfire, Emerald, Gilt, Ivory).
// Compile: python -P tools/compile_fx.py art/effects/OmegaRay.fx Assets/Effects/OmegaRay.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds since it was let go
float2 uQuad;              // px: the quad, along it and across it
float2 uAt;                // where it begins, on the screen
float2 uDir;               // the way it runs
float uFoot;               // px of the quad behind where it begins
float uHalf;               // px: half its width where it is wide open
float uHead;               // px the front of it has come
float uOpen;               // 0 shut .. 1 open
float uCalm;               // 1: reduced flashing

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float3 Fire(float heat)
{
    float3 c = float3(0.012, 0.055, 0.031);
    c = lerp(c, float3(0.031, 0.133, 0.086), step(0.06, heat));      // Emerald 0
    c = lerp(c, float3(0.016, 0.306, 0.063), step(0.14, heat));      // Fellfire 1
    c = lerp(c, float3(0.024, 0.424, 0.055), step(0.22, heat));      // 2
    c = lerp(c, float3(0.118, 0.627, 0.024), step(0.31, heat));      // 3
    c = lerp(c, float3(0.243, 0.839, 0.008), step(0.40, heat));      // 4
    c = lerp(c, float3(0.463, 0.894, 0.000), step(0.50, heat));      // 5
    c = lerp(c, float3(0.698, 0.941, 0.000), step(0.60, heat));      // 6
    c = lerp(c, float3(0.894, 0.949, 0.039), step(0.70, heat));      // 7
    c = lerp(c, float3(1.000, 0.980, 0.871), step(0.81, heat));      // Gilt 9
    c = lerp(c, float3(1.000, 1.000, 1.000), step(0.93, heat));
    return c;
}

// across it and along it, of the middle of the screen's 2 px cell this pixel is in; and the cell
float4 OnRay(float2 coords)
{
    float2 side = float2(-uDir.y, uDir.x);
    float2 p = uAt + uDir * (coords.x * uQuad.x - uFoot) + side * (coords.y - 0.5) * uQuad.y;
    p = floor(p * 0.5) * 2.0 + 1.0;
    return float4(dot(p - uAt, side), dot(p - uAt, uDir), p * 0.5);
}

// how wide it stands at y, as a share of uHalf: out of the sun in a quarter circle, then straight; it swells where a pulse runs down it
float Shape(float y)
{
    float k = saturate(y / (uHalf * 1.4));
    float open = sqrt(max(0.0, k * (2.0 - k)));
    float pulse = 0.050 * sin(y * 0.034 - uTime * 34.0) + 0.030 * cos(uTime * 88.0);
    float first = 0.55 * exp(-uTime * 9.0);
    float cap = sqrt(saturate((uHead - y) / 40.0));
    return open * (1.0 + pulse * (1.0 - uCalm * 0.8) + first) * cap * uOpen;
}

float4 RayPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float4 q = OnRay(coords);
    float x = q.x, y = q.y, t = uTime;
    float side = step(0.0, x);
    float grid = Bayer(q.zw);

    float h = max(1.0, uHalf * Shape(max(0.0, y)));
    // its edge is torn: tongues that run along it, wide ones and small ones
    float2 torn = tex2D(uNoise, float2(y * 0.0036 - t * 3.10 + side * 0.37, 0.21 + side * 0.4)).rg;
    float lick = tex2D(uNoise, float2(y * 0.0090 - t * 5.40, 0.63 + side * 0.2)).r;
    float reach = h + ((torn.r - 0.5) * 7.0 + saturate(lick - 0.42) * 15.0) * saturate(y / 40.0) * uOpen;
    float u = abs(x) / max(1.0, h);

    // a cylinder: what is on it crowds together towards its rims and turns round it; the far side shows through the gaps in the near one, turning the other way
    float a = asin(clamp(x / max(1.0, h), -0.999, 0.999)) / PI;
    float depth = sqrt(saturate(1.0 - u * u));
    float bend = tex2D(uNoise, float2(a * 0.5 + t * 0.5, y * 0.0030 - t * 3.6)).r - 0.5;
    float2 near = float2(a * 0.42 + t * 0.62 + y * 0.00090 + bend * 0.10, y * 0.0019 - t * 2.9);
    float threads = tex2D(uNoise, near).g;
    float2 back = float2(0.5 - a * 0.40 + t * 0.45 - y * 0.00080, y * 0.0016 - t * 2.0);
    float behind = tex2D(uNoise, back).g;
    float cloud = tex2D(uNoise, float2(a * 0.3 + t * 0.30, y * 0.0018 - t * 1.9)).r;

    float rim = smoothstep(0.70, 0.96, u + (torn.g - 0.3) * 0.10);
    float heat = 0.05 + 0.24 * cloud * cloud + rim * 0.98;
    heat += threads * threads * (0.62 + 0.34 * cloud) + behind * behind * 0.26 * depth;
    // the thread at its heart
    float sway = (tex2D(uNoise, float2(0.77, y * 0.0042 - t * 4.6)).r - 0.5) * uHalf * 0.42 * saturate(y / 70.0);
    float core = abs(x - sway) / (uHalf * (0.110 + 0.030 * sin(y * 0.085 - t * 61.0) * (1.0 - uCalm)) * uOpen + 0.8);
    heat = max(heat, 1.34 - core * 0.36) + 0.30 * exp(-core * 0.34);
    // blazing where it leaves the sun, and at its head as it runs
    float foot = saturate(1.0 - y / (uHalf * 2.6));
    heat += 1.05 * foot * foot + 0.55 * saturate((y - uHead + 90.0) / 90.0) * step(t, 0.35);
    // past its rims it is flame, thinner and greener the further out
    float past = saturate((abs(x) - h) / max(1.0, reach - h + 3.0 * uOpen + 1.0));
    heat = lerp(heat, 0.86 - past * 0.78, step(h, abs(x)));
    heat += grid * 0.030;
    float on = step(-2.0, y) * step(past, 0.96) * step(y, uHead) * step(0.02, uOpen);
    return float4(Fire(heat) * on, on);
}

float4 RayLightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float4 q = OnRay(coords);
    float x = q.x, y = q.y, t = uTime;
    float quick = 1.0 - (1.0 - uCalm) * 0.10 * (0.5 + 0.5 * cos(t * 85.0));
    float window = saturate((uQuad.y * 0.5 - abs(x)) / 24.0) * saturate((y + uFoot) / 24.0);
    float h = uHalf * Shape(max(0.0, y));
    float over = max(0.0, y - uHead);
    float out1 = length(float2(max(0.0, abs(x) - h), over));
    float outside = max(saturate((abs(x) - h + 5.0) / 5.0), step(1.0, over));      // nothing is laid on the beam itself but a breath of it
    float up = saturate((y + 24.0) / 44.0) * uOpen;
    float air = (exp(-out1 / 9.0) * 0.55 + exp(-out1 / 34.0) * 0.34) * up * lerp(0.07, 1.0, outside);
    float r = length(float2(x, y));
    float glare = (exp(-r / 18.0) * 0.90 + exp(-r / 48.0) * 0.36) * uOpen;
    float flare = exp(-abs(y) / 2.6) * exp(-abs(x) / 52.0) * uOpen * 1.0;
    float v = (air + glare + flare) * quick * window;
    v = floor(v * 40.0 + 0.5 + Bayer(q.zw)) / 40.0;
    float3 col = lerp(float3(0.200, 0.780, 0.030), float3(0.894, 0.980, 0.420), saturate(v * 0.75)) * v;

    // rings that run down it: the near half in front of it, the far half behind; an electron on each, its light trailing
    float wide = uHalf * (1.62 + 0.07 * sin(t * 9.0));
    float tall = wide * 0.30;
    float gap = 84.0, climb = t * 7.0;
    float n = floor(y / gap - climb + 0.5);
    float2 e0 = float2(x / wide, (y - (n + climb) * gap) / tall);
    float k = max(0.02, length(e0));
    float d = abs(k - 1.0) * k / max(0.0001, length(float2(e0.x / wide, e0.y / tall)));
    float front = step(0.0, e0.y);
    float seen = max(front, step(h + 3.0, abs(x))) * lerp(0.45, 1.0, front) * uOpen * saturate(t * 8.0) * step(24.0, y) * step(y, uHead);
    float turn = t * 11.0 + n * 1.9;
    float lag = frac((turn - atan2(e0.y, e0.x)) / PI);
    float2 e = float2(cos(turn), sin(turn));
    float ahead = min(length(float2((e0.x - e.x) * wide, (e0.y - e.y) * tall)), length(float2((e0.x + e.x) * wide, (e0.y + e.y) * tall)));
    float line0 = (step(d, lerp(1.1, 1.5, front)) + exp(-d / 4.0) * 0.25) * (0.20 + 1.0 * exp(-lag * 3.2));
    col += (float3(0.698, 0.960, 0.180) * line0 + float3(1.0, 1.0, 0.82) * (step(ahead, 3.0) + exp(-ahead / 5.0) * 0.8)) * seen;
    return float4(saturate(col), 1.0);
}

technique Ray { pass P0 { PixelShader = compile ps_3_0 RayPS(); } }
technique RayLight { pass P0 { PixelShader = compile ps_3_0 RayLightPS(); } }
