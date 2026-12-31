// Fallout.fx - Cogpunk 0.99.0: the Irradiated Scales' chain (its Chain Reaction since 0.100.0): an enemy that dies irradiated goes off as a small mushroom cloud. A flash with her
// trefoil in it and a ring that runs out to the edge of what it hits; a ball of green fire that burns itself out as a cloud climbs out of it on its stem, rolling over itself, its smoke the slate of her hide with the
// fire showing in its creases; ashes that still glow and come down slowly. Content/DisposalFacility/Scales/ScalesArt.cs draws it over a quad of uQuad px:
//   FalloutCloud (alpha blend)  the ball, the stem, the cap, the collar round it and what runs out along the ground: opaque or nothing
//   FalloutLight (added)        the flash, the trefoil, the ring, the glow on the air, the ashes
// s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the 2 px grid, every value in bands. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader:
// the 0.19.1 JadeWish bug). Colours of art/palettes/cogpunk.gpl (Fellfire, Emerald, Gilt, Jadestone). Its cloud is built the way SporeBlast.fx's toadstool is.
// Compile: python -P tools/compile_fx.py art/effects/Fallout.fx Assets/Effects/Fallout.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uAge;                // seconds since it went off
float uLife;               // seconds it lasts
float uRadius;             // px: how far it hits: its ring runs that far
float uBody;               // px: how big the cloud itself is: never as big as what it hits, so that a crowd of them doesn't hide the fight
float2 uQuad;
float2 uAt;                // px from the quad's corner to its middle
float uSeed;
float uCalm;               // 1: reduced flashing

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233)) + uSeed * 7.13) * 43758.5453);
}

// heat 0..1 to fire, from the dark to white (SalamancerOmega.fx's)
float3 Fire(float heat)
{
    float3 c = float3(0.031, 0.133, 0.086);                          // Emerald 0
    c = lerp(c, float3(0.016, 0.306, 0.063), step(0.14, heat));      // Fellfire 1
    c = lerp(c, float3(0.024, 0.424, 0.055), step(0.24, heat));      // 2
    c = lerp(c, float3(0.118, 0.627, 0.024), step(0.34, heat));      // 3
    c = lerp(c, float3(0.243, 0.839, 0.008), step(0.44, heat));      // 4
    c = lerp(c, float3(0.463, 0.894, 0.000), step(0.54, heat));      // 5
    c = lerp(c, float3(0.698, 0.941, 0.000), step(0.64, heat));      // 6
    c = lerp(c, float3(0.894, 0.949, 0.039), step(0.74, heat));      // 7
    c = lerp(c, float3(1.000, 0.980, 0.871), step(0.86, heat));      // Gilt 9
    return c;
}

// smoke, by how much light falls on it: Jadestone
float3 Smoke(float v)
{
    float3 c = float3(0.118, 0.149, 0.137);
    c = lerp(c, float3(0.176, 0.227, 0.208), step(0.20, v));
    c = lerp(c, float3(0.259, 0.329, 0.294), step(0.38, v));
    c = lerp(c, float3(0.376, 0.486, 0.424), step(0.58, v));
    c = lerp(c, float3(0.549, 0.643, 0.518), step(0.79, v));
    return c;
}

float4 CloudPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 q = (p - uAt) / uBody;
    q.y = -q.y;                                                      // up
    float t = uAge, k = saturate(uAge / uLife);
    float grid = Bayer(p * 0.5);
    float size = uBody / 125.0;                                    // a bigger one has more on it, not bigger things on it

    float open = 1.0 - exp(-t * 28.0);
    float rise = 1.0 - exp(-t * 3.4);
    float swell = 1.0 - exp(-t * 8.5);

    float2 bend = tex2D(uNoise, q * 0.30 * size + float2(uSeed, -t * 0.35)).rb - 0.5;
    float2 s = q + bend * float2(0.15, 0.11) * (0.5 + 0.5 * swell);

    // the cap: a wide dome, its hem curling under
    float cy = -0.06 + 1.04 * rise;
    float cw = swell * (0.44 + 0.38 * rise);
    float up = swell * (0.34 + 0.05 * rise), down = up * lerp(1.0, 0.62, rise);
    float above = step(cy, s.y);
    float2 e = float2(s.x / max(0.01, cw), (s.y - cy) / max(0.01, lerp(down, up, above)));
    float hollow = saturate(1.0 - abs(s.x) / max(0.01, cw * 0.50)) * 0.15 * rise * (1.0 - above);
    float cap = (1.0 - length(e)) * up - hollow * saturate(-(s.y - cy) / max(0.01, down)) * 1.6;
    // the stem: broad at its foot, drawn up into the cap
    float foot = -0.26;
    float climb = saturate((s.y - foot) / max(0.05, cy - foot));
    float stem = min(swell * (0.115 + 0.19 * (1.0 - climb) * (1.0 - climb) + 0.07 * climb * climb) - abs(s.x), min(s.y - foot, cy - s.y));
    // a collar round it half way up, wider as it climbs
    float2 r0 = float2(s.x / max(0.01, 0.12 + 0.34 * rise * swell), (s.y - cy * 0.42 + 0.02) / 0.058);
    float collar = lerp(-1.0, (1.0 - length(r0)) * 0.058, step(0.10, t));
    // what runs out along the ground under it
    float2 g = float2(s.x / (0.30 + 0.66 * swell + 0.12 * k), (s.y - foot - 0.02) / 0.125);
    float skirt = (1.0 - length(g)) * 0.125;
    // the first ball of it, out to the edge of what it hits; it burns away as the rest climbs out of it
    float ball = 0.95 * open - length(s * float2(1.0, 1.02));
    float left = saturate((t - 0.06) / 0.16) + max(0.0, t - 0.18) * 6.0;

    // how each moves: the cap rolls, up in the middle, out over the top and under; the stem streams up; the ball bursts outwards
    float side = lerp(-1.0, 1.0, step(0.0, s.x));
    float2 hub = float2(side * cw * 0.54, cy - 0.02);
    float2 v = (s - hub) / max(0.05, cw * 0.52);
    float around = atan2(v.y, v.x * side) / (2.0 * PI);
    float2 roll = float2(around * 2.0 + t * 1.15 + side * 0.21, length(v) * 0.44 * size - t * 0.10);
    float2 stream = float2(s.x * 1.25 * size, s.y * 0.60 * size - t * 0.95);
    float turn = atan2(s.y, s.x) / (2.0 * PI);
    float2 burst = float2(turn * 3.0 + uSeed, length(s) * 0.42 * size - t * 1.7);
    float inCap = step(max(stem, max(skirt, collar)), cap);
    float2 way = lerp(stream, roll, inCap);
    float isBall = step(max(max(cap, collar), max(stem, skirt)), ball - left * 0.9);
    way = lerp(way, burst, isBall) + uSeed;

    float lump = tex2D(uNoise, way * float2(1.0, 0.9)).r;
    float crease = tex2D(uNoise, way * 0.62 + 0.31).g;
    float small = tex2D(uNoise, way * 1.15 + float2(0.17, 0.53)).g;
    float d = max(max(cap, collar), max(stem, skirt)) + (lump - 0.46) * lerp(0.12, 0.21, inCap) * swell;
    float dBall = ball + (lump - 0.5) * 0.30 - left * (0.55 + 1.1 * (0.75 - lump));

    // smoke, lit from the top left; the fire that is still in it shows in its creases, under the cap and up the stem, longest there
    float cool = exp(-t * 2.3);
    float shade = 0.56 + 0.30 * (e.y * above - e.x * 0.62) * inCap - 0.14 * (1.0 - inCap) * clamp(s.x / 0.20, -1.0, 1.0) + (lump - 0.5) * 0.95 - crease * crease * 0.30 - 0.16 * k;
    float under = inCap * (1.0 - above) * saturate(1.0 - abs(e.x) * 0.85);
    float vein = smoothstep(0.34, 0.92, crease) * 0.80 + smoothstep(0.45, 0.95, small) * 0.30;
    float glow = vein * (1.0 - 0.75 * k) + (1.0 - lump) * 0.20 + 0.66 * cool - 0.36 * k + under * (0.36 - 0.36 * k) + (1.0 - inCap) * (0.22 - 0.34 * k) - 0.24 * inCap * above * (1.0 - cool);
    float hot = 1.06 - left * 0.80 - length(s) * 0.42 + (lump - 0.5) * 0.95 + crease * crease * 0.55 - small * small * 0.20 + saturate(1.0 - t / 0.035) * 0.6;
    // its rim dark, two pixels of it
    float deep = max(d, dBall);
    float rim = step(deep * uBody, 3.0) * (1.0 - cool);
    shade = saturate(shade - 0.26 * rim + grid * 0.05);
    glow = saturate(glow - 0.34 * rim + grid * 0.03);
    float3 c = lerp(Smoke(shade), Fire(glow), step(0.43, glow));
    c = lerp(c, Fire(saturate(hot + grid * 0.05)), isBall);
    // it goes out from its thin places on, its edges first
    float hole = tex2D(uNoise, way * 1.5 + 0.7).r * 0.62 + lump * 0.38;
    float gone = smoothstep(0.42, 1.0, k);
    float on = step(0.0, deep) * step(gone * 1.06 - 0.02, hole + saturate(deep * 2.2) * (1.0 - gone) * 0.9);
    return float4(c * on, on);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uAt;
    float t = uAge, k = saturate(uAge / uLife);
    float d = length(c), n = d / uBody;
    float turn = atan2(c.y, c.x) / (2.0 * PI) + 0.5;
    float calm = 1.0 - uCalm * 0.6;
    float grid = Bayer(p * 0.5);

    // the flash and its rays, a tenth of a second
    float flash = saturate(1.0 - t / 0.10);
    float core = saturate(1.0 - n / (0.35 + 0.70 * flash)) * flash * 1.6;
    float spoke = turn * 13.0 + uSeed * 5.0;
    float sh = Hash(float2(fmod(floor(spoke), 13.0), 5.0));
    float aside = abs(frac(spoke) - 0.5) * 2.0 * PI / 13.0 * d;
    float rays = step(aside, uBody * 0.06 * saturate(1.0 - n / (0.75 + 0.6 * sh))) * saturate(1.0 - t / 0.13);

    // the ring: to the edge of what it hits, thin and sharp
    float rt = saturate(t / 0.115);
    float at = uRadius * (1.0 - (1.0 - rt) * (1.0 - rt));
    float fades = saturate(1.0 - (t - 0.05) / 0.17);
    float wide = 4.0 + 9.0 * (1.0 - rt);
    float off = d - at;
    float ring = (step(abs(off + wide * 0.5), wide * 0.5) * 0.95 + exp(-abs(off + wide * 0.5) / (wide * 1.4)) * 0.40) * fades;

    // her trefoil, stamped into the flash: a dot and three blades, one of them up; it opens with the ball and is gone with it
    float grown = lerp(0.55, 1.02, saturate(t / 0.09)), stay = 0.26;
    float m = n / grown;
    float third = abs(frac(atan2(c.x, -c.y) / (2.0 * PI / 3.0) + 0.5) - 0.5) * (2.0 * PI / 3.0);
    float blade = min(min(PI / 6.0 - third, 10.0) * d, min(m - 0.30, 1.0 - m) * grown * uBody);
    float dot0 = (0.19 - m) * grown * uBody;
    float inside = max(blade, dot0);
    float mark = step(0.0, inside) * lerp(0.42 + 0.30 * step(0.0, grid), 1.0, step(inside, 3.0)) * saturate(1.0 - (t - 0.05) / (stay - 0.05)) * step(0.017, t);

    // the heat of it on the air
    float2 up = float2(c.x, c.y + uBody * 0.95 * (1.0 - exp(-t * 4.0)));
    float air = exp(-min(d, length(up)) / (uBody * 0.42)) * 0.58 * exp(-t * 3.4) * saturate(t * 40.0);

    // ashes that still glow: thrown up and out, slowing, then coming down on the wind, each winking out in its turn
    float count = 38.0;
    float3 ashes = float3(0.0, 0.0, 0.0);
    [unroll] for (int j = 0; j < 2; j++)
    {
        float lay = turn * count + j * 0.5;
        float id = fmod(floor(lay), count);
        float h = Hash(float2(id, 1.0 + j * 7.0)), h2 = Hash(float2(id, 9.0 + j * 3.0)), h3 = Hash(float2(id, 23.0 + j));
        float far = uBody * (0.35 + 0.90 * h) * (1.0 - exp(-t * (4.0 + 5.0 * h2)));
        float angle = (id + 0.5 + (h3 - 0.5) * 0.7 - j * 0.5) / count * 2.0 * PI - PI;
        float2 o = float2(cos(angle), sin(angle)) * far + float2(sin(t * 4.0 + h * 9.0) * 5.0, 30.0 * t * t * (0.4 + h2) - 26.0 * t * h3);
        float2 b = abs(c - floor(o / 2.0) * 2.0 - 1.0);
        float s0 = lerp(3.0, 1.2, step(0.45, saturate(t / (uLife * (0.35 + 0.65 * h3)))));
        float live = step(t, uLife * (0.34 + 0.64 * h3)) * step(0.01, t);
        float wink = 0.65 + 0.35 * sin(t * 34.0 * (0.6 + h) + h2 * 20.0) * (1.0 - uCalm);
        float3 hue = lerp(float3(0.463, 0.894, 0.0), float3(0.894, 0.949, 0.30), step(0.55, h2));
        ashes += hue * (step(max(b.x, b.y), s0) + exp(-length(b) / 5.0) * 0.35) * live * wink;
    }

    float v = (core + rays * 0.85 + air) * calm;
    v = floor(v * 24.0 + 0.5 + grid) / 24.0;
    float3 warm = lerp(float3(0.360, 0.900, 0.060), float3(0.98, 1.0, 0.86), saturate(core * 1.2 + rays));
    float3 sum = warm * v + ashes;
    sum += float3(0.90, 1.0, 0.62) * ring * calm + float3(0.80, 1.0, 0.42) * mark * calm * 0.85;
    float2 rim = min(coords, 1.0 - coords) * uQuad / 24.0;
    return float4(saturate(sum) * saturate(min(rim.x, rim.y)), 1.0);
}

technique FalloutCloud { pass P0 { PixelShader = compile ps_3_0 CloudPS(); } }
technique FalloutLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
