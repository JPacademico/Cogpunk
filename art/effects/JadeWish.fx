// JadeWish.fx - Cogpunk 0.19.0: the light of Make a Wish (ps_3_0; user: "throws a platinum coin in the pond, which transforms
// the coin into The jade coin artifact (add cool tranform animation using dinamic shadder light)"). Drawn additively over a
// square quad round the coin (Content/Coghaven/MakeAWish.cs, WishTransform), its texture coordinates running 0..1 across it,
// tinted by the vertex colour (the palette's Emerald 4; Ivory 4 when the pond gives the coin back). Made of:
//  - a core that swells with uGlow, three bands and a faint halo (its rim dithered on the 2 px grid), the innermost the pale
//    uCore (Emerald 6), breathing;
//  - eight rays turning slowly, long and short in turn, growing with uRays, tapering to their tips;
//  - ripples running out along the water's top (uSurface px under the coin) and the core's reflection under it, mirrored
//    like the mod's water reflection, wavering and broken into rows like the water's shimmer;
//  - the flash (uFlash 1 -> 0): a bright disc opening out from under the coin (40 px across) and a ring running ahead of it
//    to the quad's edge.
// Every sample on the 2 px grid, every value banded in eighths (no smooth ramps); uCalm (Reduce flashing) stills the
// breathing, the wavering and most of the ripples' run.
// 0.19.1 (user: "the jade coin transforming animation is rendering a blank white square instead of the propper effects"):
// rewritten without flow control (no early returns, no out parameters, every choice a select) and compiled with /Op /Gfa (no
// preshader): the 0.19.0 build kept real if_ branches and moved the uniform-only maths into an fx_2_0 preshader, which FNA's
// MojoShader only partly runs, and in game the quad came out as one flat square. The maths, and so the look, are unchanged.
// Compile: fxc /T fx_2_0 /Op /Gfa /Fo Assets/Effects/JadeWish.fxc art/effects/JadeWish.fx

sampler uImage0 : register(s0);
float uTime;
float uQuad;               // px: the quad's side
float uGlow;               // 0..1: the core's strength and size
float uRays;               // 0..1: the rays' length
float uFlash;              // 0..1: the flash, fading
float uSurface;            // px: the water's top under the coin (negative: over it)
float uCalm;               // 1: reduced flashing
float3 uCore;              // the core's pale colour

static const float TwoPi = 6.2831853;

// 1 on every other 2 px cell (p on the grid: odd numbers), 0 on the rest.
float Checker(float2 p)
{
    return 1.0 - abs(fmod(floor(p.x / 2.0) + floor(p.y / 2.0), 2.0));
}

// The core at p (px from the coin): x its glow, y 1 in the innermost (pale) band.
float2 Core(float2 p)
{
    float radius = (5.0 + 19.0 * uGlow) * (1.0 + 0.06 * sin(uTime * 5.0) * (1.0 - uCalm));
    float t = length(p) / radius;
    float strength = 0.4 + 0.6 * uGlow;
    float g = t < 1.6 ? 0.12 * uGlow * (t < 1.35 ? 1.0 : Checker(p)) : 0.0;   // the halo, its rim dithered
    g = t < 1.0 ? 0.32 * strength : g;
    g = t < 0.7 ? 0.6 * strength : g;
    g = t < 0.4 ? 0.95 : g;
    return float2(g, t < 0.4 ? 1.0 : 0.0);
}

// Eight rays turning slowly, long and short in turn, tapering to their tips.
float Rays(float2 p, float r)
{
    float s = atan2(p.y, p.x) / TwoPi * 8.0 + uTime * 0.15 * (1.0 - 0.5 * uCalm);
    float ray = floor(s + 0.5);
    float off = (s - ray) * TwoPi / 8.0;                      // radians off the nearest ray
    float len = (fmod(abs(ray), 2.0) < 1.0 ? 1.0 : 0.6) * (8.0 + 66.0 * uRays);
    float from = 6.0 + 6.0 * uGlow;
    float half = lerp(2.6, 0.6, saturate(r / len));
    float k = (r - from) / max(len - from, 1.0);
    float g = (k < 0.35 ? 0.7 : (k < 0.7 ? 0.42 : 0.2)) * min(1.0, 0.3 + uRays);
    float inside = (uRays > 0.0 ? 1.0 : 0.0) * (r >= from ? 1.0 : 0.0) * (r <= len ? 1.0 : 0.0)
        * (abs(r * sin(off)) <= half ? 1.0 : 0.0);
    return g * inside;
}

// Ripples running out along the water's top, from under the coin.
float Ripples(float2 p)
{
    float depth = p.y - uSurface;
    float reach = uQuad * 0.5 - 8.0;
    float x = abs(p.x);
    float strength = 0.45 * (0.3 + 0.7 * uGlow);
    float speed = uTime * 0.45 * (1.0 - 0.6 * uCalm);
    float run0 = frac(speed), run1 = frac(speed + 1.0 / 3.0), run2 = frac(speed + 2.0 / 3.0);
    float g = abs(x - run0 * reach) < 5.0 ? strength * (1.0 - run0) : 0.0;
    g = max(g, abs(x - run1 * reach) < 5.0 ? strength * (1.0 - run1) : 0.0);
    g = max(g, abs(x - run2 * reach) < 5.0 ? strength * (1.0 - run2) : 0.0);
    return (depth >= 0.0 ? 1.0 : 0.0) * (depth <= 3.0 ? 1.0 : 0.0) * g;
}

// The core mirrored under the water's top, wavering, every other 2 px row dimmer.
float Reflection(float2 p)
{
    float depth = p.y - uSurface;
    float waver = sin(depth * 0.5 + uTime * 3.0) * 2.0 * (1.0 - uCalm);
    float g = Core(float2(p.x + waver, depth - uSurface)).x * 0.35;
    g *= fmod(floor(abs(depth) / 2.0), 2.0) >= 1.0 ? 0.5 : 1.0;
    return (depth > 1.0 ? 1.0 : 0.0) * (uSurface >= 2.0 ? 1.0 : 0.0) * g;
}

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor((coords - 0.5) * uQuad / 2.0) * 2.0 + 1.0;
    float r = length(p);
    float2 core = Core(p);
    float glow = max(max(core.x, Rays(p, r)), max(Ripples(p), Reflection(p)));
    // the flash: a ring running out, and a disc opening under the coin that fades faster, its rim dithered
    float ring = (1.0 - uFlash) * (uQuad * 0.5 - 4.0);
    glow = max(glow, abs(r - ring) < 3.0 ? 0.9 * uFlash : 0.0);
    float disc = 20.0 + 48.0 * (1.0 - uFlash);
    float inDisc = r < disc - 4.0 ? 1.0 : (r < disc ? Checker(p) : 0.0);
    glow = max(glow, inDisc * 0.9 * uFlash * uFlash);
    float pale = max(core.y, inDisc * (uFlash >= 0.5 ? 1.0 : 0.0));
    glow = floor(saturate(glow) * 8.0 + 0.5) / 8.0;           // banded in eighths; 0 adds nothing
    return float4(lerp(tint.rgb, uCore, pale) * glow, tint.a);
}

technique Technique1
{
    pass JadeWishPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
