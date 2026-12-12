// JadeGlaiveGlow.fx - Cogpunk 0.36.0: the Jade Cursed Glaives' infusion made visible (user, 2026-12-10: "when the glaive is
// infused it has a cool faint shader glow on the blades"). Drawn added over a glaive frame (a slash's or the thrown spin's,
// Content/Bosses/Jadey/Weapons/JadeGlaiveGlow.cs) with the sprite's own transform, its texture coordinates the frame's.
// The sheet is 2x art: one art pixel is two texels, so every sample steps two. The blades are the frame's green pixels
// (fel, fellfire: green over red and blue); they get
//   * a faint inner light, and a band of brighter light sweeping across them along the frame's diagonal;
//   * a halo one and two art pixels round them, outside the sprite, fading outwards.
// The guard, horns and steel stay dark: only green leads. Samples are clamped to the frame (uFrame) so the next cell never
// bleeds in. Branch-free (selects, saturate, step), values banded in eighths; uCalm (Reduce flashing) stills the sweep.
// The vertex colour is the glow's colour; its alpha scales the glow.
// Compile: python -P tools/compile_fx.py art/effects/JadeGlaiveGlow.fx Assets/Effects/JadeGlaiveGlow.fxc --op --gfa

sampler uImage0 : register(s0);
float4 uFrame;             // the frame's texture rectangle: (u0, v0, u1, v1)
float2 uTexel;             // one texel (1 / the sheet's size)
float uTime;
float uStrength;           // 0..1: how much glow
float uCalm;               // 1: reduced flashing (the sweep stands still)

// one sample's "blade-ness": its alpha times how much green leads its other channels (0 outside the frame)
float Blade(float2 uv)
{
    float2 lo = uFrame.xy + uTexel * 0.5;
    float2 hi = uFrame.zw - uTexel * 0.5;
    float inside = step(lo.x, uv.x) * step(uv.x, hi.x) * step(lo.y, uv.y) * step(uv.y, hi.y);
    float4 c = tex2D(uImage0, clamp(uv, lo, hi));
    return c.a * saturate((c.g - max(c.r, c.b)) * 3.0) * inside;
}

float4 MainPS(float4 tint : COLOR0, float2 uv : TEXCOORD0) : COLOR0
{
    float4 c = tex2D(uImage0, uv);
    float2 s1 = uTexel * 2.0;              // one art pixel
    float2 s2 = uTexel * 4.0;              // two
    float here = c.a * saturate((c.g - max(c.r, c.b)) * 3.0);

    float n1 = max(max(Blade(uv + float2(s1.x, 0.0)), Blade(uv - float2(s1.x, 0.0))),
                   max(Blade(uv + float2(0.0, s1.y)), Blade(uv - float2(0.0, s1.y))));
    float d1 = max(max(Blade(uv + s1), Blade(uv - s1)),
                   max(Blade(uv + float2(s1.x, -s1.y)), Blade(uv + float2(-s1.x, s1.y))));
    float n2 = max(max(Blade(uv + float2(s2.x, 0.0)), Blade(uv - float2(s2.x, 0.0))),
                   max(Blade(uv + float2(0.0, s2.y)), Blade(uv - float2(0.0, s2.y))));
    float outside = 1.0 - step(0.5, c.a);
    float halo = outside * max(n1 * 0.42, max(d1 * 0.3, n2 * 0.18));

    // the sweep, on the art pixel grid: a band crossing the frame's diagonal every 1.6 s or so
    float2 cell = floor((uv - uFrame.xy) / s1);
    float t = uTime * (1.0 - uCalm);
    float wave = frac((cell.x + cell.y) * 0.03 - t * 0.6);
    float band = saturate(1.0 - abs(wave - 0.5) * 9.0);
    float inner = here * (0.16 + 0.5 * band);

    float v = max(halo, inner) * uStrength * tint.a;
    v = floor(v * 8.0 + 0.5) / 8.0;
    return float4(tint.rgb * v, 1.0);
}

technique Technique1
{
    pass JadeGlaiveGlowPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
