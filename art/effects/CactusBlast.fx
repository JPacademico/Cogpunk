// CactusBlast.fx - Cogpunk 0.29.0: the Metal Cactus blowing up after Mechactus (user: "make so the metal cactus explodes after
// mechactus is defeated, and when the smoke of the explosion settles it reveals the mechactus artifact accessory (ensure cool
// sharder animation for this)"). Content/Secrets/MetalCactus/MetalCactusDetonation.cs draws it over a quad round the cactus's
// foot (uOrigin: the foot, px from the quad's top-left; uQuad: the quad's size), twice:
//   CactusSmoke (alpha blend): the cloud, built, not drawn (the pixel-art skill's rule for smoke): a fireball, a rising cap on a
//     stem and a skirt of dust rolling out along the ground, times noise that rolls upwards; cut at a threshold, so every pixel is
//     either opaque or empty, never see-through. Hot pixels in the embers' bands (white, yellow, orange, Mechactus magenta, red)
//     while it burns, then the desert's ivory dust in flat bands, lit from the top-left (the side facing the light a band up, the
//     far side down), a selective outline of its own ramp; a narrow 2 x 2 checker only where two bands meet. uClear (0 -> 1, the
//     dust settling) opens it from the core outwards and thins it away; uLight is the world's light there (the dust is lit, the
//     fire is not).
//   CactusGlow (added): the flash, a ring racing out, and from uReveal the core's light: ten rays turning slowly round it,
//     gold and jade by turns (the artifacts' colours), and a halo.
// Every sample on the 2 px grid, every value banded; branch-free (FNA's MojoShader mistranslates real branches next to a
// preshader: the 0.19.1 JadeWish bug). Colours from art/palettes/cogpunk.gpl (Ivory, Ember, Bloom, Steam, Brass, JadeyJade).
// Compile: fxc /T fx_2_0 /Op /Gfa /Fo Assets/Effects/CactusBlast.fxc art/effects/CactusBlast.fx

sampler uImage0 : register(s0);
float uTime;               // s since the blast
float2 uQuad;              // px: the quad's width and height
float2 uOrigin;            // px from the quad's top-left: the cactus's foot (the ground)
float uClear;              // 0 -> 1: the dust settling
float uReveal;             // 0 -> 1 -> 0: the core's light
float3 uLight;             // the world's light at the cloud (the dust only)
float uCoreLift;           // px over the ground where the core floats
float uSeed;
float uCalm;               // 1: reduced flashing

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233))) * 43758.5453);
}

float Noise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    float2 u = f * f * (3.0 - 2.0 * f);
    float a = Hash(i);
    float b = Hash(i + float2(1.0, 0.0));
    float c = Hash(i + float2(0.0, 1.0));
    float d = Hash(i + float2(1.0, 1.0));
    return lerp(lerp(a, b, u.x), lerp(c, d, u.x), u.y);
}

float Fbm(float2 p)
{
    return Noise(p) * 0.55 + Noise(p * 2.03 + 17.1) * 0.30 + Noise(p * 4.10 + 41.7) * 0.15;
}

float Grow(float t, float k)
{
    return 1.0 - exp(-t * k);
}

// The cloud's shape at c (px from the foot, y down), t s in: 1 at its heart, 0 at its rim and beyond.
float Body(float2 c, float t)
{
    float rise = 22.0 + 92.0 * Grow(t, 0.75);
    float capR = 44.0 + 62.0 * Grow(t, 1.4);
    float cap = length((c - float2(0.0, -rise)) / float2(capR * 1.15, capR * 0.85));
    float stemR = 16.0 + 12.0 * Grow(t, 2.0);
    float sy = clamp(c.y, -rise, 0.0);
    float stem = length(float2(c.x, c.y - sy)) / stemR;
    float skirt = length((c - float2(0.0, -6.0)) / float2(36.0 + 140.0 * Grow(t, 2.4), 12.0 + 18.0 * Grow(t, 1.8)));
    float fire = length(c - float2(0.0, -24.0)) / (12.0 + 64.0 * Grow(t, 10.0));
    float d = min(min(cap, stem), min(skirt, fire));
    return saturate(1.0 - d);
}

float Density(float2 c, float t)
{
    float n = Fbm(c / 26.0 + float2(uSeed, uSeed * 0.7) + float2(0.0, t * 0.45));
    float m = Noise(c / 11.0 - float2(t * 0.6, t * 1.1) + uSeed * 2.0);
    return Body(c, t) * (0.62 + 0.75 * n) - 0.18 * m;
}

// The same cloud with only the large roll of the noise: enough for which side faces the light.
float DensityCoarse(float2 c, float t)
{
    return Body(c, t) * (0.62 + 0.75 * Noise(c / 26.0 + float2(uSeed, uSeed * 0.7) + float2(0.0, t * 0.45)));
}

float4 SmokePS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uOrigin;
    float t = uTime;

    // settling: an opening grows round the core, and the rest thins away
    float dc = length(c - float2(0.0, -uCoreLift));
    float open = saturate((dc - (uClear * 170.0 - 26.0)) / 26.0);    // no opening at 0; most of the quad at 1
    float keep = open * (1.0 - uClear * uClear * 0.6);
    float dens = Density(c, t) * keep;
    float towardLight = DensityCoarse(c + float2(-6.0, -6.0), t) * keep;
    float thr = 0.30 + 0.85 * uClear * uClear;
    float a = step(thr, dens);

    // the 2 x 2 checker, in grid cells, for the strips where bands meet
    float2 cell = floor(p / 2.0);
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    float bayer = (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0;
    float jitter = (bayer - 0.375) * 0.08;

    // the dust: lit from the top-left, higher is lighter; sooty at first
    float lit = DensityCoarse(c, t) * keep - towardLight;
    float v = saturate(0.46 + lit * 1.6 - c.y / 520.0 - 0.18 * saturate(1.0 - t / 1.6) + jitter);
    float3 s0 = float3(0.204, 0.149, 0.118);
    float3 s1 = float3(0.408, 0.329, 0.251);
    float3 s2 = float3(0.596, 0.518, 0.408);
    float3 s3 = float3(0.769, 0.706, 0.588);
    float3 s4 = float3(0.894, 0.855, 0.753);
    float3 s5 = float3(0.980, 0.965, 0.902);
    float3 dust = s1;
    dust = lerp(dust, s2, step(0.25, v));
    dust = lerp(dust, s3, step(0.42, v));
    dust = lerp(dust, s4, step(0.60, v));
    dust = lerp(dust, s5, step(0.78, v));
    float rim = step(dens - thr, 0.07);                              // the outline: the cloud's outermost pixels
    dust = lerp(dust, lerp(s0, s2, step(0.0, lit)), rim);
    dust *= uLight;

    // the fire: hottest in the fireball's middle, cooling in under a second
    float fd = length(c - float2(0.0, -24.0)) / (10.0 + 70.0 * Grow(t, 10.0));
    float n2 = Noise(c / 9.0 + float2(uSeed * 3.0, -t * 2.0));
    float heat = (saturate(1.0 - fd) * 1.3 + (n2 - 0.5) * 0.4 + jitter) * saturate(1.0 - t / 0.85);
    float3 fire = float3(0.639, 0.188, 0.102);                       // Ember 1
    fire = lerp(fire, float3(0.761, 0.173, 0.439), step(0.33, heat)); // Bloom 3
    fire = lerp(fire, float3(0.925, 0.443, 0.157), step(0.50, heat)); // Ember 2
    fire = lerp(fire, float3(1.000, 0.780, 0.353), step(0.70, heat)); // Ember 3
    fire = lerp(fire, float3(1.000, 1.000, 1.000), step(0.90, heat)); // white
    float3 col = lerp(dust, fire, step(0.20, heat));
    return float4(col * a, a);
}

float4 GlowPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uOrigin;
    float t = uTime;
    float calm = 1.0 - uCalm * 0.6;

    float flash = saturate(1.0 - t / 0.2) * saturate(1.0 - length(c - float2(0.0, -24.0)) / 120.0) * calm;
    float rr = 12.0 + 168.0 * pow(saturate(t / 0.45) + 0.0001, 0.6);
    float ring = step(abs(length(c - float2(0.0, -12.0)) - rr), 3.0) * saturate(1.0 - t / 0.45) * calm;

    float2 rc = c - float2(0.0, -uCoreLift);
    float rd = length(rc);
    float sector = (atan2(rc.y, rc.x) / 6.2831853 + 0.5) * 10.0 + t * 0.04;
    float ray = step(frac(sector), 0.32) * saturate(1.0 - rd / 150.0) * step(14.0, rd);
    float halo = saturate(1.0 - rd / 46.0);
    float shimmer = 0.85 + 0.15 * sin(t * 5.0 + rd * 0.08) * (1.0 - uCalm);
    float reveal = (ray * 0.55 + halo * 0.6) * uReveal * shimmer;

    float v = floor(saturate(flash + ring * 0.9 + reveal) * 6.0 + 0.5) / 6.0;
    float odd = step(0.5, frac(floor(sector) * 0.5));
    float3 gold = float3(0.965, 0.906, 0.631);                       // Brass 5
    float3 jade = float3(0.482, 0.851, 0.655);                       // JadeyJade 4
    float3 col = lerp(gold, jade, odd * step(0.001, ray));
    col = lerp(col, float3(1.0, 0.839, 0.839), saturate((flash + ring) * 4.0));   // Bloom 6
    return float4(col * v, 1.0);
}

technique CactusSmoke
{
    pass P0
    {
        PixelShader = compile ps_3_0 SmokePS();
    }
}

technique CactusGlow
{
    pass P0
    {
        PixelShader = compile ps_3_0 GlowPS();
    }
}
