// StarWeakSpot.fx - Cogpunk 0.17.1: the Star of Honor's weak spot made visible (ps_3_0; user: "the lodged star of honor need
// a sharder light visual queue to show the player the area that has to be hit for the damage increase bonus"). Drawn
// additively over a square quad round a lodged star (Content/OldBrassTown/Accessories/StarOfHonor.cs), its texture
// coordinates running 0..1 across it. Inside uRadius px (the bonus's reach, StarOfHonor.WeakSpotRadius) a faint lens of the
// star's gold, three bands brighter towards the rim; the rim itself a 2 px ring of twelve dashes turning slowly; four ticks
// pointing in at the star (a reticle). A hit inside it (uFlash 1 -> 0) burns the rim solid, lights the lens and sends a
// ring out from the star. Every sample on the 2 px grid, every value banded in eighths (no smooth ramps); uCalm (Reduce
// flashing) stills the lens's breathing.
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/StarWeakSpot.fxc art/effects/StarWeakSpot.fx

sampler uImage0 : register(s0);
float uTime;
float uRadius;             // px: the weak spot's reach
float uQuad;               // px: the quad's side
float uFlash;              // 0..1: a hit inside it, fading
float uCalm;               // 1: reduced flashing

float4 MainPS(float4 tint : COLOR0, float2 coords : TEXCOORD0) : COLOR0
{
    float2 p = (coords - 0.5) * uQuad;
    p = floor(p / 2.0) * 2.0 + 1.0;
    float r = length(p);
    float glow = 0.0;
    if (r < uRadius)
    {
        float t = r / uRadius;
        glow = t < 0.5 ? 0.06 : (t < 0.8 ? 0.09 : 0.13);
        glow *= 0.85 + 0.15 * sin(uTime * 3.0) * (1.0 - uCalm);
    }
    float rim = abs(r - uRadius);
    if (rim < 1.5)
    {
        float dash = frac(atan2(p.y, p.x) / 6.2831853 * 12.0 + uTime * 0.15);
        glow = max(glow, dash < 0.62 ? 0.75 : 0.25);
    }
    float2 q = abs(p);
    if ((q.x < 1.5 && q.y > uRadius - 9.0 && q.y < uRadius - 3.0) || (q.y < 1.5 && q.x > uRadius - 9.0 && q.x < uRadius - 3.0))
        glow = max(glow, 0.55);
    if (uFlash > 0.0)
    {
        if (rim < 2.5)
            glow = max(glow, 0.6 + 0.4 * uFlash);
        float wave = (1.0 - uFlash) * uRadius;
        if (r < uRadius)
        {
            glow = max(glow, 0.22 * uFlash);
            if (abs(r - wave) < 2.0)
                glow = max(glow, 0.8 * uFlash);
        }
    }
    if (glow <= 0.0)
        return float4(0.0, 0.0, 0.0, 0.0);
    glow = floor(glow * 8.0 + 0.5) / 8.0;
    return float4(tint.rgb * glow, tint.a);
}

technique Technique1
{
    pass StarWeakSpotPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
