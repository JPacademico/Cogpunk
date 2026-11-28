# Visual techniques study: shader illumination, procedural motion, outlines & interactive flora (2026-11-28)

This engineering reference documents the exact rendering, physics, shader, and tile-animation techniques decompiled from visually acclaimed tModLoader 1.4.4 mods alongside vanilla Terraria 1.4.4, and translates them into crash-proof (**D0**), zero-allocation (**D1**), multiplayer-safe (**D2**), strict 2× pixel-grid (**D4**) blueprints for `Cogpunk/Core/Visuals/`.

---

## 0. Decompiled sources, method & directive audit

All binaries and embedded `.fx` / `.hlsl` shader sources were inspected read-only in an isolated scratch workspace using `ilspycmd` against local Workshop `.tmod` archives and `tModLoader.dll`. **Zero third-party assets, textures, shaders, or code files were copied into this repository.**

| Source | Version | Primary decompiled classes & shaders inspected |
|---|---|---|
| **Vanilla tModLoader** | 1.4.4 (`tModLoader.dll`) | `Terraria.GameContent.Drawing.TileDrawing`, `WindGrid`, `Terraria.Graphics.VertexStrip`, `Terraria.Graphics.Light.LightMap`, `LightingEngine`, `TileLightScanner` |
| **Starlight River** | v0.2.9.4 | `LightingBuffer`, `LightingBufferRenderer`, `BiomePassiveLightingSystem`, `ScreenTargetHandler`, `PixelationSystem`, `PixelationTarget`, `PixelPalette`, `BarrierNPC`, `NPCBarrierGlow`, `MetaballSystem`, `FoliageLayerSystem`, `VerletChain`, `PhysicsChain`, `ChainDummy`, `ArmatureSystem.Arm`, `Crop`, `Lumishroom`, `JellyShroomDummy`, `WindowSmallDummy`; `.fx`: `LightShader.fx`, `LightApply.fx`, `NPCBarrier.fx`, `Outline.fx`, `PaletteCorrection.fx`, `MetaballEdgeDetection.fx`, `pixelationFull.fx`, `FireShader.fx`, `GodrayCurve.fx`, `GlowingDust.fx`, `Wiggle.fx` |
| **Luminance** | v1.0.13 | `ManagedRenderTarget`, `RenderTargetManager`, `ManagedShader`, `ManagedScreenFilter`, `PrimitivePixelationSystem`, `PrimitiveRenderer`, `MetaballManager`, `VerletSimulations`, `EasingCurves`, `PiecewiseCurve`; `.fx`: `PixelationShader.fx`, `MetaballEdgeShader.fx`, `StandardPrimitiveShader.fx` |
| **Calamity Mod** | v2.2.1 | `EnhancedDarknessSystem`, `PrimitivePixelationSystem`, `SanePrimitiveRenderer`, `PooledPrimitiveMesh`, `MetaballManager`, `InverseKinematics.LimbCollection`, `CyclicCoordinateDescentUpdateRule`, `Physics.Rope`, `VerletSimulatedSegment`, `CalamityUtils.PiecewiseAnimation` / `CurveSegment`, `SunkenKelp`, `SulphurTentacleCorals`, `AstralShortPlants`; `.fx`: `DozeLightingShader.fx`, `RoverDriveShield.fx`, `UnderwaterRaysShader.fx`, `GaussianBloom.fx`, `AdditiveMetaballEdgeShader.fx`, `TentacleShader.fx` |
| **Terraria Overhaul** | v5.0.0.38 | `PlayerMiningHelmetLighting`, `ChunkLighting`, `ChunkDecals`, `SeasonSystem`; `.fx`: `Blood.fx` |
| **LogSpiralLibrary** | v0.2.0.2 | `BloomEffect`, `UltraSwoosh`, `RenderCanvasSystem`; shader disassembly: `ItemGlowEffect2` |

### Critical D0 / D1 / D2 / D4 hazards uncovered in reference mods

Decompiling these mods revealed several recurring bugs that **Cogpunk must never reproduce**:

1. **D0 Server Crash on Static GPU Fields:** `StarlightRiver.LightingBufferRenderer` initializes `private static readonly VertexBuffer buffer = new VertexBuffer(Main.instance.GraphicsDevice, ...)` as a static field initializer without checking `Main.dedServ`. Touching that class on a dedicated server immediately throws a `NullReferenceException`. **Rule:** Every `RenderTarget2D`, `VertexBuffer`, `IndexBuffer`, `DynamicVertexBuffer`, and `Effect` must be created inside `if (!Main.dedServ)` via `Main.QueueMainThreadAction` and disposed on `Unload()`.
2. **D0 Leaked Detours on Unload:** `Luminance.PrimitivePixelationSystem.Unload()` unhooks `CheckMonoliths` and `DoDraw_DrawNPCsOverTiles`, but forgets `On_Main.DrawProjectiles -= DrawTarget_Projectiles`, pinning the unloaded assembly and risking reload crashes. **Rule:** Prefer `ModSystem` hooks (`PostDrawTiles`, `ModifyInterfaceLayers`) and `Main.OnPreDraw` / `Main.OnResolutionChanged`; every `+=` has an exact `-=` in `Unload()`.
3. **D1 Per-Frame Heap Allocations in Render Loops:** Both `Luminance` and `Calamity` allocate `new List<IPixelatedPrimitiveRenderer>()` (4 to 9 lists every single frame!) inside `DrawToTargets()`, `StarlightRiver.PixelationTarget` runs LINQ `.OrderBy(...)` and `new Tuple<Action, int>()` every frame, `StarlightRiver.Arm.FabrikIKToPoint` allocates `new Vector2[segments.Length + 1]` every tick, and `CalamityUtils.PiecewiseAnimation(float, params CurveSegment[])` allocates a `params` array every call. **Rule:** Preallocate fixed-capacity arrays or `Clear()` reusable `List<T>` caches once in `Load()`; pass `ReadOnlySpan<CurveSegment>` instead of `params`.
4. **D4 Mixels on Rotated Pixel Art:** `StarlightRiver.Crop` and vanilla `TileDrawing` rotate pixel-art tiles directly with `SpriteBatch.Draw(..., rotation)`, shearing 2×2 art pixels into 1×1 jagged stair-steps. **Rule:** Solid pixel-art sprites use pre-baked generator frames (`sculpt.py` / `rig.py`), discrete heading sheets, or 2px integer slice-shearing (`DepthLayers.Snap`); continuous curved primitives, ribbons, and Verlet vines render into a **half-resolution (`w/2 × h/2`) `RenderTarget2D`** and upscale 2× with `SamplerState.PointClamp`.

---

## 1. Shader illumination & dynamic lighting

### 1.1 Vanilla 1.4.4 `LightMap` & why `Lighting.AddLight` hits a visual ceiling

Decompiled `Terraria.Graphics.Light.LightMap` (`203 × 203` tile buffer = `41,209` `Vector3` RGB cells around the screen) propagates light on the CPU via `Blur()`: two passes of separable 4-way exponential scanline sweeps (`BlurLine` up, down, left, right in `FastParallel.For`):

- **Decay per 16×16 tile step:**
  - Air (`LightMaskMode.None`): $\times 0.91$
  - Solid block (`LightMaskMode.Solid`): $\times 0.56$
  - Water (`LightMaskMode.Water`): $\times (0.88, 0.96, 1.015) \times 0.91 \times \text{jitter}(0.98..1.00)$
  - Honey (`LightMaskMode.Honey`): $\times (0.75, 0.70, 0.60) \times 0.91$
  - Cutoff threshold: propagation stops when channel intensity drops below `0.0185f`.

**Limitations of `Lighting.AddLight` alone:**
1. **16×16 px spatial grid:** Smooth spotlights, angled lantern cones, furnace slits, and tight rim glows quantize to 16 px blocks.
2. **Multiplicative channel starvation:** Standard `SpriteBatch` drawing computes `texColor * lightColor`. A deep ember light `(1.0, 0.35, 0.05)` multiplies blue/green channels by `0.05`, turning teal/steel/jade pixel-art ramps into muddy dark brown. Conversely, pushing `AddLight > 1.0f` clamps to `(255, 255, 255)`, flattening sprite shading.

Mods overcome this with four distinct techniques:

### 1.2 Biome-wide & tile-occluded CPU light hooks (zero GPU target cost)

Before reaching for screen-sized render targets, two lightweight CPU hooks solve ambient cavern tinting and directional beams:

1. **Ambient Biome Gradient (`StarlightRiver.Content.Biomes.BiomePassiveLightingSystem`):**
   - Hooks `On_TileLightScanner.GetTileLight(orig, self, x, y, out Vector3 outputColor)`.
   - Precomputes a 1D vertical color table `Vector3[biomeHeight]` once per tick in `PostUpdateEverything()`, shifting hue with depth (e.g., cool teal upper caverns transitioning to warm molten orange near the floor).
   - In `GetTileLight`, if `(x, y)` is inside the biome rectangle and `!Main.tileBlockLight[tile.TileType]` with `Main.wallLight[tile.WallType]`, injects the precomputed `Vector3` directly into vanilla's `LightMap` *before* `LightMap.Blur()` runs—so ambient sky/cavern glow naturally bleeds into tunnels!
   - Also compare `CalamityMod.Graphics.EnhancedDarknessSystem.AdjustTransmissiveness` (`On_LightingEngine.UpdateLightDecay`), which modifies `self._workingLightMap.LightDecayThroughWater` per biome.
2. **Tile-Occluded Directional Cones (`TerrariaOverhaul.Common.LightingEffects.PlayerMiningHelmetLighting`):**
   - Steps `i = 0..23` along a `384 px` ray from the emitter toward the aim angle (`Vector2.Lerp(origin, endPoint, i / 24f)`).
   - At each step, checks `TileSafety.TryGetTile`: if `tile.HasTile && Main.tileSolid[tile.TileType]`, attenuates `penetration -= 0.2f` and breaks at `<= 0f`.
   - Calls `Lighting.AddLight(pos, baseColor * Clamp(i / 24f, 0.1f, 1f) * penetration)`. Total cost: 24 tile lookups per tick, zero shaders, real wall occlusion.

### 1.3 Screen-space lighting buffer (`StarlightRiver` `LightingBuffer` + `LightApply.fx`)

Large custom meshes, backgrounds, Verlet banners, and boss shields cannot sample a single `Lighting.GetColor(x, y)` without looking flat across their span. `StarlightRiver.Core.Systems.LightingSystem.LightingBuffer` exports vanilla's tile light into a GPU texture:

1. **Lazy Demand Flag:** Any renderer needing per-pixel world lighting sets `LightingBuffer.bufferNeedsPopulated = true`. When `false`, the entire lighting buffer pipeline sleeps (0 ms CPU/GPU).
2. **Throttled Tile Poll (`PopulateTileTexture`):** Every `LightingPollRate` frames (e.g. every 4–6 ticks; `ChunkLighting` in `TerrariaOverhaul` uses every `10` ticks), fills a tiny `tileLightingTarget` (`width = Main.screenWidth / 16 + 40`, `height = Main.screenHeight / 16 + 40 * aspect`, ~`160 × 108` texels at 1080p) via `FastParallel.For` calling `Lighting.GetColor(xTile + x, yTile + y)` and uploading once via `SetData<Color>(tileLightingBuffer)`.
3. **Bilinear Screen Upscale (`LightShader.fx`, `vs_2_0` / `ps_2_0`):** Draws a fullscreen quad into `screenLightingTarget` with `LINEAR` filtering and sub-tile scroll offset:
   ```hlsl
   float2 offset = (screenPosition - tileLightingCenter) / screenSize;
   float2 uv = (input.coord + offset) * screenSize / fullBufferSize; // fullBufferSize = tileTargetSize * 16
   return float4(tex2D(samplerTex, uv).rgb, 1.0);
   ```
4. **Per-Pixel Lit Mesh/Sprite Pass (`LightApply.fx`):** Transforms each vertex's clip-space position into screen UV `st` via `sampleTrans = Scale(0.5 / zoom.X, -0.5 / zoom.Y, 1) * Translation(0.5, 0.5, 0)` and multiplies `tex2D(sampleTex, st).rgb * tex2D(targetTex, uv).rgb * drawColor`.
   - Notice `TerrariaOverhaul`'s `Blood.fx` adds tile-alpha masking: it binds the chunk decal (`s0`, `Point`), Terraria's tile target (`s1`, `Point`), and the chunk light buffer (`s2`, `Linear`), discarding pixels where `tiles.a < 0.5` and multiplying the rest by `tex2D(lightingSampler, uvLighting)`.

### 1.4 Screen-space point/cone light accumulation & volumetric rays

- **Subtractive Darkness Mask (`CalamityMod.Graphics.EnhancedDarknessSystem` + `DozeLightingShader.fx`):**
  - Clears a screen `RenderTarget2D` to `Color.Black`.
  - Draws all active `LightSource` instances (radial `BloomCircle` or directional cone sprites) in **one** `SpriteBatch` pass using `BlendState.Additive` and `SamplerState.PointClamp`.
  - Composites the target over the world in `On_OverlayManager.Draw` using `DozeLightingShader.fx` (`ps_2_0`):
    ```hlsl
    float4 baseColor = tex2D(uImage0, coords);
    return float4(0, 0, 0, (1.0 - baseColor.r) * uOpacity);
    ```
- **Volumetric Light Shafts & Caustics:**
  - *Sprite-based rays (`StarlightRiver` `WindowSmallDummy`):* Draws 3 overlapping tapered beam sprites (`PitGlow`) fanned by `rotation = Math.PI + i * (0.9f + 0.05f * sin(t))` with `new Color(1f, 0.9f, 0.6f, 0f) * (0.4f + 0.05f * sin(t))` directly inside `BlendState.AlphaBlend` (see §3.1), paired with slow-drifting dust motes (`1-in-20` ticks).
  - *Dual counter-scrolling pixelated rays (`CalamityMod` `UnderwaterRaysShader.fx`, `ps_2_0`):* Quantizes UVs first (`coords = round(coords * pixelationAmount) / pixelationAmount`), applies a gentle wave (`coords.y += sin(coords.x + time * 0.25) * 0.05`), averages two noise lookups scrolling in opposite directions (`±time * scrollSpeed`) so hotspots shimmer in place before drifting, and fades vertically (`1 - (coords.y * 2 - fadeOutMargin)`).

### 1.5 Multi-stop color-ramp LUT illumination (preserving Cogpunk D4 ramps)

To cast rich steampunk **Ember** (furnaces, boilers), **Brass** (streetlamps, gauges), **Aether** (arc coils), or **Jade** (Coghaven flora) illumination onto dark cavern tiles *without* muddying sprite hues or washing dark ramp-0 outlines to white:

1. **Half-Res Pixelated Light Accumulation Target (`Main.screenWidth / 2 × Main.screenHeight / 2`):**
   - Render soft radial/cone light masks (`1x` smooth gradient on black, D4 rule 21) into a half-size `RenderTarget2D` using `BlendState.Additive`.
   - Encode light intensity in luminance and light warmth/tint in RGB, or render per-palette-family passes.
2. **Band-Quantized Color-Ramp LUT Shader (`ps_2_0`):**
   - Instead of raw linear additive falloff (which creates smooth 256-step gradients over 2× pixel art), quantize the accumulated light luminance $L = \text{saturate}(\max(c.r, \max(c.g, c.b)))$ into $B \in [4..6]$ discrete steps with optional narrow Bayer $2\times2$ edge dither, and look up a **1D Palette Ramp Texture (`16×1` PNG built directly from `art/palettes/cogpunk.gpl`)**:
     ```hlsl
     // Sample accumulated half-res light buffer (upscaled 2x with PointClamp)
     float4 accum = tex2D(uImage0, coords);
     float lum = saturate(max(accum.r, max(accum.g, accum.b)));
     if (lum <= 0.02)
         return float4(0, 0, 0, 0);

     // Quantize into discrete D4 bands (e.g., 5 steps) so light rings match pixel-art shading
     float banded = ceil(lum * uBands) / uBands;

     // Sample 1D Cogpunk hue-shifted ramp LUT (cool dark outer halo -> saturated mid -> warm core)
     float3 rampColor = tex2D(uRampLut, float2(banded, 0.5)).rgb;

     // Premultiplied additive output (alpha = 0) at controlled exposure (0.25..0.45)
     // Tints dark shadows warmly without blowing lit sprites to pure white
     return float4(rampColor * banded * uExposure, 0.0);
     ```
   - Compare also `StarlightRiver`'s `PaletteCorrection.fx` (`ps_3_0`) + `PixelPalette`, which snaps arbitrary shader RGB output to the nearest Euclidean match in a `float3 palette[16]` uniform array (`distance(color.rgb, palette[i])`). A 1D LUT texture lookup achieves similar ramp discipline in **1 texture instruction under `ps_2_0`** instead of a 16-iteration `ps_3_0` loop!

### 1.6 `RenderTarget2D` lifecycle & D0 safety rules

Comparing `Luminance.Core.Graphics.RenderTargetManager` and `StarlightRiver.Core.Systems.ScreenTargetSystem.ScreenTargetHandler` yields five mandatory **D0** rules whenever Cogpunk uses a `RenderTarget2D`:

1. **Populate Before Backbuffer Drawing Starts:** Never call `GraphicsDevice.SetRenderTarget(...)` mid-`DoDraw` (e.g., inside `PostDrawTiles` or `PreDraw`), because switching render targets on FNA/DirectX **clears or discards the active backbuffer** unless `PreserveContents` is set on the backbuffer itself. Always populate offscreen targets inside `Main.OnPreDraw` or an `On_Main.CheckMonoliths` hook (which runs at the start of `Main.DoDraw` *before* vanilla binds `Main.screenTarget`), then restore `GraphicsDevice.SetRenderTargets(previousBindings)`.
2. **Guard Device Lost, Minimized Window & Zero Dimensions:** When a player Alt-Tabs full-screen, minimizes the window (`Main.screenWidth == 0`), or changes display scaling, `target == null || target.IsDisposed || target.IsContentLost` can become `true` on any frame. Clamp dimensions to `Math.Max(2, width)` and check `IsValid` before both writing and reading.
3. **Resize Cleanly on Main Thread:** Subscribe to `Main.OnResolutionChanged` (and unsubscribe in `Unload()`!). Dispose the old `RenderTarget2D` and allocate the new one inside `Main.QueueMainThreadAction`.
4. **Idle Target Eviction / Early-Out:** Like `Luminance.ManagedRenderTarget` (`TimeUntilUnusedTargetsAreDisposed = 600` frames) and `StarlightRiver.PixelationTarget` (`Active => renderTimer > 0`), skip `SetRenderTarget` + `Clear` completely when a layer has 0 queued drawers that frame, and optionally release boss-specific targets 10 seconds after the boss despawns.
5. **Camera Delta Compensation:** If a target is populated in `OnPreDraw` using `Main.screenPosition` and drawn later after camera modifiers run, translate by `-(Main.screenPosition - capturedScreenPos)` (as `StarlightRiver.NPCBarrierGlow` does on line 138) so fast camera motion never causes a 1-frame jitter.

---

## 2. Fluid motion & procedural animation

Top mods combine authored pixel art with four mathematical motion systems so bosses, mechanical limbs, hanging cables, and tentacles move with weight, anticipation, and follow-through.

### 2.1 Piecewise animation curves (`PiecewiseAnimation` & zero-alloc spans)

Both `CalamityUtils.PiecewiseAnimation` and `Luminance.Common.Easings.PiecewiseCurve` decompose a normalized attack/motion cycle $t \in [0, 1]$ into contiguous `CurveSegment` phases:

$$y(t) = y_i + \Delta y_i \cdot E_i\!\left(\frac{t - t_i}{t_{i+1} - t_i}\right), \quad t \in [t_i, t_{i+1}]$$

A classic steampunk piston-slam or claw-strike uses **4 segments** instead of a single sine or linear lerp:
1. **Anticipation ($t \in [0.00, 0.22]$, `PolyOut(2)`):** Cocks *backward* from `0.0` to `-0.25` (stores mechanical tension).
2. **Strike ($t \in [0.22, 0.34]$, `PolyIn(4)` or `ExpIn`):** Accelerates violently from `-0.25` to `+1.08` (overshoots impact by 8%).
3. **Impact Recoil / Settle ($t \in [0.34, 0.50]$, `SineInOut`):** Settles from `+1.08` to `1.00` (absorbs shock).
4. **Hydraulic Recovery ($t \in [0.50, 1.00]$, `CubicInOut`):** Smoothly retracts from `1.00` back to `0.00` (hissing steam release).

> **D1 Fix:** Calamity's signature `PiecewiseAnimation(float progress, params CurveSegment[] segments)` allocates a `CurveSegment[]` on the managed heap every tick it is called. In Cogpunk, store segments in `private static readonly CurveSegment[] StrikeCurve = [...]` and evaluate `PiecewiseAnimation(float progress, ReadOnlySpan<CurveSegment> segments)` with **zero allocations** and an `enum EasingKind : byte` switch instead of delegate pointers.

### 2.2 Second-order spring-damper dynamics (mechanical bounce, needles & recoil)

For reactive motion where the target $x(t)$ changes dynamically each tick (pressure gauge needles, turret tracking, floating drones, boss head lag, foliage hit impulses), second-order dynamics solve:

$$\ddot{y} + 2\zeta\omega \dot{y} + \omega^2 (y - x) = \zeta \omega r \dot{x}$$

Parameterized by three intuitive physical constants (with $\omega = 2\pi f$):
- **$f$ (Natural frequency, Hz):** Speed of oscillation/response (e.g., `1.5f` heavy boiler chassis, `4.0f` snappy brass gauge needle).
- **$\zeta$ (Damping ratio):**
  - $\zeta = 0$: Undamped harmonic oscillation.
  - $0.2 \le \zeta < 1.0$: **Underdamped**—overshoots and rings like a mechanical spring, lantern, or pressure needle (`0.35f`–`0.55f`).
  - $\zeta = 1.0$: **Critically damped**—fastest convergence with zero overshoot (camera tracking, smooth UI).
  - $\zeta > 1.0$: **Overdamped**—viscous, heavy hydraulic piston (`1.5f`–`2.5f`).
- **$r$ (Initial velocity response):** `r = 0` starts smoothly from rest; `r > 1` anticipates target movement; `r < 0` pulls back slightly (*automatic anticipation!*) before following $x(t)$.

Derived constants ($k_1 = \frac{\zeta}{\pi f}$, $k_2 = \frac{1}{(2\pi f)^2}$, $k_3 = \frac{r\zeta}{2\pi f}$) update in O(1) per tick ($\Delta t = \frac{1}{60}$):

```csharp
// D0 stability clamp: guarantees eigenvalues stay inside unit circle even if dt spikes
float k2Stable = MathF.Max(k2, MathF.Max(dt * dt * 0.5f + dt * k1 * 0.5f, dt * k1));
y += dt * yd;
yd += dt * (x + k3 * xd - y - k1 * yd) / k2Stable;
```

Always guard `MathSafety.IsFinite(y)` (D0 rule 5) and snap the final *rendered* draw offset with `DepthLayers.Snap` (D4) while keeping internal state `y, yd` continuous `float`s so sub-pixel momentum is never lost!

### 2.3 Inverse kinematics (Analytic 2-Bone, FABRIK & Damped CCD) + procedural gait

Decompiling `StarlightRiver.Core.Systems.ArmatureSystem.Arm` and `CalamityMod.InverseKinematics` shows three complementary solvers:

| Solver | Decompiled reference | Complexity | Best Cogpunk use case |
|---|---|---|---|
| **Analytic 2-Bone IK** (Law of Cosines) | Cogpunk `art/bosses/trashtr0m/rig.py` | $O(1)$ exact, 0 loops | Two-segment mech legs, crane booms, hydraulic arms, piston linkages |
| **FABRIK** (Forward & Backward Reaching) | `StarlightRiver.Arm.FabrikIKToPoint` | $4$–$12$ passes $\times N$ joints | Multi-jointed tentacles, whip-chains, flexible mechanical trunks |
| **Damped Angular CCD** (Cyclic Coordinate Descent) | `CalamityMod.InverseKinematics.CyclicCoordinateDescentUpdateRule` | $1$ pass $\times N$ joints/tick | Heavy articulated boss arms with strict per-joint hinge angle clamps |

- **Analytic 2-Bone IK Math ($L_1, L_2$, hip $P_0$, target $T$, knee flip $s \in \{-1, +1\}$):**
  - Clamp reach distance $d = \text{Clamp}(\|T - P_0\|, |L_1 - L_2| + 0.001, L_1 + L_2 - 0.001)$.
  - Base angle $\alpha = \text{atan2}(T_y - P_{0y}, T_x - P_{0x})$.
  - Interior shoulder offset $\beta = \arccos\!\left(\text{Clamp}\!\left(\frac{L_1^2 + d^2 - L_2^2}{2 L_1 d}, -1, 1\right)\right)$.
  - Shoulder angle $\theta_1 = \alpha + s \cdot \beta$; elbow position $P_1 = P_0 + L_1 (\cos\theta_1, \sin\theta_1)$; forearm angle $\theta_2 = \text{atan2}(T_y - P_{1y}, T_x - P_{1x})$.
- **Calamity's Damped CCD Insight (`CyclicCoordinateDescentUpdateRule`):**
  - Scales angular step by $\sqrt{\frac{i + 1}{N}}$ (where $i = 0$ is root, $N-1$ is tip) so outer wrist joints pivot faster than massive shoulder joints, and clamps each joint relative to its parent: `Clamp(rot[i], rot[i-1] - AngularDeviationLenience, rot[i-1] + AngularDeviationLenience)`.
- **Procedural Walker Gait (Zero Foot Slip):**
  1. Compute ideal foothold `idealFoot = hipWorld + new Vector2(restOffsetX + npc.velocity.X * leadTicks, maxLegReach)` snapped to the ground surface via `TileSafety` downward scan.
  2. Keep `plantedFootWorld` fixed in world space (`0 px` slip—matching Cogpunk's `art-direction.md` root-motion rule).
  3. Start a step (`stepTimer = 0..stepDuration`) when `Vector2.DistanceSquared(plantedFootWorld, idealFoot) > strideThresholdSq` **and** the opposite/adjacent leg group is currently grounded (biped phase gate or 6-leg alternating tripod gate).
  4. During swing ($u = \text{stepTimer} / \text{stepDuration}$), interpolate horizontally with `SmoothStep(u)` and lift vertically by `-MathF.Sin(MathF.PI * u) * stepLiftPx`.
  5. **Multiplayer (D2):** Because the gait is driven purely from synced `npc.position`, `npc.velocity`, or a deterministic tick counter seeded by `npc.whoAmI`, every client computes identical foot placements without extra packets.

### 2.4 Verlet integration chains (cables, hoses, lanterns, banners & vines)

Decompiled `StarlightRiver.Content.Physics.VerletChain`, `Luminance.Common.VerletIntergration.VerletSimulations`, and `CalamityMod.Physics.Rope` all implement **Position-Based Verlet + Jakobsen Relaxation**:

1. **Inertia + Forces Step (per free node $i$):**
   $$\mathbf{v}_i = (\mathbf{x}_i - \mathbf{x}_i^{\text{old}}) \cdot (1 - \text{damping}), \qquad \mathbf{x}_i^{\text{old}} = \mathbf{x}_i, \qquad \mathbf{x}_i \leftarrow \mathbf{x}_i + \text{Collide}(\mathbf{x}_i, \mathbf{v}_i + \mathbf{g} + \mathbf{f}_{\text{wind}} + \mathbf{f}_{\text{entity}})$$
   - `CalamityMod.Physics.Rope` zeroes tiny velocities (`LengthSq < 0.0004f`) so resting chains stop micro-jittering (essential for Cogpunk **D4 rule 17: no pixel crawl**!).
   - **Entity Brush (`CalamityMod.Physics.Rope.HandleEntityMovementResponse`):** Iterates `Main.ActivePlayers` (zero-alloc struct enumerator!); when `dist < 37f`, adds `player.velocity * GetLerpValue(37f, 10f, dist, true) / mass * 0.08f`.
2. **Distance Constraint Relaxation ($K$ iterations):**
   - For each segment $(i, i+1)$ with rest length $L$:
     $$\boldsymbol{\delta} = \text{SafeNormalize}(\mathbf{x}_i - \mathbf{x}_{i+1}) \cdot (\|\mathbf{x}_i - \mathbf{x}_{i+1}\| - L)$$
   - If neither node is pinned, push $\mathbf{x}_i \mathrel{-}= 0.5\boldsymbol{\delta}$ and $\mathbf{x}_{i+1} \mathrel{+}= 0.5\boldsymbol{\delta}$. If one node is pinned (`FixedInPlace`), apply the full $1.0\boldsymbol{\delta}$ to the unpinned node.
   - **Iteration budgets observed in mods:** Free-hanging banners (`RedBannerShortDummy`): `K = 2..6`; dangling hoses/ropes (`Calamity.Rope`): `K = 10`; dual-pinned catenary bridges/vines (`StarlightRiver.ChainDummy`): `K = 20..30` so sag stays taut.

### 2.5 Segmented follow-chains & keeping procedural motion on Cogpunk's 2× pixel grid (D4)

For mechanical worms, articulated tails, loongs, and exhaust plumes:
- **Follow-the-Leader + Traveling Wave:** Each segment $i \ge 1$ trails segment $i-1$ at fixed spacing $L$, plus a lateral normal offset that grows from `0` at the head to `maxAmp` at the tail:
  $$\mathbf{p}_i^{\text{vis}} = \mathbf{p}_i + \mathbf{n}_i \cdot A_{\max} \left(\frac{i}{N}\right)^{0.8} \sin(\omega t - \phi \cdot i)$$

**How to render IK, Verlet, and segmented chains with ZERO mixels (D4):**
1. **Rigid Mechanical Parts (Chains, Pistons, Limbs, Walkers) → Pre-Baked Multi-Heading Sheet:**
   - Have the Python art generator (`sculpt.py` / `rig.py`) render the link/limb at **16 or 24 discrete angles** (`15°` or `22.5°` steps, under D4 rule 22's `25°` max step!), lighting each angle from the top-left and running `selout` + despeckle per frame.
   - At runtime, pick `int frame = ((int)MathF.Round(angle / stepRad) % Count + Count) % Count`, snap the joint position with `DepthLayers.Snap(pos)`, and draw at **`rotation = 0f, scale = 1f`**. Every 2×2 art pixel stays crisp and unrotated!
2. **Flexible Continuous Shapes (Rubber Steam Hoses, Glowing Cables, Ribbons, Smoke Plumes) → Half-Res Pixelated Primitive Pass:**
   - Feed the Verlet/spline points into a `VertexStrip` inside a `Main.screenWidth / 2 × Main.screenHeight / 2` `RenderTarget2D` and composite at `scale = 2f` with `SamplerState.PointClamp` (§3.5). Smooth curves rasterize cleanly onto the exact 2×2 pixel grid of surrounding sprites.

---

## 3. Glowing outlines, rim lights, barriers & additive effects

### 3.1 The `new Color(r, g, b, 0)` premultiplied additive trick (zero `SpriteBatch` breaks!)

Decompiling both **vanilla `TileDrawing`** (`_martianGlow = new Color(b, b, b, 0)`, line 614) and **`StarlightRiver`** (`WindowSmallDummy.PostDraw`: `new Color(1f, 0.9f, 0.6f, 0f) * (0.4f + wave)`) reveals the single highest-value **D1** glow optimization in XNA/FNA:

- Vanilla's default `BlendState.AlphaBlend` uses **premultiplied alpha**:
  $$\text{Out}_{\text{RGB}} = \text{Src}_{\text{RGB}} \cdot 1 + \text{Dst}_{\text{RGB}} \cdot (1 - \text{Src}_{\text{A}})$$
- Inside `SpriteBatch`'s default shader, $\text{Src} = \text{Tex} \times \text{VertexColor}$.
- When `VertexColor = new Color(r, g, b, 0)` (or `color with { A = 0 }` multiplied by `float intensity`, since XNA's `Color * float` scales `R, G, B, A` and `0 * intensity == 0`):
  $$\text{Src}_{\text{A}} = \text{Tex}_{\text{A}} \cdot 0 = 0 \implies \text{Out}_{\text{RGB}} = \text{Tex}_{\text{RGB}} \cdot \text{VertexColor}_{\text{RGB}} + \text{Dst}_{\text{RGB}} \cdot 1$$
- **Result:** Pure additive glow **inside a standard `BlendState.AlphaBlend` batch with ZERO `SpriteBatch.End()` / `Begin()` state switches!**
- **Crucial Texture Requirement:** Because `Src.A` is forced to `0`, transparent pixels with non-zero RGB `(255, 255, 255, 0)` would add white boxes! The texture **must** have black `(0, 0, 0)` wherever unlit—which is *already* Cogpunk **D4 rule 9 & rule 21** (opaque gradients on black, or `_Glow` sheets with premultiplied `(0, 0, 0, 0)` empty pixels)!

### 3.2 Crisp 2px-snapped 4-tap & 8-tap pixel outlines & selective rim lights

Inspecting `StarlightRiver`'s `Outline.fx` and `Luminance`'s `MetaballEdgeShader.fx` shows how mods avoid blurry 1px sub-pixel outlines:

- **2px Art-Grid Texel Step:** Both shaders sample neighbors at **`±2.0` screen pixels** (`float2(±2, 0) / screenSize`), which equals **1 art pixel** in Terraria's 2× grid! (Or `±1.0 / targetSize` when run inside a half-resolution pixelation target.)
- **Branchless 4-Tap Edge Detection (`Luminance` `MetaballEdgeShader.fx`):**
  ```hlsl
  float4 baseColor = tex2D(s0, coords);
  float2 stepUV = float2(2.0, 2.0) / screenSize; // 1 art pixel = 2 screen px

  // Branchless outer-hull outline (draws outline on transparent pixels bordering opaque pixels):
  float neighborAlpha = saturate(
      tex2D(s0, coords + float2(-stepUV.x, 0)).a +
      tex2D(s0, coords + float2( stepUV.x, 0)).a +
      tex2D(s0, coords + float2(0, -stepUV.y)).a +
      tex2D(s0, coords + float2(0,  stepUV.y)).a);

  float isOuterEdge = (1.0 - step(0.01, baseColor.a)) * step(0.01, neighborAlpha);
  return baseColor + outlineColor * isOuterEdge;
  ```
  - **4-tap** (`(±2,0), (0,±2)`) produces clean pixel-perfect **non-diagonal** outlines (no fat L-corners—matching Cogpunk **D4 rule 4 & `cogpunk-pixel-art` §2**!). **8-tap** adds diagonals `(±2, ±2)` for heavy warning telegraphs or shields.
- **Directional Top-Left Rim-Light Variant (Cogpunk D4 Rule 3):**
  - Instead of outlining all 4 sides equally, tap *only* the top-left neighbor `coords + float2(-2.0, -2.0) / screenSize`: if `baseColor.a > 0.5` and `topLeftNeighbor.a < 0.01`, add a warm Brass/Ember/Aether highlight! That lights *only* the top-left silhouette edge of a sprite or boss phase, obeying Cogpunk's top-left light source.

### 3.3 Unified multi-part silhouette hull outlines & metaballs

If a multi-part boss (e.g., `DepthLayers` Far/Middle/Near arms + torso, or a worm boss) applies an outline shader per part, the near arm draws an ugly glowing outline *across the middle of the torso*. `StarlightRiver.Core.Systems.BarrierSystem.NPCBarrierGlow` and `Luminance`/`Calamity` `MetaballManager` solve this cleanly:

1. **Silhouette Stamping Pass (`OnPreDraw`):**
   - When `anyEntityNeedsHullOutline` is `true` (early-out when `false`!), bind `silhouetteTarget`, `Clear(Color.Transparent)`, and draw all parts of the entity/group into `silhouetteTarget` in one batch. Overlapping parts merge into a single alpha mask (`A = 1` everywhere inside the union, `A = 0` outside).
2. **Hull Outline / Barrier Composite Pass (`NPCBarrierGlow` + `NPCBarrier.fx`):**
   - Draw `silhouetteTarget` *behind* (or over) the entity layer with the 4-tap/8-tap hull shader (or 8 angular sprite offsets at radius `4f + sin(t)` in `BlendState.Additive`).
   - Notice `NPCBarrier.fx` multiplies `barrierColor` by `lightingOpacity` sampled from `LightingBuffer`, so energy barriers dim naturally in pitch-black caves or glow brighter near torches—or set a minimum floor `max(0.35, lightingOpacity)` so telegraphs remain readable in darkness (D3 fairness!).
   - Apply camera-delta translation `Matrix.CreateTranslation(new Vector3(-(Main.screenPosition - capturedScreenPos) * Main.GameViewMatrix.Zoom, 0f))` so the hull locks onto the live NPC draw position with zero lag.
3. **Metaballs (`Luminance` & `Calamity` `MetaballManager`):**
   - Overlapping soft circles/puffs (tar globs, oil, pressurized steam, toxic sludge) stamp into a layer `RenderTarget2D` with `SamplerState.PointClamp`.
   - `MetaballEdgeShader.fx` thresholds alpha, replaces the interior with a world-locked scrolling texture `tex2D(overlayTex, (coords + worldScreenOffset) * screenSize / layerSize)` (so the tar/steam texture stays anchored in the world instead of sliding with the camera!), and colors the 2px perimeter with `edgeColor`.

### 3.4 Energy shields, Fresnel distortion & separable downsampled bloom

- **Spherical Fresnel Bubble Shield (`CalamityMod` `RoverDriveShield.fx`, `ps_2_0`):**
  - Clips outside unit circle `length(uv - 0.5) * 2 > 1`.
  - Warps UVs outward near the rim (`pow(abs(uv - 0.5) * 2, blowUpPower)`) so scrolling noise wraps around a 3D sphere rather than sliding flat across a disc.
  - Adds a cheap 1-instruction fake Fresnel rim (`noiseColor += pow(distanceFromCenter, 6)`) and lerps `shieldColor` to `shieldEdgeColor` toward the perimeter.
  - *Compiler lesson noted directly in Calamity's source:* Adding a second `pow` + UV modulo pushed the shader past `ps_2_0`'s **64 arithmetic instruction limit**, forcing `ps_3_0`. Keep per-pixel math lean!
- **Downsampled Separable Ping-Pong Bloom (`LogSpiralLibrary` `BloomEffect.cs` vs `Calamity` `GaussianBloom.fx`):**
  - `Calamity`'s `GaussianBloom.fx` runs a nested 2D loop (`25`+ texture taps per pixel at full resolution), requiring `ps_3_0` and heavy fillrate.
  - `LogSpiralLibrary`'s `BloomEffect` downsamples bright pixels to `1/2` (`Render_Tiny`) or `1/4` (`Render_Tiniest`) resolution, ping-pongs **1D horizontal** and **1D vertical** 5-tap blur passes ($5 + 5 = 10$ taps at $1/16$ pixel count = **~40× cheaper**!), and composites additively.

### 3.5 Pixelated vertex strips & trails (`VertexStrip` & `PrimitivePixelationSystem`)

- **Vanilla `Terraria.Graphics.VertexStrip`:**
  - `PrepareStripWithProceduralPadding` automatically subdivides sharp bends (`abs(deltaAngle) / (pi / 12)`) with `Vector2.CatmullRom` splines so fast whip/slash arcs never kink into sharp polygons.
  - *D1 Note:* Reuse a single cached `VertexStrip` instance per projectile slot or renderer—never `new VertexStrip()` per frame, because its internal `_vertices`, `_indices`, and `_temporaryPositionsCache` grow once and stay pooled!
- **Perspective/Width UV Correction (`Luminance` `StandardPrimitiveShader.fx`):**
  - When a triangle strip tapers rapidly in width, GPU linear UV interpolation causes diagonal "bowtie" texture warping across quad diagonals. Luminance passes half-width $w$ in `TEXCOORD0.z`, pre-multiplies `v * w` on CPU, and divides in the shader (`(uv.y - 0.5) / uv.z + 0.5`) for distortion-free tapered slashes.
- **Half-Resolution Pixelation Pipeline (`Luminance` & `Calamity` `PrimitivePixelationSystem`):**
  - Notice `StarlightRiver.PixelationTarget` allocates *two* full-screen targets (`1.0x` then downscaled `0.5x`), wasting VRAM and bandwidth.
  - `Luminance` and `Calamity` allocate **one half-size target per draw layer (`Main.screenWidth / 2 × Main.screenHeight / 2`)**, render primitives directly at `0.5x` coordinates (via projection matrix scaled by `0.5f`), and blit the target back to the screen at `scale = 2f` using `SamplerState.PointClamp` and `Main.GameViewMatrix.TransformationMatrix`. Every curve, slash, and laser lands squarely on the 2×2 pixel grid!

---

## 4. Vegetation, small plants, interactive foliage & bioluminescence

### 4.1 Decompiled vanilla 1.4.4 `TileDrawing`: the 15 FPS trap vs 60 FPS `SpecialDraw`

Decompiling `Terraria.GameContent.Drawing.TileDrawing` (`Lines 474–522`, `7565–7579`, `9770–11135`) explains the #1 reason modded plants look choppy or offset:

1. **The 15 FPS Cached Tile Target Trap:**
   - Standard tiles—and everything drawn in `ModTile.PreDraw` / `ModTile.PostDraw` or registered with the legacy `AddSpecialLegacyPoint`—are rendered into Terraria's offscreen section `RenderTarget2D`s (`intoRenderTargets == true`). Those targets only redraw ~4–15 times per second (or on lighting updates) and shift coordinates by `new Vector2(Main.offScreenRange)` (`192 px`) when `!Main.drawToScreen`. Smooth 60 FPS wind rotation inside `PostDraw` stutters badly!
2. **Vanilla's 60 FPS Direct-to-Screen Foliage Passes (`PostDrawTiles(..., intoRenderTargets: false)`):**
   - During the tile scan (`intoRenderTargets || Lighting.UpdateEveryFrame`), `TileDrawing` records visible foliage tile coordinates into fixed arrays `_specialPositions[(int)TileCounterType]`.
   - Every single render frame (**60+ FPS**), `TileDrawing.PostDrawTiles` opens a screen-space `SpriteBatch` (`Main.Transform`, **zero `offScreenRange` offset**) and draws:
     - `DrawMultiTileVines()` (`TileCounterType.MultiTileVine` = 5)
     - `DrawMultiTileGrass()` (`TileCounterType.MultiTileGrass` = 4)
     - `DrawGrass()` (`TileCounterType.WindyGrass` = 3)
     - `DrawAnyDirectionalGrass()` (`TileCounterType.AnyDirectionalGrass` = 12)
     - `DrawVines()` / `DrawReverseVines()` (`Vine` = 0, `ReverseVine` = 9)
     - `DrawCustom(solidLayer)` (`CustomNonSolid` = 13, `CustomSolid` = 14 → invokes `ModTile.SpecialDraw(i, j, spriteBatch)` at full 60 FPS!)

**Three sanctioned tModLoader 1.4.4 hooks for 60 FPS modded plants:**
- **1×1 Short Plants / Grass (`AstralShortPlants`, `SulphurTentacleCorals`):** Simply set `TileID.Sets.SwaysInWindBasic[Type] = true;` in `SetStaticDefaults()`. Vanilla automatically skips cached tile drawing and renders the tile (plus any glowmask texture/color supplied through `TileDrawing.GetTileDrawData`) at 60 FPS in `DrawGrass()`, pivoting around bottom-center `(tileWidth / 2f, 16 - halfBrickHeight - tileTop)`.
- **Multi-Tile Bottom-Anchored Flora (`1×2`, `2×2`, `2×3` ferns, reeds, mushrooms) or Hanging Flora:** Override `PreDraw(int i, int j, SpriteBatch spriteBatch)`: if `TileObjectData.IsTopLeft(i, j)`, call `Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.MultiTileGrass)` (or `MultiTileVine`) and `return false` for *all* sub-tiles of the plant! Vanilla's `DrawMultiTileGrassInWind` draws the whole plant at 60 FPS with height-scaled wind (`num2 = 1f - (row + 1f) / sizeY`, `0.1f` on the bottom row) around bottom-center `(sizeX * 8f, sizeY * 16f)`.
- **Custom 60 FPS Pixel-Art Sway (`TileCounterType.CustomNonSolid` + `ModTile.SpecialDraw`):** Queue top-left in `PreDraw` (`AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomNonSolid); return false;`) and draw in `SpecialDraw(int i, int j, SpriteBatch spriteBatch)`. Note: in `SpecialDraw` invoked via `CustomNonSolid`, `Main.spriteBatch` is already running in direct screen space (`pos = new Vector2(i * 16, j * 16) - Main.screenPosition`, **no `Main.offScreenRange`!**—verify by checking `Main.drawToScreen` only if sharing helper code with `PostDraw`).

### 4.2 Exact vanilla wind & `WindGrid` entity-rustle math

Decompiled `TileDrawing` (`Lines 451–460`, `8719–8745`, `10094–10146`) and `WindGrid.cs`:

1. **Wind Counters (per 60 Hz update):**
   - Let $w = \text{GetLerpValue}(0.08, 1.2, |\text{Main.WindForVisuals}|, \text{true})$.
   - `_grassWindCounter += (1 + 4w) / 180.0`
   - `_sunflowerWindCounter += (1 + 5w) / 420.0`
   - `_vineWindCounter += (1 + 0.4w) / 120.0`
2. **Spatial Phase Wave (`GetWindCycle(x, y, windCounter)`):**
   $$\phi(x, y) = 0.5 x + 0.5 \lfloor y / 100 \rfloor, \qquad C(x, y) = \Big(0.5 \cos(2\pi \cdot \text{windCounter} + \phi) + \text{WindForVisuals}\Big) \cdot \text{GetLerpValue}(0.08, 0.18, |\text{WindForVisuals}|)$$
   - **Critical Underground Gotcha:** `GetWindCycle` returns **`0f` whenever `y >= Main.worldSurface`** (in non-remix worlds) or `!WallID.Sets.AllowsWind[tile.wall]`! Therefore, subterranean Cogpunk biomes (Foundry, Coghaven caverns, steam vents) get **zero ambient sway** from `GetWindCycle` unless driven by our own cavern-draft / steam-current wave!
3. **`WindGrid` Player Pass-Through Impulse:**
   - `WindGrid` maintains a modulo-toroidal array `WindCoord[screenTilesW, screenTilesH]` indexed by `[tileX % _width, tileY % _height]`.
   - Each tick, `ScanPlayers()` checks active on-screen players with non-zero velocity (guarded by `!player.velocity.HasNaNs()`) and stamps `_grid[tx % W, ty % H] = (Time: _gameTime, DirectionX: Sign(vel.X), DirectionY: Sign(vel.Y))` for every tile in `Collision.GetTilesIn(player.TopLeft, player.BottomRight)`.
   - **Single-tile grass rustle (`GetWindGridPush`, $T = 20$ ticks, $F = 0.35$):** Symmetric triangle pulse bending away in `directionX` for 10 ticks, then springing back to `0` over 10 ticks.
   - **Multi-tile damped harmonic rustle (`GetWindGridPushComplex`, $T = 60$ ticks, $F = 1.26$, `loops = 3`, `flipDirectionPerLoop = true`):** Oscillates back-and-forth **3 times** with linearly decaying amplitude $(3 - \text{loopIndex})$, creating a realistic leafy shiver after a player dashes through!
   - **Limitation:** Vanilla `WindGrid` ignores NPCs, projectiles, and weapon shockwaves.

### 4.3 Mod vegetation, Verlet vines & seamless clump rendering

- **Upward Buoyant Kelp Chains (`CalamityMod.Tiles.SunkenSea.SunkenKelp`):**
  - Anchors to sand below (`IsSupportedFromBelow`), grows upward (`j - 1`) in `RandomUpdate` up to `MaxChainLength = 18`, and dynamically re-frames `FrameBottom = 0`, `FrameMid = 18`, `FrameTop = 36` across 3 random horizontal X columns (`0, 18, 36`). Setting `TileID.Sets.ReverseVineThreads[Type] = true` lets vanilla's `DrawRisingVineStrip` sway the entire kelp stalk from its seabed root (`val += (angle - pi/2).ToRotationVector2() * 16f`)!
- **Oversized 1×2 Bioluminescent Flora (`CalamityMod` `SulphurTentacleCorals`):**
  - Uses `TileObjectData.Style1x2` with `SetDrawPositions`: `offsetY = -30; height = 48;` so a 48 px tall coral/plant sprite renders cleanly out of a compact 1×2 tile footprint, paired with style-dependent `ModifyLight`.
- **Verlet Catenary Vines + `WindGrid` Coupling (`StarlightRiver` `PhysicsChain` / `ChainVine` / `ChainDummy`):**
  - Spawns a client-local `VerletChain` between two anchor tiles (`constraintRepetitions = 30`, `drag = 1.01f`, `forceGravity = (0, 0.2f)`).
  - Every tick, each rope segment queries vanilla's `Main.instance.TilesRenderer.Wind.GetWindTime(segX / 16, segY / 16, 20, out int timeLeft, out int dirX, out int dirY)` and injects `new Vector2(dirX, dirY) * (timeLeft / 20f) * 2f + Vector2.UnitX * Main.windSpeedCurrent * (sagY / 180f)` directly into `posNow`! Players jumping through hanging vines physically bat them aside!
- **Seamless Overlapping Foliage Clumps via `BlendFunction.Max` (`StarlightRiver` `FoliageLayerSystem`):**
  - When drawing dense overlapping vine leaves or bush clusters, standard `AlphaBlend` draws each front leaf's dark ramp-0 outline *on top of* the bright lit interior of the leaf behind it, creating noisy dark seams.
  - `FoliageLayerSystem` solves this in two fast passes:
    1. **`DrawBlacks` (`BlendState.AlphaBlend`):** Draws every foliage `DrawData` tinted `Color.Black`, stamping a solid dark silhouette over the background.
    2. **`DrawReals` (`CeilBlend` with `ColorBlendFunction = BlendFunction.Max`):** Redraws the same list with real lit colors! On the outer perimeter (over `Color.Black`), `max(outlineRGB, 0) = outlineRGB` preserves the dark outline. Where two leaves overlap inside the clump, `max(darkOutline, brightLeaf) = brightLeaf` **automatically erases internal dark seams**, merging separate sprites into one cohesive pixel-art bush/vine clump (Cogpunk **D4 rule 7**)!
- **Bioluminescent Pulse & Spore Motes (`Lumishroom` & `JellyShroomDummy`):**
  - Desynchronize glowing flora across X/Y coordinates: `float pulse = 0.75f + 0.25f * MathF.Sin(time * 2.2f + i * 0.9f + j * 0.5f);` drawn with `new Color(r, g, b, 0) * pulse` so neighboring mushrooms breathe in an organic traveling wave rather than blinking in robotic unison.

### 4.4 Solving mixel rotation on small pixel-art plants (Cogpunk D4)

Rotating a 16×16 or 16×32 2× pixel-art plant by `0.08 rad` breaks the 2×2 pixel grid. Cogpunk has **three strict-D4 ways** to animate small plants at 60 FPS with **zero mixels**:

| Technique | Extra sheet space | Visual look | Best plant type |
|---|---|---|---|
| **A. Pre-baked 5-frame shear/bend strip** (`sculpt.py` poses `-2, -1, 0, +1, +2` art px) | 5× columns | **Highest quality:** selective outlines & top-left highlights stay crisp in every bend pose; `rotation = 0f` | Hero biome plants: Coghaven jade ferns, glowing bell-shrooms, brass-tube reeds |
| **B. 2px horizontal slice-shearing** (draw 2–4 horizontal `Rectangle` strips shifted by `Snap(...)`) | **0× (uses 1 static frame!)** | Clean 2×2 pixel-stepped bend; base stays 100% planted (`0 px` shift), upper rows step `±2 px` / `±4 px` | Common 1×1 / 1×2 grass tufts, small weeds, scrap-moss sprouts, copper-wire stalks |
| **C. Half-res `PixelatedCanvasSystem` pass** | 0× | Continuous Verlet/spline curves quantized to 2×2 screen grid via `PointClamp` | Long hanging catenary vines, kelp ribbons, swaying lantern cables |

**Method B (2px Slice-Shearing) exact formula (zero extra art, zero mixels, 60 FPS):**
For a plant cell of height `H` (e.g. `32 px` = 16 art rows) split into `S = 4` horizontal slices (`8 px` = 4 art rows tall each), given continuous tip deflection `tipPx` (from wind + `RustleGrid` spring):
- Slice $s \in [0..S-1]$ (from bottom $s=0$ to top $s=S-1$) has normalized height $h_s = \frac{s}{S - 1}$ (`0, 0.33, 0.67, 1.0`).
- Bending profile $\Delta x_s = \text{DepthLayers.Snap}(\text{tipPx} \cdot h_s^{1.5})$:
  - Bottom slice ($s = 0$): `0 px` (**roots never slide off the tile!**).
  - Mid slices ($s = 1, 2$): `0 px` or `±2 px`.
  - Top slice ($s = 3$): `0 px`, `±2 px`, or `±4 px`.
- Each slice draws with `rotation = 0f, scale = 1f` in the existing 60 FPS `SpecialDraw` `SpriteBatch`!

---

## 5. Cogpunk ready-to-build blueprints (`Core/Visuals/`)

All proposed systems live under `Cogpunk.Core.Visuals`, isolate GPU work behind `if (!Main.dedServ)` (**D2**), allocate **zero heap memory per tick/frame** (**D1**), guard every array bound, `NaN`, and GPU device state (**D0**), and preserve the **2×2 pixel grid** (**D4**).

```mermaid
flowchart TD
    subgraph PreDraw["Main.OnPreDraw (Before Backbuffer Bind — D0 Safe)"]
        RT["RenderTargetSystem<br/>(Resize & DeviceLost Guards)"]
        PIX["PixelatedCanvasSystem<br/>(w/2 x h/2 Layer Targets)"]
        LGT["ShaderLightSystem<br/>(w/2 x h/2 Light AccumTarget)"]
        SIL["SilhouetteOutlineSystem<br/>(Boss/Shield Hull Target)"]
        RT --> PIX & LGT & SIL
    end

    subgraph WorldDraw["Main.DoDraw (2x PointClamp Composites & Batch Draws)"]
        TILES["Vanilla TileTargets (15 FPS)<br/>Static Blocks Only"]
        FOL["FoliageSwaySystem (60 FPS)<br/>SpecialDraw + RustleGrid + CeilBlend"]
        ENT["DepthLayers + ProceduralMotion<br/>(SpringDamper, AnalyticIK, VerletPool)"]
        GLOW["Premultiplied Color(r,g,b,0)<br/>Zero-Break Additive Glows"]
    end

    PIX -->|"Scale 2f, PointClamp"| WorldDraw
    LGT -->|"1D Cogpunk Ramp LUT Shader"| WorldDraw
    SIL -->|"2px 4-Tap Hull / Rim Shader"| WorldDraw
```

### 5.1 `Core/Visuals/RenderTargetSystem.cs` & `ManagedTarget`

**Responsibility:** Central registry and lifecycle owner for all Cogpunk `RenderTarget2D` instances.
- **Fields:** Fixed `List<ManagedTarget>` registered during `Load()`; each `ManagedTarget` holds `Func<int, int, (int w, int h)> sizeFactory`, `RenderTarget2D target`, `int idleFrames`, `bool autoReleaseWhenIdle`.
- **D0 Guards:**
  - `IsReady => !Main.dedServ && target is { IsDisposed: false, IsContentLost: false } && target.Width > 0 && target.Height > 0;`
  - Subscribes to `Main.OnPreDraw += PreDrawTargets` and `Main.OnResolutionChanged += OnResolutionChanged`; both unsubscribed in `Unload()`, followed by `Main.QueueMainThreadAction` disposal of all targets.
  - Inside `PreDrawTargets`: caches `RenderTargetBinding[] prev = gd.GetRenderTargets()`, runs active target population callbacks inside a `try/finally` that *always* restores `gd.SetRenderTargets(prev)` so a shader/draw failure can never leave Terraria rendering into a mod target (**D0 rule 11/15**).
  - Clamps target dimensions to `Math.Max(2, w)` and `Math.Max(2, h)` so minimized `0×0` windows never throw `ArgumentOutOfRangeException`.

### 5.2 `Core/Visuals/PixelatedCanvasSystem.cs`

**Responsibility:** Half-resolution (`Main.screenWidth / 2 × Main.screenHeight / 2`) offscreen rendering for `VertexStrip` trails, soft particle arcs, rubber hoses, and shader effects so they snap to Cogpunk's 2× pixel grid (**D4 rule 21**).
- **Layers (`enum PixelLayer : byte`):** `UnderTiles`, `UnderNPCs`, `OverNPCs`, `OverProjectiles`, `OverPlayers`.
- **D1 Zero-Allocation Queueing:** Instead of `Luminance`'s per-frame `new List<...>()` or `Action` closure allocations, entities implement `IPixelatedDrawer` (or push a value-type `PixelDrawCommand` struct into a preallocated `PixelDrawCommand[512]` array per layer with an integer `count` reset to `0` each frame!).
- **Rendering:**
  - If `layerCount == 0`, skip `SetRenderTarget` and skip screen blit (`0.00 ms` idle cost).
  - When `layerCount > 0`, `OnPreDraw` binds the layer's `(w/2, h/2)` target, `Clear(Color.Transparent)`, sets a `0.5f` scale matrix, and draws all queued primitives/sprites.
  - At the corresponding draw hook, blits the target at `Vector2.Zero`, `scale: 2f`, `SamplerState.PointClamp`, `Main.GameViewMatrix.TransformationMatrix`.

### 5.3 `Core/Visuals/ShaderLightSystem.cs`

**Responsibility:** Dynamic steampunk point lights, angled brass spotlights, boiler furnace glow, and Coghaven bioluminescence with Cogpunk palette-ramp discipline.
- **Data Layout (D1):** Preallocated `private static LightStamp[] stamps = new LightStamp[256]; private static int stampCount;` where `readonly struct LightStamp` stores `(Vector2 WorldPos, Vector2 Scale, float Rotation, Color Tint, byte TextureKind, byte RampId)`.
- **API:** `ShaderLightSystem.AddPoint(Vector2 worldPos, float radiusPx, Color tint, byte rampId = RampEmber)` and `AddCone(Vector2 worldPos, float rotation, float lengthPx, float spread, Color tint, byte rampId = RampBrass)` called from client `AI` / `PostUpdate` (`if (!Main.dedServ)`).
- **Pass:** Populates `(w/2, h/2)` `lightTarget` in `BlendState.Additive` using cached radial/cone gradient textures, then composites over tiles/entities at `scale = 2f`, `PointClamp` using `CogpunkRampLight.fx` (`ps_2_0`, quantized 4–6 bands + 1D ramp LUT texture + premultiplied `alpha = 0` exposure output so dark outlines never wash out). Respects `CogpunkClientConfig` lighting toggle.

### 5.4 `Core/Visuals/SilhouetteOutlineSystem.cs`

**Responsibility:** Unified outer-hull outlines and top-left directional rim lights for multiplane `DepthLayers` bosses, shielded enemies, and artifact weapons.
- **Workflow:**
  1. Bosses/NPCs with active shields or phase rim-glows register into a preallocated `int[32]` NPC index buffer (`count` reset per frame).
  2. In `OnPreDraw`, stamps all parts of registered NPCs (`DepthLayers` Far/Middle/Near) into `hullTarget` and records `capturedScreenPos = Main.screenPosition`.
  3. Before/after `DrawNPCs`, composites `hullTarget` with `CogpunkHullOutline.fx` (`ps_2_0`):
     - `Pass OuterHull4Tap`: `±2px` cardinal texel taps for clean 1-art-pixel non-diagonal barrier outlines.
     - `Pass TopLeftRim`: `(-2px, -2px)` texel tap for selective top-left phase rim lighting (**D4 rule 3**).
     - Uses `Matrix.CreateTranslation(-(Main.screenPosition - capturedScreenPos))` for zero-lag tracking.

### 5.5 `Core/Visuals/ProceduralMotion.cs`

**Responsibility:** Pure-math, deterministic, allocation-free structs and static solvers usable on both client visuals and synced server/client rig functions:
1. **`struct SpringDamper1D` / `SpringDamper2D`:** Stores `(Position, Velocity, k1, k2, k3)`; `Step(target, targetVel, dt)` with `k2Stable` clamp and `MathSafety.IsFinite` fallback (**D0**).
2. **`readonly struct CurveSegment` & `PiecewiseCurve.Evaluate(float t, ReadOnlySpan<CurveSegment> segments)`:** Zero-alloc `ReadOnlySpan` evaluator with `enum EasingKind : byte` (`Linear`, `SineIn/Out/InOut`, `PolyIn/Out/InOut` degrees 2–5, `BackOut`, `ExpIn/Out`).
3. **`AnalyticIK2D.SolveTwoBone(Vector2 hip, Vector2 target, float len1, float len2, int bendSign, out Vector2 knee, out float rot1, out float rot2)`:** Exact $O(1)$ Law-of-Cosines solver with reach clamping and `NaN` protection.
4. **`struct WalkerFootState`:** Deterministic zero-slip planted-foot state machine (`PlantedWorld`, `StepStartWorld`, `StepTargetWorld`, `StepProgress`).
5. **`VerletChainPool`:** Preallocated flat struct array `VerletNode[2048]` sliced into fixed handles (`startIdx, count`) for hanging foundry chains, steam hoses, and Coghaven vines—zero `List<RopeSegment>` GC churn, `Collision.noSlopeCollision` support, and `0.02f` rest-sleep threshold (**D4 rule 17**).

### 5.6 `Core/Visuals/FoliageSwaySystem.cs`

**Responsibility:** 60 FPS interactive small plants, subterranean steam-draft sway, projectile/player/NPC pass-through rustling, and seamless vine clumps.
- **Toroidal `RustleGrid` (`64 × 64` struct array = `16 KB` static client memory, D1):**
  - Upgrades vanilla's player-only `WindGrid`: each client tick, scans on-screen `Main.ActivePlayers`, `Main.ActiveNPCs` (moving walkers), and flagged fast/explosive `Main.ActiveProjectiles` (plus steam vents!), writing `(uint Tick, sbyte ImpulseX, byte Strength)` into `grid[tileX & 63, tileY & 63]`.
  - `GetRustleAngle(int i, int j, int durationTicks = 45, int oscillations = 2)`: returns a damped sinusoidal kick $\theta_{\text{rustle}}(t) = A \cdot e^{-3.5 u} \sin(2\pi \cdot \text{osc} \cdot u)$ that rings smoothly and settles to exact `0`.
- **Underground Biome Draft:** Provides `GetBiomeDraft(int i, int j)` so underground Foundry heat convection and Coghaven cavern breezes gently sway flora even where vanilla's `GetWindCycle` returns `0f` (`y >= Main.worldSurface`).
- **D4 Mixel-Free Draw Helpers (called inside `ModTile.SpecialDraw` via `TileCounterType.CustomNonSolid`):**
  - `DrawPrebakedSway(SpriteBatch sb, Texture2D sheet, int i, int j, int styleCol, int frameWidth, int frameHeight, float deflectionArtPx, Color light, Texture2D glow = null, float glowPulse = 0f)`: maps deflection to pre-baked shear frame `0..4` (`rotation = 0f`) and draws optional `_Glow` in the same batch using `new Color(255, 255, 255, 0) * glowPulse` (**0 state switches!**).
  - `DrawSlicedShear(SpriteBatch sb, Texture2D sheet, Rectangle src, Vector2 bottomCenterScreen, float tipShiftPx, int slices, Color light)`: draws any static 1-frame plant in `2..4` horizontal strips snapped to `2 px` steps (`DepthLayers.Snap`) with `0 px` root slip and `rotation = 0f`.
- **Seamless Clump Pass (`CeilBlend`):** Preallocated `DrawData[512]` buffer for Verlet vines/bushes: Pass 1 stamps `Color.Black` in `AlphaBlend`, Pass 2 draws lit sprites with `ColorBlendFunction = BlendFunction.Max` to erase internal overlap outlines.

### 5.7 FNA / MojoShader HLSL survival rules (tModLoader 1.4.4)

tModLoader 1.4.4 uses **FNA + MojoShader** (cross-translating DirectX 9 `.fxc` bytecode to OpenGL/Vulkan/Metal/D3D11 at runtime). Every `.fx` file in `Assets/Effects/` must obey these constraints (**D0**):

1. **Shader Profiles:**
   - Default to **`vs_2_0` / `ps_2_0`** whenever possible: universally supported, fastest MojoShader translation. Hard limits: **64 arithmetic instructions** and **32 texture instructions** (watch `pow`, `sin/cos`, `atan2`, and unrolled loops—each expands to multiple ALU ops, as seen in Calamity's `RoverDriveShield.fx`).
   - Use **`vs_3_0` / `ps_3_0`** *only* when loops or >64 instructions are required (e.g., `MetaballEdgeShader.fx` or multi-sample blur). In `ps_3_0`, vertex/pixel interpolator declarations must match **in exact order and type**, and `POSITION0` in `ps_3_0` inputs must be declared as `SV_POSITION` or `VPOS` carefully per FNA's compiler (`compile vs_3_0` paired with `compile ps_3_0`).
2. **Sampler & Register Binding:**
   - `SpriteBatch` binds the drawn texture to **`register(s0)`** (`sampler uImage0 : register(s0);`).
   - Bind auxiliary textures (LUTs, noise maps, lighting buffers) explicitly to `register(s1)` / `register(s2)` (`GraphicsDevice.Textures[1] = lutTex; GraphicsDevice.SamplerStates[1] = SamplerState.PointClamp;`) rather than relying on named `texture` annotations alone, which MojoShader can reorder if unused in a branch.
3. **Avoid `tex2D` Inside Dynamic `if` Branches:**
   - `ps_2_0` forbids `tex2D` inside flow-control branches that depend on varying pixel values (because screen-space derivatives `ddx`/`ddy` are undefined on inactive pixels). Sample textures unconditionally at the top of the pixel shader, then select/mask with `step()`, `lerp()`, or `saturate()` (exactly as `Luminance`'s `MetaballEdgeShader.fx` does on lines 27–51!).
4. **Premultiplied Alpha Discipline:**
   - Whenever returning translucent or faded colors from a pixel shader drawn under `BlendState.AlphaBlend`, output `float4(rgb * alpha, alpha)` for normal opacity, or `float4(rgb * intensity, 0.0)` for pure additive glow. Returning `float4(rgb, alpha)` without multiplying `rgb * alpha` causes glowing halos to turn bright opaque pastel at low `alpha`!
5. **Dedicated Server Guard (`D0` / `D2`):**
   - Never call `ModContent.Request<Effect>(...)` or touch `Effect.Value` when `Main.dedServ` is `true`. Wrap all shader requests in `if (!Main.dedServ)` during `Load()` and null static references in `Unload()`.
