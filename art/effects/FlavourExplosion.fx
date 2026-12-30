// FlavourExplosion.fx - Cogpunk 0.90.0: the Eternal Fruit's last node (user: "it triggers a high damage aura explosion (cool effect) when consumed dealing 500 holy area damage"). Cut across, an apple shows five
// petals round a star of five seeds: a church's rose window. So the bite throws open a window of coloured glass as wide as what it hits, and that bursts. Content/Secrets/GrottoGarden/FlavourExplosion.cs draws
// it over a square of uQuad px round the eater, twice:
//   Glass (alpha blend): the panes, see-through as glass is, between leads that aren't: five petals with their seed chambers, a star in the middle, spandrels and a rim. It cracks, and every shard flies out, turns
//     smaller and is gone, the middle first: the fight shows again after a third of a second.
//   Light (added): the light drawn in before it opens, the flash, the light that falls through it, the snail's golden spiral unwinding out of the bite, the wave at the true edge of what is hit, and sparks.
// uRamp: the fruit's colours, darkest first (lead, glass x4, bright glass, gold, white): green for the Fruit of Life, violet for the Fruit of Death.
// Every sample on the 2 px grid, every value banded; branch-free (FNA's MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Compile: python -P tools/compile_fx.py art/effects/FlavourExplosion.fx Assets/Effects/FlavourExplosion.fxc --op --gfa

sampler uImage0 : register(s0);
float uGather;             // 0 -> 1: the light drawn in (1 from then on)
float uOpen;               // 0 -> 1: thrown open: its rim is at uRadius * Front(uOpen), and so is what it hits
float uBreak;              // 0 -> 1: it bursts
float uRadius;             // px: how far it hits
float uQuad;               // px: the square's side
float uSeed;
float uTurn;               // radians: it turns a little
float uCalm;               // 1: reduced flashing
float3 uRamp[8];

static const float TAU = 6.2831853;
static const float SHARD = 0.142;         // a shard's size, of the window's radius

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233))) * 43758.5453);
}

float Noise(float2 p)
{
    float2 i = floor(p);
    float2 f = frac(p);
    float2 u = f * f * (3.0 - 2.0 * f);
    return lerp(lerp(Hash(i), Hash(i + float2(1.0, 0.0)), u.x), lerp(Hash(i + float2(0.0, 1.0)), Hash(i + float2(1.0, 1.0)), u.x), u.y);
}

float Front(float x)
{
    float v = 1.0 - saturate(x);
    return 1.0 - v * v * v;
}

// A shard's own number. Hash's sine magnifies the last bit of what it is given, and the two loops below add their whole numbers up in a different order: with it a shard's heart was in two places, and there was
// a hole. This one gives nearly the same for nearly the same.
float Lot(float2 id, float k)
{
    float3 a = frac(float3(id.x, id.y, id.x) * float3(0.1031, 0.1030, 0.0973) + (uSeed + k) * 0.1371);
    a += dot(a, a.yzx + 33.33);
    return frac((a.x + a.y) * a.z);
}

float2 Heart(float2 id)
{
    return id + 0.5 + (float2(Lot(id, 0.0), Lot(id, 5.0)) - 0.5) * 0.64;                       // no further: or the nearest heart could be one the loop doesn't see
}

// The shards' grid is turned and leans over, so that no row of them shows; and back.
float2 ToGrid(float2 m)
{
    return float2(m.x * 0.883 + m.y * 0.469, m.y * 0.7064 - m.x * 0.1552) / SHARD;
}

float2 FromGrid(float2 g)
{
    return float2(g.x * 0.7064 - g.y * 0.469, g.x * 0.1552 + g.y * 0.883) * SHARD / 0.69654;
}

float4 GlassPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float front = max(uRadius * Front(uOpen), 1.0);
    float px = 1.0 / front;                                          // a pixel, of the window's radius
    float spread = 1.0 + 0.32 * Front(uBreak * 0.9);
    float2 m = c / front / spread;

    // the shard this pixel belongs to: the nearest heart
    float2 g = ToGrid(m);
    float2 home = floor(g);
    float best = 9.0;
    float2 mine = home;
    [unroll] for (int j = -1; j <= 1; j++)
    {
        [unroll] for (int i = -1; i <= 1; i++)
        {
            float2 id = home + float2(i, j);
            float2 off = g - Heart(id);
            float dist = dot(off, off);
            float win = step(dist, best);
            best = lerp(best, dist, win);
            mine = lerp(mine, id, win);
        }
    }
    float2 heart = Heart(mine);
    float h = Lot(mine, 11.0);
    float2 pin = FromGrid(heart);
    float away = length(pin);
    float late = 0.01 + 0.40 * away + 0.15 * h;                      // the middle goes first
    float loose = saturate((uBreak - late) / 0.42);
    float spin = (frac(h * 19.0) - 0.5) * 3.4 * loose;               // it tumbles
    float sn = sin(spin), cs = cos(spin);
    float2 l = (m - pin) / max(1.0 - loose, 0.02);
    float2 s = pin + float2(l.x * cs - l.y * sn, l.x * sn + l.y * cs);     // the place of the window this pixel of the shard shows
    float2 sg = ToGrid(s);
    float inset = 9.0;                                               // px of the shard's own edge, in shard units
    [unroll] for (int y = -1; y <= 1; y++)
    {
        [unroll] for (int x = -1; x <= 1; x++)
        {
            float2 other = Heart(mine + float2(x, y)) - heart;
            float len = max(length(other), 0.001);
            float gap = len * 0.5 - dot(sg - heart, other / len) + step(abs(x) + abs(y), 0.5) * 9.0;
            inset = min(inset, gap);
        }
    }
    float shard = step(-0.02 * (1.0 - loose), inset);                // whole, they touch
    float rim = step(inset * SHARD * front * (1.0 - loose), 2.0);    // px from its edge as it stands
    float cracked = step(late - 0.10, uBreak);

    // ---- the window at s (its radius is 1)
    float r = length(s);
    float turn = (atan2(s.y, s.x) - uTurn) / TAU * 5.0;
    float petal = floor(turn);
    float u = turn - petal - 0.5;                                    // -0.5 .. 0.5 across the petal
    float mid = (petal + 0.5) / 5.0 * TAU + uTurn;
    float2 out1 = float2(cos(mid), sin(mid));
    float along = dot(s, out1), across = dot(s, float2(-out1.y, out1.x));
    float bow = lerp(0.66, 0.915, sqrt(saturate(1.0 - 4.0 * u * u))); // the petal's round end
    float side = (0.5 - abs(u)) / 5.0 * TAU * r;                     // to the bar between two petals
    float chamber = length(float2((along - 0.46) * (along > 0.46 ? 1.0 : 0.62), across * 1.75)) - 0.105;
    float pip = length(float2((along - 0.475) * (along > 0.475 ? 1.0 : 0.55), across * 2.1)) - 0.036;
    float hub = r - 0.225;
    // the star in the hub: folded into one tenth of it, a single line
    float fold = abs(u) / 5.0 * TAU;
    float2 f = float2(cos(fold), sin(fold)) * r;
    float star = dot(f - float2(0.185, 0.0), float2(0.3090, 0.9511));

    // the leads: px to the nearest of them; gold where they catch the light, dark on either side
    float w = min(min(abs(bow - r), abs(hub)), min(abs(chamber) / 1.3, lerp(9.0, side, step(0.0, hub) * step(r, bow))));
    w = min(w, lerp(9.0, abs(star), step(hub, 0.0))) * front;
    float band = abs(r - 0.966) * front;                             // the rim, a ring of its own
    float wide = 0.034 * front;
    float lead = max(step(w, 4.0), step(band, wide));
    float beadAt = abs(frac(turn * 6.0) - 0.5) / 30.0 * TAU * r;     // round studs of light along it
    float stud = length(float2(beadAt, r - 0.966)) * front;

    // the panes: each a colour, its bands running outwards, a tone of its own to a shard
    float inPetal = step(r, bow) * step(0.0, hub);
    float inChamber = step(chamber, 0.0);
    float inStar = step(hub, 0.0) * step(star, 0.0);
    float streak = Noise(float2(u * 26.0 + petal * 7.0, r * 5.0 + uSeed)) - 0.5;
    float tone = 0.7 + 2.3 * saturate((r - 0.2) / 0.72) + streak * 1.5 + (h - 0.5) * 1.2;
    float3 glass = lerp(uRamp[4], uRamp[3], step(1.6, tone));
    glass = lerp(glass, uRamp[2], step(2.5, tone));
    glass = lerp(glass, uRamp[1], step(3.5, tone));
    float3 warm = lerp(uRamp[6], float3(0.965, 0.906, 0.631), step(0.5, frac(h * 7.0)));
    float3 pane = lerp(warm, glass, inPetal);
    pane = lerp(pane, uRamp[5], inPetal * inChamber);
    pane = lerp(pane, uRamp[0], inPetal * step(pip, 0.0));
    pane = lerp(pane, lerp(uRamp[2], uRamp[7], inStar), step(hub, 0.0));
    float glint = step(0.80, frac(h * 13.0)) * loose;                // a shard that turns catches the light
    pane = lerp(pane, uRamp[7], glint * 0.7);

    float thick = 0.60 + 0.14 * inChamber * inPetal + 0.26 * step(pip, 0.0);  // how much of what is behind it a pane hides
    float lit = dot(s / max(r, 0.01), float2(-0.62, -0.78));          // the metal is lit from the top left
    float3 gold = lerp(uRamp[6], float3(0.965, 0.906, 0.631), step(0.25, lit));
    gold = lerp(gold, float3(0.541, 0.365, 0.133), step(lit, -0.45));
    float3 metal = lerp(uRamp[0], gold, max(step(w, 1.4) * step(wide, band), step(band, wide - 2.5)));
    metal = lerp(metal, uRamp[0], step(stud, 7.0) * step(band, wide));
    metal = lerp(metal, uRamp[7], step(stud, 4.6) * step(band, wide));
    float broken = cracked * rim;                                    // a crack is white, a shard's edge bright
    float3 colour = lerp(pane, metal, lead);
    colour = lerp(colour, lerp(uRamp[5], uRamp[7], step(loose, 0.2)), broken);
    float solid = saturate(lead + broken);
    float a = lerp(thick, 1.0, solid);
    float shown = shard * step(r, 1.0) * step(0.001, uOpen) * step(loose, 0.985);
    float shine = (0.34 - 0.24 * saturate(uBreak * 1.7)) * (1.0 - uCalm * 0.5) * (1.0 - solid);   // the light that falls through a pane is added to what is behind it
    return float4(colour * (a + shine) * shown, a * shown);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float calm = 1.0 - uCalm * 0.65;
    float d = length(c);
    float n = d / uRadius;
    float ang = atan2(c.y, c.x);
    float turn = (ang - uTurn) / TAU;
    float front = uRadius * Front(uOpen);
    float gone = uBreak;
    float open = step(0.001, uOpen);

    // before it opens: thin lines of light drawn into the bite, and a star that grows there
    float line1 = frac(turn) * 20.0;
    float own = Hash(float2(floor(line1), uSeed));
    float at = uRadius * 0.70 * (1.0 - frac(uGather * 0.9 + own));
    float inward = step(abs(frac(line1) - 0.5) / 20.0 * TAU * d, 1.5) * step(abs(d - at), 15.0) * (1.0 - open) * uGather;
    float2 cross1 = abs(c);
    float big = max(cross1.x, cross1.y), small = min(cross1.x, cross1.y);
    float glint = step(small * (1.0 + big * 0.10), 2.0 + 8.0 * uGather) * step(big, 14.0 + 60.0 * uGather) * (1.0 - open);

    // the flash
    float flash = open * saturate(1.0 - uOpen / 0.60) * calm;
    float core = saturate(1.2 - n / (0.16 + 0.70 * uOpen)) * flash * 1.4;

    // light through the bars between the petals: ten beams, long and thin, brightest at the bite
    float five = abs(frac(turn * 5.0 + 0.5) - 0.5) / 5.0 * TAU * d;
    float ten = abs(frac(turn * 10.0 + 0.5) - 0.5) / 10.0 * TAU * d;
    float reach = saturate(1.0 - d / (front * 1.22 + 1.0));
    float beams = (step(five, 1.0 + 9.0 * reach) * 0.55 + step(ten, 1.0 + 4.0 * reach) * 0.35) * reach * open * saturate(1.0 - gone * 2.1) * calm;

    // the snail's spiral, in gold, unwinding out of the bite: two arms, as wide everywhere
    float wind = turn * 2.0 - log(max(d, 3.0) / uRadius) * 0.80 + uOpen * 0.85 + gone * 1.1;
    float coil = abs(frac(wind) - 0.5) * d / 0.80;                    // px from its line
    float thin = 1.0 - saturate(gone * 1.25);
    float held = step(d, front * (0.93 + 0.36 * gone)) * step(uRadius * 0.95 * gone, d) * open;
    float spiral = step(coil, 1.0 + 6.0 * thin) * held * step(0.02, thin);
    float bright = step(coil, 1.0 + 2.0 * thin) * spiral;

    // the wave at the edge of what it hits
    float ring = step(abs(d - front), 2.0 + 7.0 * (1.0 - uOpen)) * open * saturate(1.0 - gone * 3.0);

    // sparks thrown out with the shards, each going out in its turn
    float count = 60.0;
    float sector = floor(frac(turn) * count);
    float h1 = Hash(float2(sector, uSeed + 2.0));
    float h2 = Hash(float2(sector, uSeed + 9.0));
    float h3 = Hash(float2(sector, uSeed + 23.0));
    float far = uRadius * (0.30 + 0.92 * h1) * Front(uOpen * 0.45 + gone * 0.70);
    float arc = (frac(frac(turn) * count) - 0.5 + (h3 - 0.5) * 0.5) * TAU / count * d;
    float bead = step(abs(arc) + abs(d - far) * 0.30, 2.0 + 2.5 * h2) * step(0.22, h2) * step(gone, 0.35 + 0.65 * h3) * open;

    float v = saturate(core + beams + inward + glint + ring * 0.9);
    v = floor(v * 7.0 + 0.5) / 7.0;
    float white = saturate(core * 0.9 + glint + ring * 0.7 + beams * 0.6);
    float3 sum = lerp(uRamp[6], uRamp[7], white) * v;
    sum += lerp(uRamp[6] * 0.80, uRamp[7], bright) * spiral;
    sum += lerp(uRamp[4], uRamp[7], step(0.55, h1)) * bead;
    return float4(sum, 1.0);
}

technique Glass
{
    pass P0
    {
        PixelShader = compile ps_3_0 GlassPS();
    }
}

technique Light
{
    pass P0
    {
        PixelShader = compile ps_3_0 LightPS();
    }
}
