// SalamancerOmega.fx - Cogpunk 0.78.0: the Salamancer's last light (user: "her omega last charge laser is good but compare it with "XG-07 Mars" boss from the
// "wrath of the gods" mod and update it to reach similar levels of quality"). Studied there: his beam is as wide as half a screen, blazing white where it leaves
// him, white hot along its rims round a dark heart that threads of light race through at different speeds. This is that idea built anew for her: a turning
// cylinder of plasma, near and far side, round a white-hot thread, its rims torn by flames, rings of electrons climbing round it.
// Content/DisposalFacility/Boss/Salamancer.CriticalVisuals.cs draws it over quads of uQuad px:
//   OmegaBeam (alpha blend)  the beam, opaque: every pixel is fire, the dark between the fire, or nothing
//   OmegaLight (added)       its light on the air, the glare at her mouth, the rings
//   OmegaSun (alpha blend)   what gathers over her mouth: a small sun that turns, boils and falls in on itself
//   OmegaSunLight (added)    its corona and rays
// s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the 2 px grid, every value in bands. Branch-free (FNA's
// MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Colours from art/palettes/cogpunk.gpl (Fellfire, Emerald, Gilt, Ivory).
// Compile: python -P tools/compile_fx.py art/effects/SalamancerOmega.fx Assets/Effects/SalamancerOmega.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds since it was let go (the sun: since it began)
float2 uQuad;              // px: the quad
float uBase;               // px from the quad's foot up to her mouth
float uHalf;               // px: half the beam's width where it is wide open (the sun: its radius)
float uHead;               // px above her mouth the front of it has come to
float uPilot;              // px above her mouth the thread before it has come to: a hair of light, a blink ahead of the rest (0: none)
float uOpen;               // 0 shut .. 1 open
float uHeat;               // the sun: 0 just lit .. 1 about to go
float uCalm;               // 1: reduced flashing

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

// heat 0..1 to fire, from the dark at its heart to white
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

// how wide it stands at y (px above her mouth), as a share of uHalf: out of her jaws in a quarter circle, then straight up; it swells where a pulse climbs it
float Shape(float y)
{
    float k = saturate(y / (uHalf * 1.15));
    float open = sqrt(max(0.0, k * (2.0 - k)));
    float pulse = 0.020 * sin(y * 0.0125 - uTime * 31.0) + 0.014 * cos(uTime * 88.0);
    float first = 0.38 * exp(-uTime * 7.0) * saturate(1.0 - abs(y - uHead * 0.7) / 260.0);
    float cap = sqrt(saturate((uHead - y) / 90.0));
    return open * (1.0 + pulse * (1.0 - uCalm * 0.8) + first) * cap * uOpen;
}

float4 BeamPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float x = p.x - uQuad.x * 0.5;
    float y = uQuad.y - p.y - uBase;
    float t = uTime;
    float side = step(0.0, x);
    float grid = Bayer(p * 0.5);

    float thread = 4.0 * step(y, uPilot);
    float h = max(max(1.0, thread), uHalf * Shape(max(0.0, y)));
    // its edge is torn: tongues that run up it, wide ones and small ones
    float2 torn = tex2D(uNoise, float2(y * 0.0011 - t * 1.90 + side * 0.37, 0.21 + side * 0.4)).rg;
    float lick = tex2D(uNoise, float2(y * 0.0034 - t * 3.10, 0.63 + side * 0.2)).r;
    float reach = h + ((torn.r - 0.5) * 20.0 + saturate(lick - 0.45) * 26.0) * saturate(y / 120.0) * uOpen;
    float u = abs(x) / max(1.0, h);

    // a cylinder: what is on it crowds together towards its rims and turns round it; the far side shows through the gaps in the near one, turning the other way
    float a = asin(clamp(x / max(1.0, h), -0.999, 0.999)) / PI;      // -0.5 .. 0.5 across the near side
    float depth = sqrt(saturate(1.0 - u * u));                       // 1 in the middle, 0 at the rims
    float bend = tex2D(uNoise, float2(a * 0.9 + t * 0.5, y * 0.00090 - t * 2.4)).r - 0.5;
    float2 near = float2(a * 1.10 + t * 0.62 + y * 0.00028 + bend * 0.13, y * 0.00042 - t * 1.55);
    float threads = tex2D(uNoise, near).g;
    float fine = tex2D(uNoise, near * float2(2.1, 1.6) + float2(0.4, -t * 1.1)).g;
    float2 back = float2(0.5 - a * 1.00 + t * 0.45 - y * 0.00025 + bend * 0.08, y * 0.00036 - t * 1.05);
    float behind = tex2D(uNoise, back).g;
    float cloud = tex2D(uNoise, float2(a * 0.6 + t * 0.30, y * 0.00050 - t * 1.0)).r;

    // the skin of it is thin: seen edge on, at the rims, there is more of it to look through
    float rim = smoothstep(0.785, 0.975, u + (torn.g - 0.3) * 0.06);
    float heat = 0.015 + 0.20 * cloud * cloud + rim * 1.02;
    heat += threads * threads * (0.50 + 0.34 * cloud) + fine * fine * fine * 0.30 + behind * behind * 0.24 * depth;
    // the thread at its heart
    float sway = (tex2D(uNoise, float2(0.77, y * 0.0013 - t * 2.9)).r - 0.5) * 22.0 * saturate(y / 200.0);
    float core = abs(x - sway) / (uHalf * (0.050 + 0.014 * sin(y * 0.031 - t * 61.0) * (1.0 - uCalm)) * uOpen + 1.0);
    heat = max(heat, 1.34 - core * 0.36) + 0.30 * exp(-core * 0.24);
    // blazing where it leaves her, and at its head as it climbs
    float foot = saturate(1.0 - y / (uHalf * 2.1));
    heat += 1.05 * foot * foot + 0.55 * saturate((y - uHead + 170.0) / 170.0) * step(t, 0.3);
    // past its rims it is flame, thinner and greener the further out
    heat = max(heat, 1.2 * step(h, thread));
    float past = saturate((abs(x) - h) / max(1.0, reach - h + 7.0 * uOpen + 1.0));
    heat = lerp(heat, 0.86 - past * 0.78, step(h, abs(x)));
    heat += grid * 0.030;
    float on = step(-2.0, y) * step(past, 0.96) * step(y, max(uHead * step(0.02, uOpen), uPilot));
    return float4(Fire(heat) * on, on);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float x = p.x - uQuad.x * 0.5;
    float y = uQuad.y - p.y - uBase;
    float t = uTime;
    float quick = 1.0 - (1.0 - uCalm) * 0.10 * (0.5 + 0.5 * cos(t * 85.0));
    float window = saturate((uQuad.x * 0.5 - abs(x)) / 90.0) * saturate((y + uBase) / 60.0);
    float h = max(4.0 * step(y, uPilot), uHalf * Shape(max(0.0, y)));
    float lit = max(uOpen, 0.45 * step(1.0, uPilot));
    float over = max(0.0, y - max(uHead, uPilot));
    float out1 = length(float2(max(0.0, abs(x) - h), over));
    float outside = max(saturate((abs(x) - h + 10.0) / 10.0), step(1.0, over));      // nothing is laid on the beam itself but a breath of it
    float up = saturate((y + 60.0) / 110.0) * lit;
    float air = (exp(-out1 / 22.0) * 0.60 + exp(-out1 / 105.0) * 0.36) * up * lerp(0.07, 1.0, outside);
    float r = length(float2(x, y * 1.05));
    float glare = (exp(-r / 60.0) * 1.0 + exp(-r / 170.0) * 0.36) * lit;
    float flare = exp(-abs(y) / 3.2) * exp(-abs(x) / 150.0) * lit * 1.1;
    float v = (air + glare + flare) * quick * window;
    v = floor(v * 40.0 + 0.5 + Bayer(p * 0.5)) / 40.0;
    float3 col = lerp(float3(0.200, 0.780, 0.030), float3(0.894, 0.980, 0.420), saturate(v * 0.75)) * v;

    // rings that climb round it, seen from under: the near half is the upper one, the far half goes behind the beam; two electrons on each, their light trailing
    float wide = uHalf * (1.42 + 0.05 * sin(t * 9.0));
    float tall = wide * (0.09 + 0.16 * saturate(y / 620.0));
    float gap = 156.0, climb = t * 5.2;
    float n = floor(y / gap - climb + 0.5);
    float2 q = float2(x / wide, (y - (n + climb) * gap) / tall);
    float k = max(0.02, length(q));
    float d = abs(k - 1.0) * k / max(0.0001, length(float2(q.x / wide, q.y / tall)));
    float front = step(0.0, q.y);
    float seen = max(front, step(h + 5.0, abs(x))) * lerp(0.45, 1.0, front) * uOpen * saturate(t * 6.0) * step(30.0, y) * step(y, uHead);
    float turn = t * 7.5 + n * 1.9;
    float lag = frac((turn - atan2(q.y, q.x)) / PI);                 // how far behind the nearer electron this point of the ring is (0 at it .. 1)
    float2 e = float2(cos(turn), sin(turn));
    float ahead = min(length(float2((q.x - e.x) * wide, (q.y - e.y) * tall)), length(float2((q.x + e.x) * wide, (q.y + e.y) * tall)));
    float line0 = (step(d, lerp(1.4, 2.6, front)) + exp(-d / 6.0) * 0.35) * (0.22 + 1.0 * exp(-lag * 3.2));
    col += (float3(0.698, 0.960, 0.180) * line0 + float3(1.0, 1.0, 0.82) * (step(ahead, 6.0) + exp(-ahead / 9.0) * 0.8)) * seen;
    return float4(saturate(col), 1.0);
}

// --- what gathers over her mouth ---

float4 SunPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uTime;
    float d = length(c);
    float turn = atan2(c.y, c.x) / (2.0 * PI);
    float ball = uHalf * 0.86;
    float n = d / ball;
    float z = sqrt(saturate(1.0 - n * n));                           // 1 towards us, 0 at its limb
    float2 s = c / ball;
    float2 on0 = float2(atan2(s.x, z + 0.15) / PI, asin(clamp(s.y, -1.0, 1.0)) / PI);      // where on the ball
    float size = 0.30 + uHalf * 0.0060;                              // a bigger one has more on it, not bigger things on it
    float2 q = on0 * size + float2(t * 0.11, t * 0.035);
    float bend = tex2D(uNoise, q * 1.3 + 0.4).r - 0.5;
    float boil = tex2D(uNoise, q * 1.1 + bend * 0.20 + float2(0.0, t * 0.05)).g;
    float small = tex2D(uNoise, q * 2.3 - bend * 0.24 - float2(t * 0.13, 0.0)).g;
    float cloud = tex2D(uNoise, q * 1.2 - float2(t * 0.06, 0.2)).r;
    float heat = 0.10 + 0.34 * cloud * cloud + boil * boil * 0.62 + small * small * 0.28 + 0.46 * pow(1.0 - z, 3.0) + uHeat * uHeat * 0.30;
    heat += (0.16 + 0.42 * uHeat * uHeat) * saturate(1.0 - n * 1.25);
    // flames off its edge: they lean the way it turns, and end where they are thin, not where they are dark
    float lean = turn + (d - ball) / max(8.0, uHalf) * 0.10;
    float tongue = tex2D(uNoise, float2(lean * 3.0 + t * 0.05, 0.17 + t * 0.21)).r * 0.6 + tex2D(uNoise, float2(lean * 5.0 - t * 0.04, 0.52 + t * 0.47)).r * 0.4;
    float long0 = uHalf * (0.10 + 0.62 * saturate(tongue - 0.36) * (0.7 + 0.8 * uHeat));
    float past = (d - ball) / max(2.0, long0);
    float body = step(d, ball);
    heat = lerp(0.92 - past * 0.52, heat, body);
    heat += Bayer(p * 0.5) * 0.03;
    float on = max(body, step(past, 1.0));
    return float4(Fire(heat) * on, on);
}

float4 SunLightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uTime;
    float d = length(c);
    float turn = atan2(c.y, c.x) / (2.0 * PI);
    float out1 = max(0.0, d - uHalf * 0.8);
    float air = exp(-out1 / (uHalf * 0.40 + 8.0)) * 0.85 + exp(-out1 / (uHalf * 1.5 + 30.0)) * 0.30;
    // rays that turn, each its own length
    float ray = tex2D(uNoise, float2(turn * 2.0 + t * 0.03, 0.31 + t * 0.02)).r * tex2D(uNoise, float2(turn * 3.0 - t * 0.05, 0.74)).r;
    float rays = saturate(ray * 3.2 - 0.62) * exp(-out1 / (uHalf * 1.1 + 40.0)) * (0.30 + 0.75 * uHeat);
    float edge = saturate(1.0 - d / (uQuad.x * 0.5));
    float v = (air * (0.5 + 0.5 * uHeat) + rays) * saturate(edge * 4.0) * uOpen;
    v = floor(v * 40.0 + 0.5 + Bayer(p * 0.5)) / 40.0;
    float3 col = lerp(float3(0.200, 0.720, 0.020), float3(0.850, 0.970, 0.360), saturate(v)) * v;
    return float4(saturate(col), 1.0);
}

technique OmegaBeam { pass P0 { PixelShader = compile ps_3_0 BeamPS(); } }
technique OmegaLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
technique OmegaSun { pass P0 { PixelShader = compile ps_3_0 SunPS(); } }
technique OmegaSunLight { pass P0 { PixelShader = compile ps_3_0 SunLightPS(); } }
