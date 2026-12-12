// NagaStorm.fx - Cogpunk 0.37.0: the Naga Mages' lightning (user: "aply shader effects when necessary (coolnes purpose)").
// Two looks, each its own technique of one pass (FNA's SpriteBatch applies every pass of the current technique):
//   Orb    - the lightning orb (Content/Secrets/Nagas/NagaLightning.cs): a white-hot core that grows as it charges, a banded
//            halo, a ring breathing round it, four zigzag bolts forking out of the core, reaching further as the charge
//            fills; uFlash lights it as a ray leaves.
//   Shield - the lightning shield round an ally (Content/Secrets/Nagas/NagaShield.cs): an ellipse filling the quad, a faint
//            film, a rim brightening to the edge, three zigzag bolts crawling round under the rim, a curved glint up-left
//            (the light comes from the top-left), uFlash flaring the rim when it is struck, uFade dimming it as it weakens.
// The bolts are straight segments with sharp corners (triangle waves), measured in px from the curve (the distance corrected
// by the curve's slope) so every stroke is one 2 px cell wide however steep; they re-strike twelve times a second (a new
// zigzag from a hash of the time step) while the whole pattern turns slowly. uTime 0 (Reduce flashing) holds them still.
// Drawn additively over a quad (MagicPixel over a destination rectangle: texture coordinates 0..1 across it); the vertex
// colour is the storm's colour. Every sample on the 2 px grid, every value banded in eighths. Branch-free (selects, step,
// saturate, unrolled loops of constant length; the 0.19.1 lesson).
// Compile: python -P tools/compile_fx.py art/effects/NagaStorm.fx Assets/Effects/NagaStorm.fxc --op --gfa

sampler uImage0 : register(s0);
float uTime;
float2 uSize;              // px: the quad's width and height
float uCharge;             // 0..1: the orb's charge
float uFlash;              // 0..1: a ray leaving (orb), a hit (shield)
float uFade;               // 0..1: the shield's strength

static const float TAU = 6.2831853;

float Hash(float2 v)
{
    return frac(sin(dot(v, float2(12.9898, 78.233))) * 43758.5453);
}

float Tri(float x)
{
    return abs(frac(x) - 0.5) * 4.0 - 1.0;
}

float TriSlope(float x)
{
    return (step(0.5, frac(x)) * 2.0 - 1.0) * 4.0;
}

float Wrap(float a)
{
    return abs(frac(a / TAU + 0.5) - 0.5) * TAU;
}

float4 OrbPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float2 p = (uv - 0.5) * uSize;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float R = uSize.x * 0.5;
    float rpx = length(p);
    float r = rpx / R;
    float a = atan2(p.y, p.x);
    float charge = saturate(uCharge);
    float strike = floor(uTime * 12.0);

    float coreR = 0.14 + 0.16 * charge;
    float core = step(r, coreR);
    float halo = saturate(1.0 - (r - coreR) / 0.34) * step(coreR, r) * 0.42;
    float ringR = 0.52 + 0.05 * sin(uTime * 6.0);
    float ring = step(abs(r - ringR), 0.05) * 0.5 * charge;

    float bolts = 0.0;
    [unroll] for (int k = 0; k < 4; k++)
    {
        float ang = uTime * (0.7 + k * 0.25) + k * 1.5707963;
        float ph1 = Hash(float2(strike, k)) * 4.0;
        float ph2 = Hash(float2(k, strike)) * 4.0;
        float x1 = rpx / 9.0 + ph1;
        float x2 = rpx / 4.0 + ph2;
        float th = ang + 0.2 * Tri(x1) + 0.05 * Tri(x2);
        float slope = 0.2 / 9.0 * TriSlope(x1) + 0.05 / 4.0 * TriSlope(x2);
        float dist = rpx * Wrap(a - th) / sqrt(1.0 + rpx * rpx * slope * slope);
        float reach = step(r, 0.25 + 0.7 * charge) * step(coreR, r);
        bolts = max(bolts, step(dist, 1.1) * reach);
    }

    float v = max(core, max(halo, max(ring, bolts * 0.9)));
    v = max(v, saturate(uFlash) * saturate(1.0 - r) * 0.8);
    v *= step(r, 1.0) * saturate(charge * 4.0);
    v = floor(v * 8.0 + 0.5) / 8.0;
    float hot = saturate(core + step(0.87, v));
    float3 colour = lerp(tint.rgb, float3(1.0, 1.0, 1.0), hot * 0.6);
    return float4(colour * v, 1.0);
}

float4 ShieldPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float2 hs = max(uSize * 0.5 - 2.0, float2(4.0, 4.0));
    float2 p = (uv - 0.5) * uSize;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float2 q = p / hs;
    float d = length(q);
    float inside = step(d, 1.0);
    float rim = saturate((d - 0.76) / 0.24);
    rim = rim * rim;
    float a = atan2(q.y, q.x);
    float S = length(hs * float2(cos(a), sin(a)));                   // px per unit of d along this direction
    float strike = floor(uTime * 12.0);

    float bolts = 0.0;
    [unroll] for (int k = 0; k < 3; k++)
    {
        float centre = uTime * (0.8 + 0.35 * k) + k * 2.0943951;
        float window = step(Wrap(a - centre), 0.85);
        float ph1 = Hash(float2(strike, k + 7.0)) * 4.0;
        float ph2 = Hash(float2(k + 7.0, strike)) * 4.0;
        float x1 = a * 2.2 + ph1;
        float x2 = a * 6.0 + ph2;
        float dc = 0.83 + 0.06 * Tri(x1) + 0.025 * Tri(x2);
        float slope = 0.06 * 2.2 * TriSlope(x1) + 0.025 * 6.0 * TriSlope(x2);   // d dc / d angle
        float dist = abs(d - dc) * S / sqrt(1.0 + slope * slope / (dc * dc));
        bolts = max(bolts, step(dist, 1.1) * window);
    }
    float glint = step(abs(d - 0.7), 0.05) * step(Wrap(a + 2.25), 0.38) * 0.55;

    float v = max(0.08, max(rim * 0.75, max(bolts * 0.85, glint)));
    v = v * saturate(uFade) + saturate(uFlash) * rim * 0.6;
    v *= inside;
    v = floor(v * 8.0 + 0.5) / 8.0;
    float3 colour = lerp(tint.rgb, float3(1.0, 1.0, 1.0), step(0.85, v) * 0.5);
    return float4(colour * v, 1.0);
}

technique Orb
{
    pass OrbPass
    {
        PixelShader = compile ps_3_0 OrbPS();
    }
}

technique Shield
{
    pass ShieldPass
    {
        PixelShader = compile ps_3_0 ShieldPS();
    }
}
