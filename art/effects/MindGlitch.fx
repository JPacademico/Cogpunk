// MindGlitch.fx - Cogpunk 0.87.0: what the Lethal Learning Mechanism does to a player's screen. A scene filter (Filters.Scene "Cogpunk:MindGlitch",
// Content/Bosses/LethalLearningMechanism/MindScreen.cs) run on the finished picture of the world:
//   uTurn   0 as it is, 1 upside down; between them every band of the picture turns over at a moment of its own
//   uBreak  0..1 the whole picture breaks up: bands jump aside, the colours part
//   uSpot   xy a place in the world, z how far (world px), w 0..1: only there (he, when he comes, goes, blinks or is hurt); uOther  a second one (his duplicate)
//   uHand   the same round a player whose hand he has just shuffled
//   uBeat   the pattern: another number, another picture
// Whole 2 px steps (the sprites' pixels stay whole). Branch-free (no early returns, no if: cogpunk-dev skill, 3.15).
// Compile: python -P tools/compile_fx.py art/effects/MindGlitch.fx Assets/Effects/MindGlitch.fxc --op --gfa

sampler uImage0 : register(s0);
float uTurn;
float uBreak;
float uBeat;
float4 uSpot;
float4 uOther;
float4 uHand;
float2 uViewTopLeft;       // the view's top-left, world px (SceneFilterView)
float2 uViewSize;          // the view's size, world px

float Hash(float2 p)
{
    return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453);
}

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float2 px = coords * uViewSize;
    float thin = floor(px.y / 6.0), thick = floor(px.y / 34.0);

    // over it goes, band by band
    float k = saturate((uTurn - Hash(float2(thick, 3.0)) * 0.55) / 0.45);
    float over = step(0.5, k);
    float turning = (1.0 - abs(k * 2.0 - 1.0)) * step(0.0005, uTurn * (1.0 - uTurn));
    float2 uv = float2(coords.x, lerp(coords.y, 1.0 - coords.y, over));

    // how broken it is here
    float2 world = uViewTopLeft + uv * uViewSize;
    float near = saturate(1.0 - length((world - uSpot.xy) * float2(0.8, 1.0)) / max(uSpot.z, 1.0)) * uSpot.w;
    near = max(near, saturate(1.0 - length((world - uOther.xy) * float2(0.8, 1.0)) / max(uOther.z, 1.0)) * uOther.w);
    float held = saturate(1.0 - length(world - uHand.xy) / max(uHand.z, 1.0)) * uHand.w;
    float amount = saturate(uBreak + turning * 0.95 + near * 1.3 + held * 1.4);

    float jump = (Hash(float2(thin, uBeat)) - 0.5) * 34.0 * step(0.80 - 0.34 * amount, Hash(float2(thin + 11.0, uBeat)));
    float leap = (Hash(float2(thick, uBeat + 7.0)) - 0.5) * 128.0 * step(0.86 - 0.36 * amount, Hash(float2(thick + 5.0, uBeat)));
    float shift = round((jump + leap) * amount * 0.5) * 2.0;
    float part = round((2.0 + 7.0 * amount) * amount * 0.5) * 2.0;
    uv.x = saturate(uv.x + shift / uViewSize.x);
    float2 split = float2(part / uViewSize.x, 0.0);

    float4 c;
    c.r = tex2D(uImage0, uv + split).r;
    c.g = tex2D(uImage0, uv).g;
    c.b = tex2D(uImage0, uv - split).b;
    c.a = 1.0;

    // the lines of the screen, a few cells of noise, and a cold light while the world hangs upside down
    float dark = step(1.0, fmod(floor(px.y * 0.5), 2.0));
    c.rgb *= 1.0 - dark * (0.20 * amount + 0.05 * uTurn);
    float2 cell = floor(px / float2(18.0, 6.0));
    float speck = step(1.0 - 0.055 * amount * amount, Hash(cell + uBeat * 1.7));
    float3 hue = float3(step(0.5, Hash(cell + 3.0)), step(0.45, Hash(cell + 9.0)), 1.0);
    c.rgb = lerp(c.rgb, hue * 0.85, speck * 0.8);
    float2 away = abs(coords - 0.5) * 2.0;
    float rim = saturate(max(away.x, away.y) * 2.2 - 1.2);
    c.rgb = lerp(c.rgb, c.rgb * float3(0.80, 0.93, 1.12) + float3(0.0, 0.02, 0.10) * rim, uTurn * 0.75);
    return c;
}

technique Technique1
{
    pass MindGlitchPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
