// PrismBeams.fx - Cogpunk 0.82.0: the Fungimancer's lasers (user: "now improve fungimancer lasers mushroons and explosion visuals"). White light and what a prism makes
// of it. Content/Bosses/Fungimancer/PrismArt.cs draws it:
//   Ray / RayLight    his idle laser: a quad along the line. Eight strands of the spectrum stand apart from it and close in on it (uClose); where they meet they are
//                     white, and burn (uOpen); then they part again and go out (uGone).
//   Comb / CombLight  the prism's volleys: one quad over the screen, every beam from the same sum the hits are worked out with (PrismVolley.Geometry). The warning is as
//                     wide as the beam will be: it fills from its middle to its edges, arrows running the way the light will come.
//   Halo (added)      behind the rainbow mushroom he holds up: rays that turn, and rings drawn into it, the more the longer he feeds it.
// Each pair is the thing itself (alpha blend) and its light on the air (added). s1 is Assets/Effects/PlasmaNoise.png (red soft, green veins, blue grain), wrapped. Every
// sample on the screen's 2 px grid, every value in bands. Branch-free (FNA's MojoShader mistranslates real branches next to a preshader: the 0.19.1 JadeWish bug).
// Colours: uColors, the fight's rainbow (Spectrum.Colors, art/palettes/cogpunk.gpl).
// Compile: python -P tools/compile_fx.py art/effects/PrismBeams.fx Assets/Effects/PrismBeams.fxc --op --gfa

sampler uImage0 : register(s0);
sampler uNoise : register(s1);
float uTime;               // seconds
float uSeed;
float2 uQuad;              // px: the quad (Ray: along the line, across it)
float uFrom;               // Ray: how far down the line the quad begins (px), so what runs along it stays put as the view moves
float2 uAt;                // Ray: where the quad's end of the line is, on the screen. Comb: the comb's middle, px from the quad's corner
float2 uCorner;            // Comb: the quad's corner on the screen
float2 uDir;               // the way the light runs
float2 uNormal;            // Comb: across it
float uWide;               // px: a beam (its whole width)
float uClose;              // the warning: 0 begun .. 1 it burns next
float uOpen;               // 0 not yet .. 1 burning (over 1 as it bursts open)
float uGone;               // 0 .. 1: burnt out
float uPeriod;             // Comb: a beam and a safe lane
float uOffset;             // Comb: where it starts across
float2 uSpan;              // Comb: along the beams, the box's edge on their own side, and how far they have come from it
float2 uHalf;              // Comb: half the box
float uCalm;               // 1: reduced flashing
float3 uColors[8];

float Bayer(float2 cell)
{
    float bx = frac(cell.x * 0.5) * 2.0;
    float by = frac(cell.y * 0.5) * 2.0;
    return (2.0 * bx + 3.0 * by - 4.0 * bx * by) / 4.0 - 0.375;
}

// the colour at i on the wheel of eight (a step, no blend between two)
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

// a colour as hot as v: its own dark, itself, two paler ones, white
float3 Heat(float3 c, float v)
{
    float3 o = c * float3(0.46, 0.40, 0.56);
    o = lerp(o, c * float3(0.78, 0.74, 0.84), step(0.12, v));
    o = lerp(o, c, step(0.28, v));
    o = lerp(o, lerp(c, float3(1.0, 1.0, 1.0), 0.40), step(0.50, v));
    o = lerp(o, lerp(c, float3(1.0, 1.0, 1.0), 0.74), step(0.70, v));
    o = lerp(o, float3(1.0, 1.0, 1.0), step(0.88, v));
    return o;
}

float Hash(float v)
{
    return frac(sin(v * 91.3458 + uSeed * 17.31) * 47453.5453);
}

// --- his idle laser ---

// along the line and across it, of the middle of the 2 px cell this pixel is in; and the cell
float4 OnLine(float2 coords)
{
    float2 side = float2(-uDir.y, uDir.x);
    float2 p = uAt + uDir * coords.x * uQuad.x + side * (coords.y - 0.5) * uQuad.y;
    p = floor(p * 0.5) * 2.0 + 1.0;
    return float4(dot(p - uAt, uDir) + uFrom, dot(p - uAt, side), p * 0.5);
}

float4 RayPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float4 q = OnLine(coords);
    float a = q.x, s = q.y, t = uTime;
    float grid = Bayer(q.zw);

    // burning: eight strands side by side, white where they lie thickest, light racing down each at its own speed
    float half0 = max(0.5, uWide * 0.5 * uOpen);
    float sway = (tex2D(uNoise, float2(a * 0.0019 - t * 2.6, uSeed)).r - 0.5) * 6.0;
    float rag = (tex2D(uNoise, float2(a * 0.0110 - t * 5.0, 0.37 + step(0.0, s) * 0.31 + uSeed)).b - 0.5) * 3.2;
    float u = (s + sway * (1.0 - saturate(abs(s) / half0) * 0.6)) / half0;
    float strand = floor(clamp((u * 0.5 + 0.5) * 8.0, 0.0, 7.0));
    float run = tex2D(uNoise, float2(a * 0.0034 - t * (3.4 + 0.5 * strand), strand * 0.13 + uSeed)).r;
    float vein = tex2D(uNoise, float2(a * 0.0042 - t * 5.4, s * 0.012 + uSeed * 2.0)).g;
    float core = saturate(1.0 - abs(u));
    float heart0 = exp(-u * u * 24.0);
    float heat = 0.27 + core * 0.16 + heart0 * 0.70 + (run - 0.5) * 0.95 + vein * vein * 0.30 + grid * 0.05 + 0.40 * saturate((uOpen - 1.0) * 2.5);
    float body = step(abs(s), half0 + rag) * step(0.02, uOpen);
    float3 burn = Heat(Pick(strand), saturate(heat));

    // the warning, and what is left after it: the strands by themselves, each a line; on the way in they close on the line, on the way out they part and break up
    float near = uClose * uClose * (3.0 - 2.0 * uClose);
    float apart = lerp(lerp(50.0, 3.5, near), 3.5 + 16.0 * sqrt(uGone), step(0.001, uGone));
    float k = clamp(floor((s / apart * 0.5 + 0.5) * 7.0 + 0.5), 0.0, 7.0);
    float o = (k / 3.5 - 1.0) * apart;
    float rush = frac(a / 46.0 - t * (2.2 + 1.6 * uClose) + k * 0.37);
    float dash = step(rush, lerp(0.50 + 0.50 * near, 0.82 - uGone * 0.80, step(0.001, uGone)));
    float thin = step(abs(s - o), 1.2) * dash * step(uOpen, 0.02);
    float faint = lerp(0.40 + 0.50 * near, 0.80 * (1.0 - uGone), step(0.001, uGone));
    float3 lone = Pick(k);

    // the line itself, from the first moment on: where it will burn
    float mark = step(abs(s), 1.2) * step(frac(a / 22.0 - t * 3.2), 0.55 + uClose * 0.5) * step(uOpen, 0.02) * step(uGone, 0.001);
    float sure = 0.40 + 0.60 * uClose;

    float4 c = float4(lone * faint, faint) * thin;
    c = lerp(c, float4(1.0, 1.0, 1.0, 1.0) * sure, mark);
    c = lerp(c, float4(burn, 1.0), body);
    return c;
}

float4 RayLightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float4 q = OnLine(coords);
    float a = q.x, s = q.y, t = uTime;
    float half0 = uWide * 0.5 * uOpen;
    float quick = 1.0 - (1.0 - uCalm) * 0.14 * (0.5 + 0.5 * cos(t * 88.0));
    float past = max(0.0, abs(s) - half0);
    float on = step(0.02, uOpen);
    float air = (exp(-past / 7.0) * 0.62 + exp(-past / 24.0) * 0.30) * saturate(uOpen) * quick * lerp(0.22, 1.0, step(half0 - 4.0, abs(s)));
    // red on one side of it, violet on the other, as light parts
    float side = saturate(0.5 + s / (half0 * 3.0 + 14.0));
    float3 hue = lerp(lerp(float3(1.0, 0.36, 0.16), float3(0.66, 0.92, 0.34), saturate(side * 2.0)), float3(0.62, 0.36, 1.0), saturate(side * 2.0 - 1.0));
    // the warning's own breath: faint, growing on the line
    float hint = exp(-abs(s) / (5.0 + 9.0 * uClose)) * 0.34 * uClose * uClose * (1.0 - on) * step(uGone, 0.001) + exp(-abs(s) / 14.0) * 0.30 * (1.0 - uGone) * step(0.001, uGone);

    // glints: little stars that flash on it, one to a stretch of it, each in its turn
    float cell = floor(a / 84.0);
    float beat = floor(t * 9.0);
    float h = Hash(cell + beat * 7.0), h2 = Hash(cell * 3.0 + beat + 40.0);
    float2 g = abs(float2(a - (cell + 0.2 + 0.6 * h) * 84.0, s - (h2 - 0.5) * half0 * 2.4));
    float life = frac(t * 9.0), size = 13.0 * sin(life * 3.14159) * step(0.45, h2 * 0.6 + h * 0.4);
    float star = max(step(g.x + g.y * 7.0, size), step(g.y + g.x * 7.0, size)) * max(on, step(0.001, uGone) * (1.0 - uGone)) * step(1.0, size);

    float ends = saturate(coords.x * uQuad.x / 60.0) * saturate((1.0 - coords.x) * uQuad.x / 60.0) * saturate((1.0 - abs(coords.y - 0.5) * 2.0) * 5.0);
    float v = floor((air + hint) * 36.0 + 0.5 + Bayer(q.zw)) / 36.0;
    float3 c = lerp(hue, float3(1.0, 0.96, 1.0), saturate(air * 0.9 - 0.25)) * v + float3(1.0, 1.0, 1.0) * star;
    return float4(saturate(c) * ends, 1.0);
}

// --- the prism's volleys ---

struct Column
{
    float along;           // px from the box's edge on the light's own side
    float r;               // px from the beam's own first edge
    float k;               // which beam
    float mid;             // px from its middle line
    float inside;          // 1 in the box
    float2 cell;
};

Column InComb(float2 coords)
{
    Column c;
    float2 p = floor((uCorner + coords * uQuad) * 0.5) * 2.0 + 1.0;
    float2 rel = p - uCorner - uAt;
    c.inside = step(abs(rel.x), uHalf.x) * step(abs(rel.y), uHalf.y);
    c.along = dot(rel, uDir) - uSpan.x;
    float s = dot(rel, uNormal) - uOffset;
    c.k = floor(s / uPeriod);
    c.r = s - c.k * uPeriod;
    c.mid = c.r - uWide * 0.5;
    c.cell = p * 0.5;
    return c;
}

float4 CombPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    Column c = InComb(coords);
    float t = uTime, half0 = uWide * 0.5;
    float grid = Bayer(c.cell);
    // each beam its own hue, sliding through its neighbours down its length
    float wheel = c.k + c.along * 0.0026 - t * 0.55 + (tex2D(uNoise, float2(c.k * 0.21, c.along * 0.0007 - t * 0.2)).r - 0.5) * 1.6;
    float3 hue = Pick(floor(wheel + grid * 0.9 + 0.5));

    // the warning: as wide as the beam; it fills from the middle outwards, arrows run down it, its edges are drawn
    float full = half0 * (0.10 + 0.90 * uClose);
    float shaft = step(abs(c.mid), full) * step(abs(c.mid), half0);
    float arrow = frac((c.along + abs(c.mid) * 0.9 - t * 260.0) / 52.0);
    float head = step(0.80, arrow);
    float edge = step(half0 - 2.0, abs(c.mid)) * step(abs(c.mid), half0) * step(frac((c.along - t * 140.0) / 26.0), 0.42 + 0.58 * uClose);
    float dim = max(shaft * (0.13 + 0.11 * uClose + head * (0.14 + 0.14 * uClose)), edge * (0.34 + 0.46 * uClose)) * step(uOpen, 0.02) * step(uGone, 0.001);
    float4 warn = float4(lerp(hue, float3(1.0, 1.0, 1.0), 0.18 + 0.30 * edge) * dim, dim);

    // the beam: threads of light race down it round a white heart; its front blazes; going out it draws in to a hair and breaks
    float now = half0 * uOpen * (1.0 - uGone * 0.80);
    float rag = (tex2D(uNoise, float2(c.along * 0.0080 - t * 3.6, c.k * 0.37 + step(0.0, c.mid) * 0.5)).b - 0.5) * 5.0;
    float u = c.mid / max(1.0, now);
    float sway = (tex2D(uNoise, float2(c.k * 0.31, c.along * 0.0013 - t * 1.9)).r - 0.5) * 11.0;
    float threads = tex2D(uNoise, float2(c.mid * 0.0100 + sway * 0.006 + c.k * 0.27, c.along * 0.0011 - t * 2.3)).g;
    float quick = tex2D(uNoise, float2(c.mid * 0.0170 + c.k * 0.61, c.along * 0.0019 - t * 3.9)).g;
    float cloud = tex2D(uNoise, float2(c.mid * 0.0060 + c.k * 0.17, c.along * 0.0016 - t * 1.6)).r;
    float heart = 1.0 - abs(c.mid - sway * 0.42) / max(1.0, now * 0.44);
    float heat = 0.13 + 0.26 * cloud + threads * threads * 0.58 + quick * quick * 0.30 + max(0.0, heart) * 0.92 + grid * 0.05;
    heat = max(heat, 0.54 * step(now - 2.6, abs(c.mid)));            // its rims drawn, paler
    float front = uSpan.y - c.along;
    heat += saturate(1.0 - front / 90.0) * 1.1 - uGone * 0.55;
    float cap = sqrt(saturate(front / 26.0));                        // a round head
    float thin = tex2D(uNoise, float2(c.k * 0.23, c.along * 0.0036 + 0.4)).r - 0.30 - uGone * 0.42;      // it parts where it is thin, each piece to a point
    float broke = lerp(1.0, saturate(thin * 9.0), step(0.001, uGone));
    float body = step(abs(c.mid), (now * cap + rag * saturate(front / 40.0) * 0.6) * broke) * step(0.0, front) * step(0.02, uOpen) * step(0.02, broke);
    float4 burn = float4(Heat(hue, saturate(heat)), 1.0);
    return lerp(warn, burn, body) * c.inside;
}

float4 CombLightPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    Column c = InComb(coords);
    float t = uTime, half0 = uWide * 0.5;
    float wheel = c.k + c.along * 0.0026 - t * 0.55;
    wheel += step(uPeriod * 0.5 + half0, c.r) + 0.5;                 // past the middle of the lane it is the next beam's light
    float3 hue = lerp(Pick(floor(wheel)), Pick(floor(wheel) + 1.0), smoothstep(0.2, 1.0, frac(wheel)));
    float now = half0 * uOpen * (1.0 - uGone * 0.80);
    float rim = min(abs(c.mid), abs(c.mid - uPeriod)) - now;
    float away = max(0.0, rim);
    float front = uSpan.y - c.along;
    float lit = step(0.0, front) * step(0.02, uOpen) * (1.0 - uGone);
    // the lanes stay dark in their middle: they are where to stand
    float air = (exp(-away / 4.5) * 0.52 + exp(-away / 11.0) * 0.16) * lit * lerp(0.14, 1.0, step(-4.0, rim));
    float glare = exp(-abs(front) / 34.0) * exp(-abs(min(abs(c.mid), abs(c.mid - uPeriod))) / 20.0) * step(0.02, uOpen) * 0.8 * step(front, 220.0) * (1.0 - step(0.001, uGone));
    float beat = 1.0 - (1.0 - uCalm) * 0.10 * (0.5 + 0.5 * cos(t * 80.0 + c.k));
    float v = (air + glare) * beat;
    v = floor(v * 36.0 + 0.5 + Bayer(c.cell)) / 36.0;
    return float4(saturate(lerp(hue, float3(1.0, 1.0, 1.0), 0.12 + 0.4 * glare) * v) * c.inside, 1.0);
}

float4 HaloPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = floor(coords * uQuad / 2.0) * 2.0 + 1.0;
    float2 c = p - uQuad * 0.5;
    float t = uTime, r = length(c);
    float turn = atan2(c.y, c.x) / 6.2831853;
    float ray = tex2D(uNoise, float2(turn * 2.0 + t * 0.045, 0.31 + t * 0.03)).r * tex2D(uNoise, float2(turn * 3.0 - t * 0.070, 0.74)).r;
    float rays = saturate(ray * 3.7 - 0.62) * exp(-max(0.0, r - uWide * 0.5) / (34.0 + 70.0 * uOpen));
    float draw = frac(r / 58.0 + t * (1.1 + 1.3 * uOpen));            // rings that run inwards
    float ring = pow(saturate(1.0 - abs(draw - 0.5) * 2.0), 7.0) * exp(-r / 96.0) * 0.55 * uOpen;
    float core = exp(-r / (22.0 + 26.0 * uOpen)) * 0.42;
    float edge = saturate((1.0 - r / (uQuad.x * 0.5)) * 4.0);
    float beat = 1.0 - (1.0 - uCalm) * 0.16 * (0.5 + 0.5 * sin(t * (10.0 + 26.0 * uOpen)));
    float v = (rays + ring + core) * (0.25 + 0.75 * uOpen) * edge * beat;
    v = floor(v * 32.0 + 0.5 + Bayer(p * 0.5)) / 32.0;
    float h = turn * 8.0 + t * 0.6 + r * 0.004;
    float3 hue = lerp(Pick(floor(h)), Pick(floor(h) + 1.0), smoothstep(0.1, 0.9, frac(h)));
    return float4(saturate(lerp(hue, float3(1.0, 0.95, 1.0), saturate(core * 1.4)) * v), 1.0);
}

technique Halo { pass P0 { PixelShader = compile ps_3_0 HaloPS(); } }
technique Ray { pass P0 { PixelShader = compile ps_3_0 RayPS(); } }
technique RayLight { pass P0 { PixelShader = compile ps_3_0 RayLightPS(); } }
technique Comb { pass P0 { PixelShader = compile ps_3_0 CombPS(); } }
technique CombLight { pass P0 { PixelShader = compile ps_3_0 CombLightPS(); } }
