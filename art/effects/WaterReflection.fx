// WaterReflection.fx - Cogpunk 0.17.0 (0.17.1: slopes, half blocks and block edges): water that mirrors the world above it
// (ps_3_0), a scene filter (Filters.Scene "Cogpunk:WaterReflection", Core/Visuals/WaterReflection.cs) run on the finished
// world image.
// The water map (uImage1, point-sampled, one texel a tile from uMaskOrigin): a = 1 for a water tile; 64 + 32 x dir (/255)
// for a tile part block, part water (water in a slope or a half block, or a block vanilla draws water behind: dir points at
// the water tile beside it, 0 left, 1 right, 2 up, 3 down); 0 for anything else. r = the water's level in the tile (0..1
// from its bottom), g = how many tiles below its body's open surface it is (0..255; 255: no surface, no reflection),
// b = that surface tile's level. Water only: lava, honey and shimmer are never in it. So the surface is known per pixel (no
// search up the screen): a pixel under it is lit by the scene mirrored about that line, squashed a little, wobbled by slow
// ripples that grow with depth, tinted cool, fading out uReach px down, towards the screen's edges and wherever the mirrored
// point is water itself. In a mixed tile only the pixels that look like the water beside it (within uMatch a channel, at the
// same height or 4 px deeper, below the surface's bright line) are water: vanilla's water behind the block, never the block. Every sample on the 2 px grid, so the sprites' pixels stay
// whole. uViewTopLeft / uViewSize: the view in world px (vanilla's uScreenPosition is shifted by offScreenRange,
// Core/Visuals/SceneFilterView.cs).
// Compile: fxc /T fx_2_0 /Fo Assets/Effects/WaterReflection.fxc art/effects/WaterReflection.fx

sampler uImage0 : register(s0);
sampler uImage1 : register(s1);
float uOpacity;
float uTime;
float2 uViewTopLeft;
float2 uViewSize;
float2 uMaskOrigin;        // world px of texel (0, 0)'s tile
float2 uMaskSize;          // texels
float uStrength;           // 0..1
float uReach;              // px of depth the reflection shows in
float uSquash;             // the mirror's vertical scale (a little under 1)
float3 uTint;
float uMatch;              // a mixed tile's pixel within this of the water beside it (each channel, 0..1) is water

float4 MapAt(float2 world)
{
    float2 m = (floor(world / 16.0) - uMaskOrigin / 16.0 + 0.5) / uMaskSize;
    if (m.x < 0.0 || m.y < 0.0 || m.x > 1.0 || m.y > 1.0)
        return float4(0.0, 0.0, 0.0, 0.0);
    return tex2Dlod(uImage1, float4(m, 0.0, 0.0));
}

float3 SceneAt(float2 world)
{
    return tex2Dlod(uImage0, float4((world - uViewTopLeft) / uViewSize, 0.0, 0.0)).rgb;
}

// Is the pixel at world (of colour color) water, by its tile's texel w?
bool IsWater(float2 world, float4 w, float3 color)
{
    float a = floor(w.a * 255.0 + 0.5);
    if (a < 32.0)
        return false;
    if (world.y < floor(world.y / 16.0) * 16.0 + (1.0 - w.r) * 16.0 - 2.0)
        return false;                                  // above the water in its tile (2 px slack: vanilla draws in 2 px steps)
    if (a > 250.0)
        return true;                                   // a water tile
    float dir = floor((a - 64.0) / 32.0 + 0.5);
    float2 step = dir < 0.5 ? float2(-16.0, 0.0) : (dir < 1.5 ? float2(16.0, 0.0) : (dir < 2.5 ? float2(0.0, -16.0) : float2(0.0, 16.0)));
    float3 d1 = abs(color - SceneAt(world + step));
    float3 d2 = abs(color - SceneAt(world + step + float2(0.0, 4.0)));   // a little deeper: past the surface's bright line
    return min(max(d1.r, max(d1.g, d1.b)), max(d2.r, max(d2.g, d2.b))) < uMatch;   // the water beside it, not the block
}

float4 MainPS(float2 coords : TEXCOORD0) : COLOR0
{
    float4 scene = tex2D(uImage0, coords);
    float2 world = uViewTopLeft + coords * uViewSize;
    world = floor(world / 2.0) * 2.0 + 1.0;
    float4 w = MapAt(world);
    if (!IsWater(world, w, scene.rgb))
        return scene;
    float row = floor(world.y / 16.0);
    float depth = floor(w.g * 255.0 + 0.5);
    float surface = (row - depth) * 16.0 + (1.0 - w.b) * 16.0;
    float below = max(world.y - surface, 0.0);
    float fade = saturate(1.0 - below / uReach);
    if (fade <= 0.0)
        return scene;
    float wob = sin(world.y * 0.31 + uTime * 2.1) * sin(world.x * 0.045 + uTime * 0.9);
    float2 mirror = float2(world.x + wob * (1.0 + below * 0.03) * 2.0, surface - below * uSquash - 2.0);
    mirror = floor(mirror / 2.0) * 2.0 + 1.0;
    float2 uv = (mirror - uViewTopLeft) / uViewSize;
    if (uv.y < 0.0 || uv.x < 0.0 || uv.x > 1.0)
        return scene;
    float3 reflected = tex2Dlod(uImage0, float4(uv, 0.0, 0.0)).rgb;
    if (IsWater(mirror, MapAt(mirror), reflected))
        return scene;                                  // never water mirrored onto water
    float edge = saturate(uv.y * 24.0) * saturate(uv.x * 24.0) * saturate((1.0 - uv.x) * 24.0);
    float amount = uStrength * fade * fade * edge * uOpacity;
    scene.rgb = lerp(scene.rgb, reflected * uTint, amount);
    return scene;
}

technique Technique1
{
    pass WaterReflectionPass
    {
        PixelShader = compile ps_3_0 MainPS();
    }
}
