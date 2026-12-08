// RuinsWard.fx - Cogpunk 0.28.0: the Fundamental Ruins' entrance wards (user: "make so the fundamental ruins are a hard
// mode intended place now, add a shader light (cool repel effect) forcefield that blocks the entrances until a hardmode boss
// is killed"). Drawn additively over a quad round an entrance (Content/Secrets/FundamentalRuinsWards.cs), its texture
// coordinates running 0..1 across it; the ward's plane (the ruins' boundary) is the quad's vertical middle, the opening
// uHalfOpen px above and below its centre. A curtain of the stones' aether light: a bright core four px wide on the plane, a
// banded glow to either side, a lattice of rune diamonds rising through it, sparks running up the core, an emitter node at
// each end; a touch (uRipple: where, relative to the centre, and 1 -> 0 as it fades) sends a ring out and lights the curtain
// round it; uFade (1 standing, 0 gone) breaks it into flickering shards as it falls. Every sample on the 2 px grid, every
// value banded in eighths, no smooth ramps; uCalm (Reduce flashing) stills the shimmer and the flicker. Branch-free (FNA's
// MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Compile: fxc /T fx_2_0 /Op /Gfa /Fo Assets/Effects/RuinsWard.fxc art/effects/RuinsWard.fx

sampler uImage0 : register(s0);
float uTime;
float2 uQuad;              // px: the quad's width and height
float uHalfOpen;           // px: half the opening's height
float4 uRipple;            // xy: the touch, px from the quad's centre; z: 1 -> 0 as it fades
float uFade;               // 1: standing; 0: gone
float uCalm;               // 1: reduced flashing

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233))) * 43758.5453);
}

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = (coords - 0.5) * uQuad;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float ax = abs(p.x);
    float ends = uHalfOpen - abs(p.y);
    float inside = saturate(ends / 8.0 + 1.0);                       // 1 over the opening, gone 8 px past its ends

    float core = step(ax, 2.5);
    float glow = saturate(1.0 - ax / 22.0);
    glow = glow * glow * 0.5;

    float rise = p.y + uTime * 16.0;
    float d1 = abs(frac((rise + p.x * 0.6) / 12.0) - 0.5);
    float d2 = abs(frac((rise - p.x * 0.6) / 12.0) - 0.5);
    float lattice = max(step(d1, 0.07), step(d2, 0.07)) * saturate(1.0 - ax / 14.0);

    float sparkCell = Hash(float2(floor((p.y + uTime * 70.0) / 10.0), floor(p.x / 4.0)));
    float spark = step(0.92, sparkCell) * step(ax, 5.0);

    float nodeR = length(float2(p.x, abs(p.y) - uHalfOpen));
    float node = step(nodeR, 4.5) * 0.9 + step(nodeR, 8.5) * (0.25 + 0.15 * sin(uTime * 5.0) * (1.0 - uCalm));

    float shimmer = 0.82 + 0.18 * sin(uTime * 4.0 + p.y * 0.15) * (1.0 - uCalm);

    float rd = length(p - uRipple.xy);
    float ringR = (1.0 - uRipple.z) * 44.0;
    float ring = step(abs(rd - ringR), 2.0) * uRipple.z * saturate(1.0 - ax / 26.0);
    float flash = uRipple.z * saturate(1.0 - rd / 26.0) * 0.5;

    float v = (core * 0.9 + glow + lattice * 0.45 + spark * 0.7) * shimmer * inside + node + ring * 0.9 + flash * inside;

    // falling: shards of 6 px drop out as uFade goes, flickering as they go
    float shard = Hash(floor(p / 6.0) + 3.7);
    float keep = step(shard, uFade);
    float flicker = lerp(1.0, step(0.5, frac(uTime * 12.0 + shard * 3.0)), (1.0 - uFade) * (1.0 - uCalm));
    v *= keep * flicker;

    v = floor(saturate(v) * 8.0 + 0.5) / 8.0;
    float3 deep = float3(0.27, 0.23, 0.58);
    float3 film = float3(0.55, 0.90, 1.00);
    float3 col = lerp(deep, tint.rgb, saturate(v * 1.4));
    col = lerp(col, film, saturate(ring + flash) * 0.6);
    col = lerp(col, float3(1.0, 1.0, 1.0), core * step(0.75, v) * 0.35);
    return float4(col * v, tint.a);
}

technique Technique1
{
    pass RuinsWardPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
