// MindArc.fx - Cogpunk 0.88.0: lightning from one place to another, for the Lethal Learning Mechanism's net, gates, tentacles and everything of his that is live (user: "improve electrical grid effects (so it
// looks cooler)", "sends a electric current that goes through the tentacles", "Improve effects"). Content/Bosses/LethalLearningMechanism/MindFx.cs draws it, added, over a quad that holds the line:
//   uQuad   px: the quad; uFrom, uTo  px in it: the two ends
//   uTime   seconds; uSeed  another number, another bolt
//   uSway   px: how far the strands stray from the line; uWide  px: half a strand's white heart; uGlow  px: how far its light reaches
//   uStrands  1..3 of them; uForks  0..1: how much of the forks
//   uFront  0..1: how much of the line it has come along; uTail  0..1: how much of it is still lit behind the front (1: all)
//   uPower  0..: how bright; uHue, uCore  the light round it and its heart; uCalm  1: reduced flashing
// A strand is a line of straight bits between hashed points, new ones some twenty times a second, each strand at a moment of its own: it jumps as lightning does and never swims.
// Whole 2 px steps, light in bands. Branch-free. s1: Assets/Effects/PlasmaNoise.png (its green veins crawl through the glow).
// Compile: python -P tools/compile_fx.py art/effects/MindArc.fx Assets/Effects/MindArc.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float2 uQuad;
float2 uFrom;
float2 uTo;
float uTime;
float uSeed;
float uSway;
float uWide;
float uGlow;
float uStrands;
float uForks;
float uFront;
float uTail;
float uPower;
float uCalm;
float3 uHue;
float3 uCore;

float Hash(float n)
{
    return frac(sin(n * 127.1 + 3.7) * 43758.5453);
}

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

// straight bits between hashed points, -1..1
float Jag(float s, float id)
{
    float i = floor(s), f = s - i;
    return lerp(Hash(i * 1.37 + id), Hash((i + 1.0) * 1.37 + id), f) * 2.0 - 1.0;
}

// how far a strand is off the line at a place on it (px)
float Off(float along, float len, float id, float loose)
{
    float held = saturate(along / 30.0) * saturate((len - along) / 30.0);
    return (Jag(along / 46.0, id) * 0.62 + Jag(along / 17.0, id + 31.0) * 0.27 + Jag(along / 7.0, id + 77.0) * 0.11) * uSway * loose * held;
}

float4 ArcPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 way = uTo - uFrom;
    float len = max(2.0, length(way));
    way /= len;
    float2 rel = p - uFrom;
    float along = dot(rel, way), side = rel.x * -way.y + rel.y * way.x;
    float beyond = max(0.0, -along) + max(0.0, along - len);         // past either end only its light reaches, round the end
    along = clamp(along, 0.0, len);
    float at = along / len, on0 = step(beyond, 1.5);

    float rate = lerp(21.0, 7.0, uCalm);
    float white = 0.0, light = 0.0;
    for (int k = 0; k < 3; k++)
    {
        float on = step(k + 0.5, uStrands);
        float beat = floor(uTime * rate + k * 0.37 + Hash(uSeed + k) * 3.0);
        float id = uSeed * 13.0 + k * 171.0 + beat * 7.31;
        float loose = 0.75 + 0.5 * Hash(id + 5.0);
        float here = Off(along, len, id, loose), next = Off(along + 2.0, len, id, loose);
        float slope = (next - here) * 0.5;
        float d = abs(side - here) / sqrt(1.0 + slope * slope);
        float weight = (k == 0 ? 1.0 : 0.72) * on;
        white = max(white, step(d, uWide * weight + 0.6) * weight * on0);
        d = length(float2(d, beyond));
        light += (exp(-d / max(1.0, uGlow * 0.30)) * 0.80 + exp(-d / max(1.0, uGlow)) * 0.40) * weight;

        // a fork off it: it leaves the strand somewhere and runs wide
        float root = len * (0.12 + 0.66 * Hash(id + 11.0)), run = 46.0 + 70.0 * Hash(id + 23.0);
        float g = (along - root) / run, lean = (Hash(id + 41.0) > 0.5 ? 1.0 : -1.0) * (0.45 + 0.7 * Hash(id + 53.0));
        float2 off = float2(side - Off(root, len, id, loose) - (along - root) * lean - Jag(along / 9.0, id + 97.0) * 5.0, 0.0);
        float df = abs(off.x) / sqrt(1.0 + lean * lean);
        float born = step(0.0, g) * step(g, 1.0) * uForks * on * on0;
        white = max(white, step(df, max(1.3, uWide * 0.6)) * born * saturate(1.5 - 1.5 * g) * 0.85);
        light += exp(-df / max(1.0, uGlow * 0.26)) * (1.0 - g) * born * 0.55;
    }

    // only as far as it has come, and with a bright head while it runs
    float lit = smoothstep(uFront + 0.004, uFront - 0.004, at) * smoothstep(uFront - uTail - 0.10, uFront - uTail + 0.02, at);
    lit = lerp(lit, 1.0, step(1.0, uTail) * step(1.0, uFront));
    float running = 1.0 - step(0.999, uFront);
    float head = exp(-length(rel - way * uFront * len) / 9.0) * running * 1.6;
    float ends = exp(-length(rel) / 12.0) + exp(-length(p - uTo) / 12.0) * step(0.98, uFront);

    float vein = tex2D(uNoise, float2(along * 0.0060 + uSeed * 0.31, side * 0.011 + uTime * 0.9)).g;
    float flick = lerp(0.80 + 0.35 * Hash(floor(uTime * 24.0) + uSeed), 1.0, uCalm);
    float v = (light * (0.72 + 0.65 * vein) * flick + ends * 0.35) * lit + head;
    v = floor(v * uPower * 14.0 + 0.5 + Bayer(p * 0.5)) / 14.0;
    float w = saturate(white * lit + step(0.95, head)) * min(1.0, uPower * 1.4);
    float edge = saturate(min(min(p.x, uQuad.x - p.x), min(p.y, uQuad.y - p.y)) / 10.0);
    float3 col = uHue * v * 0.62 + uHue * uHue * v * v * 0.16;
    col = lerp(col, uCore, w);
    return float4(saturate(col) * edge, 1.0);
}

technique Arc { pass P0 { PixelShader = compile ps_3_0 ArcPS(); } }
