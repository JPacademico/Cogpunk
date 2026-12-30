// FelGate.fx - Cogpunk 0.98.0: the seal in the Hellish Data Center's gate (user, 2026-12-30: "should only be available after golem is defeated (build cool ifernal barrier effect)"). Drawn over the gate's
// opening and a little out to both sides of it (Content/HellDataCenter/Gate/FelGate.cs), its texture coordinates running 0..1 across the quad; its colours come out multiplied by their alpha.
// A sheet of fire that climbs from the nozzles under it and hangs from those over it: ember red where it licks out, fel green within. In its middle the cult's seal burns in lines: a cogged ring that
// turns, runes between it and an inner ring that turn back, two squares through each other, and a slit eye that looks at whoever stands before it (uLook: -1..1, up to down).
// A touch (uRipple: where, px from the quad's middle, and 1 -> 0 as it fades) throws a ring of light through it. uFade (1 standing, 0 gone): the seal cracks into pieces, the fire sinks from the top down.
// uCalm (Reduce flashing) stills the flicker. s1: Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every sample on the 2 px grid, every value in bands. Branch-free (FNA's
// MojoShader mistranslates real branches next to a preshader).
// Compile: python -P tools/compile_fx.py art/effects/FelGate.fx Assets/Effects/FelGate.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;
float2 uQuad;              // px: the quad's width and height
float2 uHalf;              // px: half the opening
float4 uRipple;            // xy: the touch; z: 1 -> 0
float uFade;
float uCalm;
float uLook;

static const float TAU = 6.2831853;

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233))) * 43758.5453);
}

// the edge of a square round the middle, `size` px from it, turned by `turn`
float Square(float2 p, float size, float turn)
{
    float s = sin(turn), c = cos(turn);
    float2 q = abs(float2(p.x * c - p.y * s, p.x * s + p.y * c));
    return step(abs(max(q.x, q.y) - size), 1.35);
}

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = (coords - 0.5) * uQuad;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float t = uTime * lerp(1.0, 0.45, uCalm);
    float ax = abs(p.x), end = uHalf.y - abs(p.y);

    // the fire: two layers of noise that climb at their own speeds, the second bending the first
    float bend = tex2D(uNoise, float2(p.x * 0.0021 + t * 0.011, p.y * 0.0017 + t * 0.10)).r - 0.5;
    float slow = tex2D(uNoise, float2(p.x * 0.0031 + bend * 0.10, p.y * 0.0013 + t * 0.17)).r;
    float fast = tex2D(uNoise, float2(p.x * 0.0046 - bend * 0.14 + 0.37, p.y * 0.0021 + t * 0.33)).r;
    float vein = tex2D(uNoise, float2(p.x * 0.0036 + bend * 0.12, p.y * 0.0018 + t * 0.24)).g;
    float n = slow * 0.62 + fast * 0.38;
    float body = 1.0 - pow(saturate(ax / (uHalf.x + 15.0)), 2.2) * 1.05;
    float jaws = saturate(1.0 - end / 40.0);
    float v = body * 0.70 + (n - 0.5) * 1.05 + (vein - 0.42) * 0.42 + jaws * jaws * 0.15;

    // the seal
    float r = length(p), a = atan2(p.y, p.x) / TAU + 0.5;
    float inside = step(r, 50.0);
    float cog = step(abs(r - 41.0), 1.6) + step(abs(r - 45.5), 3.6) * step(abs(frac(a * 12.0 + t * 0.10) - 0.5), 0.23);
    float inner = step(abs(r - 28.0), 1.3);
    float turn = frac(a - t * 0.022) * 30.0;
    float rune = step(abs(r - 34.5), 2.6) * step(0.30, Hash(float2(floor(turn), 3.0))) * step(0.42, frac(turn));
    float stars = max(Square(p, 18.5, t * 0.35), Square(p, 18.5, 0.785 - t * 0.35)) * step(r, 28.5);
    float2 e = float2(p.x, p.y - uLook * 3.0);
    float lid = abs(e.y) - 8.0 * (1.0 - pow(saturate(ax / 15.0), 1.6));
    float eye = step(lid, 0.0) * step(ax, 15.0);
    float slit = step(ax, 3.2 * (1.0 - pow(saturate(abs(e.y) / 8.0), 2.0)) + 0.2) * eye;
    float lines = saturate(cog + inner + rune + stars * (1.0 - step(lid, 3.0)));

    // falling: the seal goes in pieces of 6 px, the fire burns down
    float piece = step(Hash(floor(p / 6.0) + 7.1), uFade * 1.3 - 0.15);
    lines *= piece;
    eye *= piece;
    slit *= piece;
    float gone = 1.0 - uFade;
    v -= saturate(gone * 1.55 - (p.y / uHalf.y * 0.5 + 0.5) * 0.95) * 1.7 + gone * 0.22;

    // the touch
    float rd = length(p - uRipple.xy);
    float ring = step(abs(rd - (1.0 - uRipple.z) * 120.0), 5.0) * uRipple.z;
    float flash = uRipple.z * saturate(1.0 - rd / 70.0);
    v += ring * 0.55 + flash * 0.45;

    // behind the seal the fire is a dark red glow, so its lines can be read
    float shade = inside * piece * (1.0 - step(r, 50.0) * step(49.0, r));
    v = lerp(v, v * 0.26 + 0.09, shade);

    v = floor(saturate(v) * 16.0 + 0.5) / 16.0;
    float4 fire = float4(0.0, 0.0, 0.0, 0.0);
    fire = lerp(fire, float4(0.173, 0.047, 0.071, 0.62), step(0.15, v));
    fire = lerp(fire, float4(0.302, 0.078, 0.039, 0.80), step(0.23, v));
    fire = lerp(fire, float4(0.639, 0.188, 0.102, 0.90), step(0.33, v));
    fire = lerp(fire, float4(0.925, 0.443, 0.157, 0.94), step(0.45, v));
    fire = lerp(fire, float4(1.000, 0.780, 0.353, 0.95), step(0.58, v));
    fire = lerp(fire, float4(0.243, 0.839, 0.008, 0.95), step(0.64, v));
    fire = lerp(fire, float4(0.463, 0.894, 0.000, 0.96), step(0.76, v));
    fire = lerp(fire, float4(0.698, 0.941, 0.000, 0.97), step(0.87, v));
    fire = lerp(fire, float4(0.965, 0.980, 0.630, 0.98), step(0.98, v));

    float beat = lerp(0.86 + 0.14 * sin(t * 5.0), 1.0, uCalm);
    float4 burn = float4(lerp(float3(0.463, 0.894, 0.0), float3(0.964, 0.980, 0.630), step(0.5, stars + eye)) * beat, 1.0);
    fire = lerp(fire, burn, lines);
    float4 iris = lerp(float4(0.925, 0.443, 0.157, 1.0), float4(1.0, 0.780, 0.353, 1.0), step(length(e), 7.0));
    fire = lerp(fire, iris, eye);
    fire = lerp(fire, float4(0.03, 0.01, 0.02, 1.0), slit);

    float open = step(0.0, end);
    return float4(fire.rgb * fire.a, fire.a) * open * tint.a;
}

technique Technique1
{
    pass FelGatePass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
