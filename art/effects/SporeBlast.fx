// SporeBlast.fx - Cogpunk 0.82.0: the Fungimancer's explosions (user: "improve fungimancer lasers mushroons and explosion visuals"): whatever he blows up goes up as a
// toadstool. A flash and a ring that runs out to the very edge of what it hits, a ball of burning spores that fills it, and out of that a cloud on a stem, its spotted
// cap rolling over itself outwards and under, its gills lit from inside, that cools from white to violet and comes apart. Content/Bosses/Fungimancer/SporeArt.cs draws it over a quad of uQuad px:
//   BlastCloud (alpha blend)  the ball, the stem, the cap, the skirt along the ground: opaque or nothing, never see-through
//   BlastLight (added)        the flash and its rays, the ring, the glow, spores thrown out that sink and wink out
//   Reach (alpha blend)       before his missile goes off: how far it will hit, filling up as its fuse burns down (hostile: ember)
// uPrism 1: the rainbow mushroom's own, every band of the spectrum in its cap, its ring parted into its colours.
// s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the 2 px grid, every value in bands. Branch-free (FNA's MojoShader
// mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug). Colours of art/palettes/cogpunk.gpl (Amethyst; uColors: Spectrum.Colors).
// Compile: python -P tools/compile_fx.py art/effects/SporeBlast.fx Assets/Effects/SporeBlast.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uAge;                // seconds since it went off
float uLife;               // seconds it lasts
float uRadius;             // px: how far it hits (the rainbow one: the size of its cloud)
float2 uQuad;
float2 uAt;                // px from the quad's corner to its middle
float uSeed;
float uPrism;
float uRing;               // px a second: how fast its ring runs, 0: to uRadius and no further
float uCalm;               // 1: reduced flashing
float3 uColors[8];

static const float PI = 3.14159265;

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233)) + uSeed * 37.7) * 43758.5453);
}

float3 Pick(float i)
{
    float k = i - floor(i / 8.0) * 8.0;
    float3 c = uColors[0];
    [unroll] for (int n = 1; n < 8; n++)
    {
        c = lerp(c, uColors[n], step(n, k));
    }
    return c;
}

// burning spores, from cold smoke to white
float3 Spores(float v)
{
    float3 c = float3(0.086, 0.043, 0.110);
    c = lerp(c, float3(0.141, 0.047, 0.157), step(0.08, v));         // Amethyst 0
    c = lerp(c, float3(0.306, 0.086, 0.345), step(0.20, v));         // 1
    c = lerp(c, float3(0.502, 0.141, 0.549), step(0.33, v));         // 2
    c = lerp(c, float3(0.722, 0.227, 0.745), step(0.46, v));         // 3
    c = lerp(c, float3(0.894, 0.439, 0.902), step(0.59, v));         // 4
    c = lerp(c, float3(0.973, 0.722, 0.973), step(0.72, v));         // 5
    c = lerp(c, float3(1.000, 0.925, 0.965), step(0.84, v));
    c = lerp(c, float3(1.000, 1.000, 1.000), step(0.95, v));
    return c;
}

// one of the rainbow's colours as bright as v
float3 Lit(float3 c, float v)
{
    float3 o = c * float3(0.20, 0.16, 0.30);
    o = lerp(o, c * float3(0.44, 0.38, 0.54), step(0.14, v));
    o = lerp(o, c * float3(0.74, 0.70, 0.80), step(0.29, v));
    o = lerp(o, c, step(0.45, v));
    o = lerp(o, lerp(c, float3(1.0, 1.0, 1.0), 0.36), step(0.62, v));
    o = lerp(o, lerp(c, float3(1.0, 1.0, 1.0), 0.72), step(0.78, v));
    o = lerp(o, float3(1.0, 1.0, 1.0), step(0.93, v));
    return o;
}

float4 CloudPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 q = (p - uAt) / uRadius;
    q.y = -q.y;                                                      // up
    float t = uAge, k = saturate(uAge / uLife);
    float grid = Bayer(p * 0.5);
    float size = uRadius / 125.0;                                    // a bigger one has more on it, not bigger things on it

    float open = 1.0 - exp(-t * 26.0);
    float rise = 1.0 - exp(-t * lerp(4.2, 2.6, saturate(size - 1.0)));
    float swell = 1.0 - exp(-t * 8.0);

    // space bent, so nothing in it is round
    float2 bend = tex2D(uNoise, q * 0.30 * size + float2(uSeed, -t * 0.35)).rb - 0.5;
    float2 s = q + bend * float2(0.13, 0.10) * (0.5 + 0.5 * swell);

    // the cap: a dome over a hollow, wider as it climbs
    float cy = -0.04 + 1.00 * rise;
    float cw = swell * (0.46 + 0.34 * rise);
    float up = swell * (0.40 + 0.05 * rise), down = up * lerp(1.0, 0.46, rise);
    float above = step(cy, s.y);
    float2 e = float2(s.x / max(0.01, cw), (s.y - cy) / max(0.01, lerp(down, up, above)));
    float hollow = saturate(1.0 - abs(s.x) / max(0.01, cw * 0.62)) * 0.16 * rise * (1.0 - above);        // tucked up under it, round the stem
    float cap = (1.0 - length(e)) * up - hollow * saturate(-(s.y - cy) / max(0.01, down)) * 1.6;
    // the stem: broad at its foot, drawn up into the cap
    float foot = -0.26;
    float climb = saturate((s.y - foot) / max(0.05, cy - foot));
    float stem = min(swell * (0.13 + 0.17 * (1.0 - climb) * (1.0 - climb) + 0.05 * climb * climb) - abs(s.x), min(s.y - foot, cy - s.y));
    // what runs out along the ground under it
    float2 g = float2(s.x / (0.30 + 0.62 * swell + 0.10 * k), (s.y - foot - 0.02) / 0.135);
    float skirt = (1.0 - length(g)) * 0.135;
    // the first ball of it, out to the edge of what it hits; it burns away as the rest climbs out of it
    float ball = 0.95 * open - length(s * float2(1.0, 1.02));
    float left = saturate((t - 0.07) / 0.17) + max(0.0, t - 0.20) * 6.0;

    // how each moves: the cap rolls, up in the middle, out over the top and under; the stem streams up; the ball bursts outwards
    float side = lerp(-1.0, 1.0, step(0.0, s.x));
    float2 hub = float2(side * cw * 0.54, cy - 0.02);
    float2 v = (s - hub) / max(0.05, cw * 0.52);
    float around = atan2(v.y, v.x * side) / (2.0 * PI);
    float2 roll = float2(around * 2.0 + t * 1.05 + side * 0.21, length(v) * 0.42 * size - t * 0.10);
    float2 stream = float2(s.x * 1.15 * size, s.y * 0.55 * size - t * 0.85);
    float turn = atan2(s.y, s.x) / (2.0 * PI);
    float2 burst = float2(turn * 3.0 + uSeed, length(s) * 0.42 * size - t * 1.7);
    float inCap = step(max(stem, skirt), cap);
    float2 way = lerp(stream, roll, inCap);
    float isBall = step(max(cap, max(stem, skirt)), ball - left * 0.9);
    way = lerp(way, burst, isBall) + uSeed;

    float lump = tex2D(uNoise, way * float2(1.0, 0.9)).r;
    float crease = tex2D(uNoise, way * 1.0 + 0.31).g;
    float small = tex2D(uNoise, way * 2.0 + float2(0.17, 0.53)).g;
    float d = max(max(cap, stem), skirt) + (lump - 0.46) * lerp(0.13, 0.20, inCap) * swell;
    float dBall = ball + (lump - 0.5) * 0.30 - left * (0.55 + 1.1 * (0.75 - lump));

    // round: light from the top left on its billows, the fire inside seen in the creases and under the cap
    float heat = exp(-t * 6.5);
    float shade = 0.40 + 0.26 * (e.y * above - e.x * 0.60) * inCap - 0.09 * (1.0 - inCap) * clamp(s.x / 0.22, -1.0, 1.0) + (lump - 0.5) * 0.72 - crease * crease * 0.36 - small * small * 0.14;
    float inside = crease * crease * (1.05 - k * 1.5) + small * small * 0.36 * (1.0 - k * 1.4);
    float bright = shade * (1.0 - 0.42 * k) + max(0.0, inside) * (0.62 - 0.30 * inCap) + heat * 0.95;
    // spots on its cap, carried outwards as it rolls; under it gills, the fire behind them
    float dome = inCap * above;
    float2 on0 = float2(e.x / max(0.35, sqrt(saturate(1.0 - e.y * e.y * 0.55))), e.y);
    float ride = 0.10 * rise + t * 0.10;
    on0 += (lump - 0.5) * 0.10;
    float spot = max(max(step(length((on0 - float2(-0.46 - ride, 0.40)) * float2(1.15, 1.35)), 0.23), step(length((on0 - float2(0.06 + ride * 0.3, 0.64)) * float2(0.90, 1.60)), 0.25)),
        max(step(length((on0 - float2(0.55 + ride, 0.30)) * float2(1.40, 1.35)), 0.21), step(length((on0 - float2(-0.08 - ride * 0.5, 0.14)) * float2(1.25, 1.50)), 0.15)));
    float calmer = dome * saturate(rise * 1.6 - 0.35);
    bright = lerp(bright, 0.27 + (bright - 0.42) * 0.52 + 0.10 * e.y + heat * 0.5, calmer * (1.0 - 0.4 * k));
    bright = lerp(bright, 1.02 - 0.52 * k - 0.16 * (e.x + 0.4) + (lump - 0.5) * 0.25, spot * calmer);
    float gills = inCap * (1.0 - above) * rise * saturate(1.0 - abs(e.x) * 0.9);
    float rib = step(0.46, frac(e.x * (4.5 + size) + bend.x * 0.8));
    bright = lerp(bright, (0.34 + 0.52 * rib) * (1.15 - 0.85 * k) + heat * 0.8, gills * step(0.18, gills));
    float hot = 1.02 - left * 0.80 - length(s) * 0.42 + (lump - 0.5) * 0.95 + crease * crease * 0.55 - small * small * 0.20 + saturate(1.0 - t / 0.035) * 0.6;
    bright = lerp(bright, hot, isBall);
    // its rim dark, two pixels of it
    float deep = max(d, dBall);
    bright -= 0.20 * step(deep * uRadius, 3.0) * (1.0 - heat);
    bright = saturate(bright + grid * 0.05);

    // the rainbow one: bands that go over its cap from the top down and round with the roll, and up its stem
    float band = lerp(s.y * 5.2 - t * 5.0, 7.4 - (e.y * 0.5 + 0.5) * 7.0 + abs(e.x) * 1.7 + (lump - 0.5) * 1.6, inCap);
    float3 c = lerp(Spores(bright), Lit(Pick(floor(band + 8.0)), bright), uPrism);
    // it goes out from its thin places on, its edges first
    float hole = tex2D(uNoise, way * 1.5 + 0.7).r * 0.62 + lump * 0.38;
    float gone = smoothstep(0.38, 1.0, k);
    float on = step(0.0, deep) * step(gone * 1.06 - 0.02, hole + saturate(deep * 2.2) * (1.0 - gone) * 0.9);
    return float4(c * on, on);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uAt;
    float t = uAge, k = saturate(uAge / uLife);
    float d = length(c), n = d / uRadius;
    float turn = atan2(c.y, c.x) / (2.0 * PI) + 0.5;
    float calm = 1.0 - uCalm * 0.6;

    // the flash and its rays, a tenth of a second
    float flash = saturate(1.0 - t / 0.10);
    float core = saturate(1.0 - n / (0.35 + 0.70 * flash)) * flash * 1.6;
    float spoke = turn * 11.0 + uSeed * 5.0;
    float sh = Hash(float2(fmod(floor(spoke), 11.0), 5.0));
    float aside = abs(frac(spoke) - 0.5) * 2.0 * PI / 11.0 * d;
    float rays = step(aside, uRadius * 0.07 * saturate(1.0 - n / (0.75 + 0.6 * sh))) * saturate(1.0 - t / 0.13);

    // the ring: to the edge of what it hits, thin and sharp, breaking up as it goes out; the rainbow's runs on over the screen, parted into its colours
    float rt = saturate(t / 0.115);
    float at = lerp(uRadius * (1.0 - (1.0 - rt) * (1.0 - rt)), 60.0 + uRing * t, step(1.0, uRing));
    float fades = lerp(saturate(1.0 - (t - 0.05) / 0.17), saturate(1.0 - t / (uLife * 0.55)), step(1.0, uRing));
    float torn = tex2D(uNoise, float2(turn * 3.0, uSeed + t * 0.5)).r - 0.5;
    float off = d - at + torn * 9.0 * step(1.0, uRing);
    float wide = lerp(4.0 + 9.0 * (1.0 - rt), 9.0 + 26.0 * k, step(1.0, uRing));
    float crisp = step(abs(off + wide * 0.5), wide * 0.5) * fades;
    float glow = exp(-abs(off + wide * 0.5) / (wide * 1.4)) * 0.40 * fades;
    float part = clamp(floor((off / (wide * 2.2) + 1.0) * 8.0), 0.0, 7.0);
    float inPart = step(-1.0, off / (wide * 2.2)) * step(off, 0.0) * fades;

    // the heat of it on the air
    float2 up = float2(c.x, c.y + uRadius * 0.95 * (1.0 - exp(-t * 4.0)));
    float air = exp(-min(d, length(up)) / (uRadius * 0.42)) * 0.62 * exp(-t * 4.6) * saturate(t * 40.0);

    // spores thrown out: fast, slowing, then sinking, each winking out in its turn
    float count = 44.0;
    float3 sparks = float3(0.0, 0.0, 0.0);
    [unroll] for (int j = 0; j < 2; j++)
    {
        float lay = turn * count + j * 0.5;
        float id = fmod(floor(lay), count);
        float h = Hash(float2(id, 1.0 + j * 7.0)), h2 = Hash(float2(id, 9.0 + j * 3.0)), h3 = Hash(float2(id, 23.0 + j));
        float far = uRadius * (0.35 + 0.95 * h) * (1.0 - exp(-t * (4.0 + 5.0 * h2)));
        float angle = (id + 0.5 + (h3 - 0.5) * 0.7 - j * 0.5) / count * 2.0 * PI - PI;
        float2 o = float2(cos(angle), sin(angle)) * far + float2(sin(t * 5.0 + h * 9.0) * 4.0, 46.0 * t * t * h2);
        float2 m = abs(c - floor(o / 2.0) * 2.0 - 1.0);
        float s0 = lerp(3.0, 1.2, step(0.5, saturate(t / (uLife * (0.35 + 0.65 * h3)))));
        float live = step(t, uLife * (0.30 + 0.62 * h3)) * step(0.01, t);
        float wink = 0.65 + 0.35 * sin(t * 40.0 * (0.6 + h) + h2 * 20.0) * (1.0 - uCalm);
        float3 hue = lerp(lerp(float3(0.263, 0.867, 0.973), float3(0.973, 0.722, 0.973), step(0.4, h2)), Pick(floor(h * 8.0)), uPrism);
        sparks += hue * (step(max(m.x, m.y), s0) + exp(-length(m) / 5.0) * 0.35) * live * wink;
    }

    float v = (core + rays * 0.85 + air) * calm;
    v = floor(v * 24.0 + 0.5 + Bayer(p * 0.5)) / 24.0;
    float3 warm = lerp(float3(0.894, 0.439, 0.902), float3(1.0, 0.95, 1.0), saturate(core * 1.2 + rays));
    float3 sum = warm * v + sparks;
    sum += lerp(float3(1.0, 0.86, 1.0) * (crisp * 0.95 + glow), Pick(part) * inPart * 0.95 + float3(1.0, 1.0, 1.0) * (step(abs(off), 2.0) * fades + glow * 0.5), uPrism) * calm;
    float2 rim = min(coords, 1.0 - coords) * uQuad / 24.0;
    return float4(saturate(sum) * saturate(min(rim.x, rim.y)), 1.0);
}

float4 ReachPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uAt;
    float r = length(c), fuse = saturate(uAge / uLife), t = uAge;
    float turn = atan2(c.y, c.x) / (2.0 * PI) + 0.5;
    float grid = Bayer(p * 0.5);
    // its edge: dashes that run round it, a thin line inside them running the other way, points that aim at its middle
    float rim = step(abs(r - uRadius + 1.5), 1.6) * step(frac(turn * 22.0 + t * 0.9), 0.60 + 0.40 * fuse);
    float line0 = step(abs(r - uRadius + 8.0), 1.1) * step(frac(turn * 60.0 - t * 1.6), 0.45);
    float tip = abs(frac(turn * 8.0 - t * 0.35) - 0.5) / 8.0 * 2.0 * PI * r;
    float inwards = uRadius - 11.0 - r;
    float points = step(tip, 6.5 - inwards * 0.55) * step(0.0, inwards) * step(inwards, 12.0);
    // it fills from the middle out
    float full = uRadius * (1.0 - (1.0 - fuse) * (1.0 - fuse));
    float front = step(abs(full - r), 1.6 + 2.0 * fuse) * step(r, uRadius);
    float fill = step(r, min(full, uRadius)) * (0.10 + 0.10 * fuse) * step(0.0, grid + 0.10 + 0.5 * step(0.5, frac(r / 22.0 - t * 2.2)));
    float strength = 0.42 + 0.58 * fuse;
    float a = max(max(max(rim, points * 0.85), line0 * 0.6), front * 0.75) * strength;
    float3 hot = lerp(float3(0.925, 0.443, 0.157), float3(1.0, 0.780, 0.353), max(front, step(0.75, fuse) * step(0.5, frac(t * 11.0)) * (1.0 - uCalm)));
    float3 col = lerp(float3(0.808, 0.290, 0.220) * fill, hot * a, step(0.01, a));
    float alpha = max(a, fill);
    return float4(col, alpha);
}

technique Reach { pass P0 { PixelShader = compile ps_3_0 ReachPS(); } }
technique BlastCloud { pass P0 { PixelShader = compile ps_3_0 CloudPS(); } }
technique BlastLight { pass P0 { PixelShader = compile ps_3_0 LightPS(); } }
