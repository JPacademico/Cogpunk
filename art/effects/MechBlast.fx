// MechBlast.fx - Cogpunk 0.65.0: the Mechactus Core's explosions, its cactus missile's and Self Destruction's (user: "it ejects
// the player and explodes dealing 500 damage on a 20 block area (ensure good effects)"). Content/Bosses/Mechactus/Form/MechBlast.cs
// draws it over a square of uQuad px round the blast, twice:
//   MechCloud (alpha blend): the fire, built, not drawn (the pixel-art skill's rule): the quad is split in cells that ride out with
//     the blast, each holding one ball of fire (its own place and size), their space bent by noise so they billow. White-hot, then
//     lemon gold, lime and cactus green; the hearts of the balls cool first and burn through, so the fireball opens into a web of
//     glowing cracks that thins and goes out: the fight shows through it in under half a second. Every pixel is opaque or empty,
//     never see-through.
//   MechLight (added): the first flash with its rays, the shock ring racing to the blast's true edge (what it hits), and embers.
// The cells grow in number with the blast's radius. Every sample on the 2 px grid, every value banded; branch-free (FNA's
// MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Colours from art/palettes/cogpunk.gpl (Fel, Gilt, Cactus).
// Compile: python -P tools/compile_fx.py art/effects/MechBlast.fx Assets/Effects/MechBlast.fxc --op --gfa

sampler uImage0 : register(s0);
float uProgress;           // 0 -> 1: the blast's life
float uRadius;             // px: how far it hits
float uQuad;               // px: the square's side, the blast in its middle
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
    return lerp(lerp(Hash(i), Hash(i + float2(1.0, 0.0)), u.x), lerp(Hash(i + float2(0.0, 1.0)), Hash(i + float2(1.0, 1.0)), u.x), u.y);
}

// How far the fire reaches at p (0..1 of its radius): out fast, then drifting.
float Reach(float p)
{
    return 1.0 - exp(-p * 9.0) * 0.96;
}

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

float4 CloudPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uProgress;
    float cells = 2.1 + uRadius / 105.0;                             // balls from the middle to the rim
    float size = Reach(t) * uRadius / cells;                         // px: a cell now
    float2 mid = float2(uSeed, uSeed * 0.37);
    c.y += uRadius * 0.10 * t * t;                                   // the heat lifts it
    float sn = sin(uSeed * 2.4), cs = cos(uSeed * 2.4);              // the grid of cells is turned at random
    float2 q = float2(c.x * cs - c.y * sn, c.x * sn + c.y * cs) / size + mid;
    // the balls boil: their space is bent by two rolls of noise, a wide one and a small one, so none is a circle
    float2 roll = float2(Noise(q * 1.7 + float2(3.1, -t * 2.2)), Noise(q * 1.7 + float2(19.7, 7.3 - t * 2.2)));
    float2 curl = float2(Noise(q * 4.6 + float2(41.0, -t * 3.4)), Noise(q * 4.6 + float2(11.0, 23.0 - t * 3.4)));
    q += (roll - 0.5) * 0.66 + (curl - 0.5) * 0.24;
    float2 home = floor(q);

    float best = -9.0;                                               // the winning ball's height over this pixel (in cells)
    float next = -9.0;                                               // and the runner-up's: they meet in the crack between the two
    float rim = -9.0;                                                // how deep inside the fire's own edge (in cells)
    float who = 0.0;
    float far = 0.0;
    [unroll] for (int j = -1; j <= 1; j++)
    {
        [unroll] for (int i = -1; i <= 1; i++)
        {
            float2 id = home + float2(i, j);
            float h1 = Hash(id);
            float h2 = Hash(id + 31.7);
            float h3 = Hash(id + 77.1);
            float2 at = id + 0.5 + (float2(h1, h2) - 0.5) * 0.62;
            float away = length(at - mid) / cells;                   // 0 the middle, 1 the blast's edge
            float r = min(0.72 + 0.36 * h3, (0.97 - away) * cells * 1.15) * saturate(t / 0.04 + 0.3);   // small ones at the rim
            float dist = length(q - at);
            float height = r - dist;
            float win = step(best, height);
            next = lerp(max(next, height), best, win);
            best = max(best, height);
            who = lerp(who, h2, win);
            far = lerp(far, away, win);
            rim = max(rim, height);
        }
    }

    // a ball's heart cools faster than the crack round it: at first the hearts are the hottest, later only the cracks still burn
    float deep = saturate(min((best - next) * 0.95, rim * 1.6) / 0.40);
    float cool = saturate(t * 1.18 + (who - 0.5) * 0.20 + (far - 0.45) * 0.14 + (roll.y - 0.5) * 0.16);
    float heart = 1.26 - cool * 2.30;
    float patches = Noise(q * 0.62 + float2(uSeed * 1.7, 5.0)) - 0.5; // the web goes out in patches, not all at once
    float crack = 0.62 + 0.10 * saturate(cool * 3.0) - 0.86 * saturate(cool - 0.24) + patches * 1.15 * saturate(cool * 1.8 - 0.7)
        - 1.1 * saturate((t - 0.66) * 2.9);
    float jitter = Bayer(floor(p / 2.0));
    float heat = lerp(crack, heart, deep) + jitter * 0.045 + (curl.x - 0.5) * 0.14 - 0.26 * step(rim * size, 2.0) * step(cool, 0.5);
    float3 fire = float3(0.102, 0.180, 0.078);                       // Cactus 0
    fire = lerp(fire, float3(0.118, 0.471, 0.157), step(0.07, heat)); // Fel 2
    fire = lerp(fire, float3(0.282, 0.800, 0.243), step(0.17, heat)); // Fel 4
    fire = lerp(fire, float3(0.549, 0.894, 0.345), step(0.30, heat)); // Fel 5
    fire = lerp(fire, float3(0.769, 0.965, 0.188), step(0.42, heat)); // Fel 6
    fire = lerp(fire, float3(0.953, 0.780, 0.275), step(0.53, heat)); // gold
    fire = lerp(fire, float3(0.980, 0.878, 0.420), step(0.63, heat)); // lemon
    fire = lerp(fire, float3(1.000, 0.949, 0.690), step(0.74, heat)); // pale lemon
    fire = lerp(fire, float3(1.000, 0.992, 0.910), step(0.92, heat)); // white hot
    float a = step(0.0, rim) * step(0.03 + 0.05 * saturate(t * 2.0 - 0.6), heat);
    return float4(fire * a, a);
}

float4 LightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uProgress;
    float calm = 1.0 - uCalm * 0.65;
    float d = length(c);
    float n = d / uRadius;
    float turn = atan2(c.y, c.x) / 6.2831853 + 0.5;

    // the first flash: a core and long thin rays, gone in a tenth of its life
    float flash = saturate(1.0 - t / 0.13);
    float core = saturate(1.0 - n / (0.30 + 0.55 * flash)) * flash * 1.5;
    float spoke = turn * 13.0 + Hash(float2(uSeed, 3.0));
    float sh = Hash(float2(fmod(floor(spoke), 13.0), uSeed + 5.0));
    float aside = abs(frac(spoke) - 0.5) * 6.2831853 / 13.0 * d;     // px off the ray's middle line
    float tip = 0.55 + 0.50 * sh;                                    // each its own length, tapering to its tip
    float rays = step(aside, uRadius * 0.055 * saturate(1.0 - n / tip)) * flash;

    // the shock ring: out to the very edge of what the blast hits, thinning, breaking up as it fades
    float rt = saturate(t / 0.34);
    float at = uRadius * (1.0 - (1.0 - rt) * (1.0 - rt) * (1.0 - rt));
    float thick = 3.0 + uRadius * 0.05 * (1.0 - rt);
    float broken = step(rt * rt * 0.8, Hash(float2(floor(turn * 96.0), floor(uSeed * 7.0))));
    float ring = step(abs(d - at + thick), thick) * (1.0 - rt * 0.75) * broken * step(t, 0.36);

    // embers: one to a sector, thrown out and slowing, each going out in its turn
    float count = floor(clamp(uRadius / 4.5, 22.0, 64.0));
    float sector = floor(turn * count);
    float h = Hash(float2(sector, uSeed));
    float h2 = Hash(float2(sector, uSeed + 9.0));
    float h3 = Hash(float2(sector, uSeed + 23.0));
    float out1 = uRadius * (0.30 + 0.75 * h) * (1.0 - exp(-t * (3.0 + 3.0 * h2)));
    float arc = (frac(turn * count) - 0.5 + (h3 - 0.5) * 0.5) * 6.2831853 / count * d;
    float len = 3.0 + 14.0 * saturate(1.0 - t * 2.2) * h2;
    float ember = step(abs(arc), 2.0) * step(abs(d - out1), len) * step(0.35, h2) * step(t, 0.35 + 0.65 * h3);

    float v = floor(saturate(core + rays * 0.8 + ring * 0.9) * calm * 5.0 + 0.5) / 5.0;
    float3 col = lerp(float3(0.643, 0.925, 0.376), float3(1.000, 0.984, 0.827), saturate(core + ring * 0.5));
    float3 sum = col * v + lerp(float3(0.980, 0.878, 0.420), float3(0.643, 0.925, 0.376), step(0.5, h)) * ember * 0.9;
    return float4(sum, 1.0);
}

technique MechCloud
{
    pass P0
    {
        PixelShader = compile ps_3_0 CloudPS();
    }
}

technique MechLight
{
    pass P0
    {
        PixelShader = compile ps_3_0 LightPS();
    }
}
