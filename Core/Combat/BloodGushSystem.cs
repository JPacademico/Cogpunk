using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Hooks;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.GameContent;
using Terraria.Graphics.Effects;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Combat
{
	/// <summary>
	/// Dynamic arterial blood gush and temporary surface/wall splatter decals for slow-motion flesh kills
	/// (<see cref="CritKillSlowMotion"/> / <see cref="KillSplatter"/>).
	/// <para>Fires a pressurized directional fountain of pooled blood droplets along the killing blow, tracks spawned
	/// flesh gore chunks so they trail droplets in flight and smear blood on impact, paints hit solid floors, walls,
	/// and ceilings (<see cref="PostDrawTiles"/>) as well as background walls (<see cref="RenderLayers.Walls"/>), and
	/// smoothly fades every stain out after several seconds. Client-only and zero-allocation.</para>
	/// </summary>
	public sealed class BloodGushSystem : ModSystem
	{
		private const string OverlayKey = "Cogpunk:WallBloodStains";
		private const string SplatterAssetPath = "Cogpunk/Assets/Effects/BloodSplatters";

		private const int MaxEmitters = 8;
		private const int MaxDroplets = 512;
		private const int MaxTileStains = 640;
		private const int MaxWallStains = 512;
		private const int MaxBleedingGores = 32;

		private const int StainCell = 16;
		private const int StainMinTicks = 300;   // 5.0 s minimum lifetime
		private const int StainMaxTicks = 450;   // 7.5 s maximum lifetime
		private const int StainFadeTicks = 90;   // smooth 1.5 s fade-out at end of life

		private enum TileFace : byte
		{
			FloorTop = 0,
			CeilingBottom = 1,
			WallLeft = 2,
			WallRight = 3,
		}

		private struct GushEmitter
		{
			public bool Active;
			public Vector2 Pos;
			public Vector2 Dir;
			public float Spread;
			public byte TicksLeft;
		}

		private struct Droplet
		{
			public bool Active;
			public Vector2 Pos;
			public Vector2 Vel;
			public ushort Age;
			public ushort MaxLife;
			public byte Size;         // 2 or 4 px
			public byte Shade;        // 0..3 into CrimsonColors
			public bool CanSplash;    // primary droplets can spawn 1 micro-bounce droplet on hard floor hit
		}

		private struct TileStain
		{
			public bool Active;
			public short TileX;
			public short TileY;
			public TileFace Face;
			public byte Variant;      // cell index 0..7 in BloodSplatters.png
			public byte Flip;         // 0 or 1 horizontal flip
			public ushort Age;
			public ushort MaxLife;
		}

		private struct WallStain
		{
			public bool Active;
			public short WallX;
			public short WallY;
			public byte Variant;      // cell index 8..15 in BloodSplatters.png
			public byte Flip;
			public ushort Age;
			public ushort MaxLife;
		}

		private struct BleedingGore
		{
			public bool Active;
			public Gore Ref;
			public int ExpectedType;
			public Vector2 LastPos;
			public ushort TicksLeft;
		}

		// Exact Crimson ramp shades from art/palettes/cogpunk.gpl
		private static readonly Color[] CrimsonColors = {
			new(206, 74, 56),   // Crimson 4 (wet arterial glint)
			new(168, 44, 42),   // Crimson 3 (bright arterial blood)
			new(126, 30, 36),   // Crimson 2 (deep blood)
			new(84, 20, 28),    // Crimson 1 (clotted shadow)
		};

		private static Asset<Texture2D> splatterSheet;

		private static readonly GushEmitter[] emitters = new GushEmitter[MaxEmitters];
		private static readonly Droplet[] droplets = new Droplet[MaxDroplets];
		private static readonly TileStain[] tileStains = new TileStain[MaxTileStains];
		private static readonly WallStain[] wallStains = new WallStain[MaxWallStains];
		private static readonly BleedingGore[] bleedingGores = new BleedingGore[MaxBleedingGores];

		private static int nextEmitter, nextDroplet, nextTileStain, nextWallStain, nextGore;
		private static int activeEmitters, activeDroplets, activeTileStains, activeWallStains, activeGores;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			if (ModContent.HasAsset(SplatterAssetPath)) {
				splatterSheet = ModContent.Request<Texture2D>(SplatterAssetPath);
			}
			SceneOverlayRegistry.Register(OverlayKey, new WallBloodOverlay());
		}

		public override void Unload() {
			SceneOverlayRegistry.Unregister(OverlayKey);
			splatterSheet = null;
			ClearAll();
		}

		public override void ClearWorld() => ClearAll();

		public override void OnWorldUnload() => ClearAll();

		private static void ClearAll() {
			Array.Clear(emitters, 0, emitters.Length);
			Array.Clear(droplets, 0, droplets.Length);
			Array.Clear(tileStains, 0, tileStains.Length);
			Array.Clear(wallStains, 0, wallStains.Length);
			Array.Clear(bleedingGores, 0, bleedingGores.Length);
			activeEmitters = activeDroplets = activeTileStains = activeWallStains = activeGores = 0;
			nextEmitter = nextDroplet = nextTileStain = nextWallStain = nextGore = 0;
		}

		/// <summary>Starts a pressurized directional blood gush and immediate close-wall arterial spray at <paramref name="at"/>.</summary>
		public static void TriggerGush(Vector2 at, Vector2 direction, float enemySize) {
			if (Main.dedServ || !MathSafety.IsFinite(at)) {
				return;
			}
			float density = CogpunkClientConfig.Instance?.EffectDensity ?? 1f;
			if (density <= 0.05f) {
				return;
			}
			bool reduced = density < 0.7f;
			Vector2 dir = MathSafety.IsFinite(direction) ? direction.SafeNormalize(Vector2.UnitX) : Vector2.UnitX;
			if (dir == Vector2.Zero) {
				dir = Vector2.UnitX;
			}
			float spread = MathHelper.Clamp(enemySize, 20f, 96f);

			// 1. Immediate high-pressure arterial burst + wide mist fan
			int burstCount = Math.Max(16, (int)MathF.Round(88f * density));
			for (int i = 0; i < burstCount; i++) {
				bool tightJet = i < (burstCount * 2) / 3;
				float cone = tightJet ? 0.42f : 1.05f;
				float speed = tightJet ? Main.rand.NextFloat(5.5f, 15.2f) : Main.rand.NextFloat(2.2f, 8.0f);
				Vector2 vel = dir.RotatedBy(Main.rand.NextFloat(-cone, cone)) * speed
					- Vector2.UnitY * Main.rand.NextFloat(0.8f, 3.4f);
				Vector2 spawnPos = at + Main.rand.NextVector2Circular(spread * 0.35f, spread * 0.35f);
				byte sz = (byte)(i % 3 == 0 ? 4 : 2);
				byte shade = (byte)(i % 5 == 0 ? 0 : (i % 2 == 0 ? 1 : 2));
				SpawnDroplet(spawnPos, vel, sz, shade, canSplash: tightJet && (i % 3 == 0), maxLife: (ushort)Main.rand.Next(55, 125));
			}

			// 2. Short sustained arterial spurt emitter so blood keeps fountaining across slow-motion frames
			if (!reduced) {
				ref GushEmitter em = ref emitters[nextEmitter];
				if (!em.Active) {
					activeEmitters++;
				}
				nextEmitter = (nextEmitter + 1) % MaxEmitters;
				em = new GushEmitter {
					Active = true,
					Pos = at,
					Dir = dir,
					Spread = spread * 0.28f,
					TicksLeft = 18,
				};
			}

			// 3. Immediate close-range wall arterial splash behind & slightly downstream of the kill
			int centerTx = (int)(at.X / 16f);
			int centerTy = (int)(at.Y / 16f);
			int wallTries = reduced ? 5 : 12;
			for (int k = 0; k < wallTries; k++) {
				float dist = Main.rand.NextFloat(-0.6f, 3.2f);
				Vector2 probe = at + dir.RotatedBy(Main.rand.NextFloat(-0.65f, 0.65f)) * (dist * 16f)
					+ Main.rand.NextVector2Circular(12f, 12f);
				int wx = (int)(probe.X / 16f);
				int wy = (int)(probe.Y / 16f);
				if (Math.Abs(wx - centerTx) <= 5 && Math.Abs(wy - centerTy) <= 4) {
					TryAddWallStain(wx, wy);
				}
			}
		}

		/// <summary>Registers a flesh gore chunk so it sheds blood droplets in flight and smears tiles/walls on impact.</summary>
		public static void TrackBleedingGore(Gore g) {
			if (Main.dedServ || g == null || !g.active) {
				return;
			}
			ref BleedingGore bg = ref bleedingGores[nextGore];
			if (!bg.Active) {
				activeGores++;
			}
			nextGore = (nextGore + 1) % MaxBleedingGores;
			bg = new BleedingGore {
				Active = true,
				Ref = g,
				ExpectedType = g.type,
				LastPos = g.position,
				TicksLeft = 135,
			};
		}

		private static void SpawnDroplet(Vector2 pos, Vector2 vel, byte size, byte shade, bool canSplash, ushort maxLife) {
			if (!MathSafety.IsFinite(pos) || !MathSafety.IsFinite(vel)) {
				return;
			}
			ref Droplet d = ref droplets[nextDroplet];
			if (!d.Active) {
				activeDroplets++;
			}
			nextDroplet = (nextDroplet + 1) % MaxDroplets;
			d = new Droplet {
				Active = true,
				Pos = pos,
				Vel = vel,
				Age = 0,
				MaxLife = maxLife,
				Size = size,
				Shade = shade,
				CanSplash = canSplash,
			};
		}

		private static void TryAddTileStain(int tx, int ty, TileFace face) {
			if (!TileSafety.TryGetTile(tx, ty, out Tile t, 2) || !t.HasUnactuatedTile || !Main.tileSolid[t.TileType]) {
				return;
			}
			// Avoid stacking more than 2 stains on the exact same tile face
			int existing = 0;
			for (int i = 0; i < MaxTileStains; i++) {
				if (tileStains[i].Active && tileStains[i].TileX == tx && tileStains[i].TileY == ty && tileStains[i].Face == face) {
					existing++;
					if (existing >= 2) {
						tileStains[i].Age = 0; // refresh wetness on repeated hits
						return;
					}
				}
			}

			byte variant = face switch {
				TileFace.FloorTop => (byte)Main.rand.Next(0, 4),
				TileFace.CeilingBottom => (byte)Main.rand.Next(4, 6),
				TileFace.WallLeft => 6,
				_ => 7,
			};

			ref TileStain s = ref tileStains[nextTileStain];
			if (!s.Active) {
				activeTileStains++;
			}
			nextTileStain = (nextTileStain + 1) % MaxTileStains;
			s = new TileStain {
				Active = true,
				TileX = (short)tx,
				TileY = (short)ty,
				Face = face,
				Variant = variant,
				Flip = (byte)(face is TileFace.FloorTop or TileFace.CeilingBottom ? Main.rand.Next(2) : 0),
				Age = 0,
				MaxLife = (ushort)Main.rand.Next(StainMinTicks, StainMaxTicks + 1),
			};
		}

		private static void TryAddWallStain(int wx, int wy) {
			if (!TileSafety.TryGetTile(wx, wy, out Tile t, 2) || t.WallType == WallID.None) {
				return;
			}
			if (t.HasUnactuatedTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
				return;
			}
			int existing = 0;
			for (int i = 0; i < MaxWallStains; i++) {
				if (wallStains[i].Active && wallStains[i].WallX == wx && wallStains[i].WallY == wy) {
					existing++;
					if (existing >= 2) {
						wallStains[i].Age = 0;
						return;
					}
				}
			}

			ref WallStain w = ref wallStains[nextWallStain];
			if (!w.Active) {
				activeWallStains++;
			}
			nextWallStain = (nextWallStain + 1) % MaxWallStains;
			w = new WallStain {
				Active = true,
				WallX = (short)wx,
				WallY = (short)wy,
				Variant = (byte)Main.rand.Next(8, 16),
				Flip = (byte)Main.rand.Next(2),
				Age = 0,
				MaxLife = (ushort)Main.rand.Next(StainMinTicks, StainMaxTicks + 1),
			};
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ) {
				return;
			}

			bool wantOverlay = activeWallStains > 0;
			if (wantOverlay && Overlays.Scene[OverlayKey] is { Mode: OverlayMode.Inactive }) {
				Overlays.Scene.Activate(OverlayKey);
			}
			else if (!wantOverlay && Overlays.Scene[OverlayKey] is { Mode: not OverlayMode.Inactive }) {
				Overlays.Scene.Deactivate(OverlayKey);
			}

			if (Main.gamePaused) {
				return;
			}

			if (activeEmitters > 0) {
				UpdateEmitters();
			}
			if (activeGores > 0) {
				UpdateBleedingGores();
			}
			if (activeDroplets > 0) {
				UpdateDroplets();
			}
			if (activeTileStains > 0) {
				UpdateTileStains();
			}
			if (activeWallStains > 0) {
				UpdateWallStains();
			}
		}

		private static void UpdateEmitters() {
			for (int i = 0; i < MaxEmitters; i++) {
				if (!emitters[i].Active) {
					continue;
				}
				ref GushEmitter em = ref emitters[i];
				if (!SlowMotion.ShouldUpdate(em.Pos)) {
					continue;
				}
				for (int k = 0; k < 4; k++) {
					Vector2 vel = em.Dir.RotatedBy(Main.rand.NextFloat(-0.48f, 0.48f)) * Main.rand.NextFloat(4.2f, 11.8f)
						- Vector2.UnitY * Main.rand.NextFloat(0.6f, 2.6f);
					Vector2 p = em.Pos + Main.rand.NextVector2Circular(em.Spread, em.Spread);
					SpawnDroplet(p, vel, (byte)(k == 0 ? 4 : 2), (byte)(k % 3), canSplash: k == 0, maxLife: (ushort)Main.rand.Next(50, 105));
				}
				if (--em.TicksLeft == 0) {
					em.Active = false;
					activeEmitters = Math.Max(0, activeEmitters - 1);
				}
			}
		}

		private static void UpdateBleedingGores() {
			for (int i = 0; i < MaxBleedingGores; i++) {
				if (!bleedingGores[i].Active) {
					continue;
				}
				ref BleedingGore bg = ref bleedingGores[i];
				Gore g = bg.Ref;
				if (g == null || !g.active || g.type != bg.ExpectedType || bg.TicksLeft == 0) {
					bg = default;
					activeGores = Math.Max(0, activeGores - 1);
					continue;
				}
				Vector2 center = g.position + new Vector2(6f, 6f);
				if (!SlowMotion.ShouldUpdate(center)) {
					continue;
				}
				bg.TicksLeft--;

				float speedSq = g.velocity.LengthSquared();
				int tx = (int)(center.X / 16f);
				int ty = (int)(center.Y / 16f);

				// Shed trailing arterial drops while flying through the air
				if (speedSq > 2.2f && Main.rand.NextBool(2)) {
					Vector2 dropVel = g.velocity * 0.35f + Main.rand.NextVector2Circular(1.1f, 1.1f);
					SpawnDroplet(center, dropVel, 2, (byte)Main.rand.Next(1, 3), canSplash: false, maxLife: 65);
				}

				// Occasional wall smear behind flying meaty chunks
				if (speedSq > 4.0f && Main.rand.NextBool(5)) {
					TryAddWallStain(tx, ty);
				}

				// Paint floor/walls when the gore chunk hits, bounces, or skids along solid blocks
				if (TileSafety.TryGetTile(tx, ty + 1, out Tile below, 2) && below.HasUnactuatedTile && Main.tileSolid[below.TileType]
					&& center.Y >= (ty + 1) * 16f - 10f) {
					TryAddTileStain(tx, ty + 1, TileFace.FloorTop);
					if (speedSq < 0.25f && bg.TicksLeft > 20) {
						bg.TicksLeft = 20; // stop smearing once settled still
					}
				}
				else if (Math.Abs(g.velocity.X) < 0.4f && Math.Abs(center.X - bg.LastPos.X) > 0.5f) {
					int sideX = center.X >= bg.LastPos.X ? tx + 1 : tx - 1;
					TryAddTileStain(sideX, ty, sideX > tx ? TileFace.WallLeft : TileFace.WallRight);
				}
				bg.LastPos = center;
			}
		}

		private static void UpdateDroplets() {
			for (int i = 0; i < MaxDroplets; i++) {
				if (!droplets[i].Active) {
					continue;
				}
				ref Droplet d = ref droplets[i];
				if (!SlowMotion.ShouldUpdate(d.Pos)) {
					continue;
				}
				if (++d.Age >= d.MaxLife) {
					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				d.Vel.X *= 0.986f;
				d.Vel.Y = Math.Min(d.Vel.Y + 0.28f, 12.5f);

				Vector2 prev = d.Pos;
				Vector2 next = prev + d.Vel;
				if (!MathSafety.IsFinite(next)) {
					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				int tx = (int)(next.X / 16f);
				int ty = (int)(next.Y / 16f);
				if (!TileSafety.TryGetTile(tx, ty, out Tile tile, 2)) {
					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				// Dissolve into water with a soft crimson cloud
				if (tile.LiquidAmount > 128) {
					if (Main.rand.NextBool(3) && SafeSpawn.TryNewDust(next, 2, 2, DustID.Blood, out Dust bd, 0f, 0f, 150, default, 0.85f)) {
						bd.velocity = d.Vel * 0.2f;
					}
					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				// Chance mid-spray to splat onto a background wall behind the trajectory
				if (d.Age >= 3 && tile.WallType != WallID.None && !(tile.HasUnactuatedTile && Main.tileSolid[tile.TileType])
					&& Main.rand.NextBool(14)) {
					TryAddWallStain(tx, ty);
					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				// Solid or platform collision -> paint exact hit face!
				bool hitSolid = tile.HasUnactuatedTile && Main.tileSolid[tile.TileType]
					&& (!Main.tileSolidTop[tile.TileType] || (d.Vel.Y > 0f && prev.Y <= ty * 16f + 2f));
				if (hitSolid) {
					int prevTx = (int)(prev.X / 16f);
					int prevTy = (int)(prev.Y / 16f);
					TileFace face;
					if (prevTy < ty) {
						face = TileFace.FloorTop;
					}
					else if (prevTy > ty && !Main.tileSolidTop[tile.TileType]) {
						face = TileFace.CeilingBottom;
					}
					else if (prevTx < tx && !Main.tileSolidTop[tile.TileType]) {
						face = TileFace.WallLeft;
					}
					else if (prevTx > tx && !Main.tileSolidTop[tile.TileType]) {
						face = TileFace.WallRight;
					}
					else {
						face = d.Vel.Y >= 0f ? TileFace.FloorTop : TileFace.CeilingBottom;
					}

					TryAddTileStain(tx, ty, face);
					if (tile.WallType != WallID.None && Main.rand.NextBool(3)) {
						TryAddWallStain(prevTx, prevTy);
					}

					// Secondary splash bead bouncing off hard floor/wall impact
					if (d.CanSplash && d.Vel.LengthSquared() > 18f) {
						Vector2 bounce = face is TileFace.FloorTop or TileFace.CeilingBottom
							? new Vector2(d.Vel.X * 0.4f + Main.rand.NextFloat(-1.8f, 1.8f), -Math.Abs(d.Vel.Y) * 0.32f)
							: new Vector2(-d.Vel.X * 0.32f, d.Vel.Y * 0.35f - 1.0f);
						SpawnDroplet(prev, bounce, 2, 2, canSplash: false, maxLife: 38);
					}

					d.Active = false;
					activeDroplets = Math.Max(0, activeDroplets - 1);
					continue;
				}

				d.Pos = next;
			}
		}

		private static void UpdateTileStains() {
			bool reduced = (CogpunkClientConfig.Instance?.EffectDensity ?? 1f) < 0.7f;
			for (int i = 0; i < MaxTileStains; i++) {
				if (!tileStains[i].Active) {
					continue;
				}
				ref TileStain s = ref tileStains[i];
				if (++s.Age >= s.MaxLife || !TileSafety.TryGetTile(s.TileX, s.TileY, out Tile t, 2)
					|| !t.HasUnactuatedTile || !Main.tileSolid[t.TileType]) {
					s.Active = false;
					activeTileStains = Math.Max(0, activeTileStains - 1);
					continue;
				}

				// Wet ceiling/wall stains occasionally drip a slow falling blood bead during their first 3 seconds
				if (!reduced && s.Age < 180 && s.Face != TileFace.FloorTop && Main.rand.NextBool(110)) {
					Vector2 dripAt = new(s.TileX * 16f + Main.rand.NextFloat(3f, 13f), s.TileY * 16f + 15f);
					SpawnDroplet(dripAt, new Vector2(0f, 0.6f), 2, 2, canSplash: false, maxLife: 90);
				}
			}
		}

		private static void UpdateWallStains() {
			for (int i = 0; i < MaxWallStains; i++) {
				if (!wallStains[i].Active) {
					continue;
				}
				ref WallStain w = ref wallStains[i];
				if (++w.Age >= w.MaxLife || !TileSafety.TryGetTile(w.WallX, w.WallY, out Tile t, 2) || t.WallType == WallID.None) {
					w.Active = false;
					activeWallStains = Math.Max(0, activeWallStains - 1);
				}
			}
		}

		private static float StainFade(ushort age, ushort maxLife) {
			int rem = maxLife - age;
			if (rem <= 0) {
				return 0f;
			}
			return rem < StainFadeTicks ? rem / (float)StainFadeTicks : 1f;
		}

		internal static void DrawWallStains(SpriteBatch sb) {
			if (Main.gameMenu || activeWallStains <= 0 || splatterSheet?.IsLoaded != true) {
				return;
			}
			Texture2D tex = splatterSheet.Value;
			int minTx = (int)(Main.screenPosition.X / 16f) - 1;
			int maxTx = (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + 1;
			int minTy = (int)(Main.screenPosition.Y / 16f) - 1;
			int maxTy = (int)((Main.screenPosition.Y + Main.screenHeight) / 16f) + 1;

			for (int i = 0; i < MaxWallStains; i++) {
				ref readonly WallStain w = ref wallStains[i];
				if (!w.Active || w.WallX < minTx || w.WallX > maxTx || w.WallY < minTy || w.WallY > maxTy) {
					continue;
				}
				if (!TileSafety.TryGetTile(w.WallX, w.WallY, out Tile t, 2) || t.WallType == WallID.None) {
					continue;
				}
				float fade = StainFade(w.Age, w.MaxLife);
				if (fade <= 0.01f) {
					continue;
				}
				float dry = MathHelper.Clamp(w.Age / (float)Math.Max((ushort)1, w.MaxLife), 0f, 1f);
				Color light = Lighting.GetColor(w.WallX, w.WallY);
				float darken = MathHelper.Lerp(0.92f, 0.65f, dry);
				Color tint = new Color(
					(int)(light.R * darken),
					(int)(light.G * darken * 0.88f),
					(int)(light.B * darken * 0.88f),
					255) * (fade * 0.90f);

				Rectangle src = new((w.Variant % 4) * StainCell, (w.Variant / 4) * StainCell, StainCell, StainCell);
				Vector2 pos = new(w.WallX * 16f - Main.screenPosition.X, w.WallY * 16f - Main.screenPosition.Y);
				pos = new Vector2(MathF.Floor(pos.X), MathF.Floor(pos.Y));
				SpriteEffects fx = w.Flip != 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
				sb.Draw(tex, pos, src, tint, 0f, Vector2.Zero, 1f, fx, 0f);
			}
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || Main.gameMenu || (activeTileStains <= 0 && activeDroplets <= 0)) {
				return;
			}

			SpriteBatch sb = Main.spriteBatch;
			sb.Begin(SpriteSortMode.Deferred, BlendState.AlphaBlend, SamplerState.PointClamp,
				DepthStencilState.None, Main.Rasterizer, null, Main.GameViewMatrix.TransformationMatrix);
			try {
				if (activeTileStains > 0 && splatterSheet?.IsLoaded == true) {
					DrawSolidTileStains(sb, splatterSheet.Value);
				}
				if (activeDroplets > 0) {
					DrawAirborneDroplets(sb, TextureAssets.MagicPixel.Value);
				}
			}
			finally {
				sb.End();
			}
		}

		private static void DrawSolidTileStains(SpriteBatch sb, Texture2D tex) {
			int minTx = (int)(Main.screenPosition.X / 16f) - 1;
			int maxTx = (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + 1;
			int minTy = (int)(Main.screenPosition.Y / 16f) - 1;
			int maxTy = (int)((Main.screenPosition.Y + Main.screenHeight) / 16f) + 1;

			for (int i = 0; i < MaxTileStains; i++) {
				ref readonly TileStain s = ref tileStains[i];
				if (!s.Active || s.TileX < minTx || s.TileX > maxTx || s.TileY < minTy || s.TileY > maxTy) {
					continue;
				}
				if (!TileSafety.TryGetTile(s.TileX, s.TileY, out Tile t, 2) || !t.HasUnactuatedTile || !Main.tileSolid[t.TileType]) {
					continue;
				}
				// Skip sloped tiles on incompatible faces so decals never poke into empty sloped corners
				if (t.Slope != SlopeType.Solid) {
					bool okSlope = (s.Face == TileFace.FloorTop && t.Slope is SlopeType.SlopeUpLeft or SlopeType.SlopeUpRight)
						|| (s.Face == TileFace.CeilingBottom && t.Slope is SlopeType.SlopeDownLeft or SlopeType.SlopeDownRight);
					if (!okSlope) {
						continue;
					}
				}

				float fade = StainFade(s.Age, s.MaxLife);
				if (fade <= 0.01f) {
					continue;
				}

				// Use the brighter of the tile and its exposed air neighbour so surface blood stays visible on dark solid stone
				int airX = s.TileX + (s.Face == TileFace.WallLeft ? -1 : s.Face == TileFace.WallRight ? 1 : 0);
				int airY = s.TileY + (s.Face == TileFace.FloorTop ? -1 : s.Face == TileFace.CeilingBottom ? 1 : 0);
				Color tileLight = Lighting.GetColor(s.TileX, s.TileY);
				Color airLight = TileSafety.InWorld(airX, airY, 1) ? Lighting.GetColor(airX, airY) : tileLight;
				byte lr = Math.Max(tileLight.R, airLight.R);
				byte lg = Math.Max(tileLight.G, airLight.G);
				byte lb = Math.Max(tileLight.B, airLight.B);

				float dry = MathHelper.Clamp(s.Age / (float)Math.Max((ushort)1, s.MaxLife), 0f, 1f);
				float darken = MathHelper.Lerp(1.0f, 0.72f, dry);
				Color tint = new Color((int)(lr * darken), (int)(lg * darken * 0.9f), (int)(lb * darken * 0.9f), 255) * (fade * 0.95f);

				int srcX = (s.Variant % 4) * StainCell;
				int srcY = (s.Variant / 4) * StainCell;
				int drawH = StainCell;
				int yShift = 0;
				if (t.IsHalfBlock) {
					if (s.Face != TileFace.FloorTop) {
						continue;
					}
					yShift = 8;
					drawH = 8;
				}
				else if (Main.tileSolidTop[t.TileType]) {
					if (s.Face != TileFace.FloorTop) {
						continue;
					}
					drawH = 6; // thin platform top
				}

				Rectangle src = new(srcX, srcY, StainCell, drawH);
				Vector2 pos = new(s.TileX * 16f - Main.screenPosition.X, s.TileY * 16f + yShift - Main.screenPosition.Y);
				pos = new Vector2(MathF.Floor(pos.X), MathF.Floor(pos.Y));
				SpriteEffects fx = s.Flip != 0 ? SpriteEffects.FlipHorizontally : SpriteEffects.None;
				sb.Draw(tex, pos, src, tint, 0f, Vector2.Zero, 1f, fx, 0f);
			}
		}

		private static void DrawAirborneDroplets(SpriteBatch sb, Texture2D pixel) {
			float sx0 = Main.screenPosition.X - 32f, sx1 = Main.screenPosition.X + Main.screenWidth + 32f;
			float sy0 = Main.screenPosition.Y - 32f, sy1 = Main.screenPosition.Y + Main.screenHeight + 32f;

			for (int i = 0; i < MaxDroplets; i++) {
				ref readonly Droplet d = ref droplets[i];
				if (!d.Active || d.Pos.X < sx0 || d.Pos.X > sx1 || d.Pos.Y < sy0 || d.Pos.Y > sy1) {
					continue;
				}
				float held = SlowMotion.HeldFraction(d.Pos);
				Vector2 world = d.Pos + d.Vel * held;
				int tx = (int)(world.X / 16f);
				int ty = (int)(world.Y / 16f);
				if (!TileSafety.InWorld(tx, ty, 1)) {
					continue;
				}

				Color baseCol = CrimsonColors[d.Shade & 3];
				Color light = Lighting.GetColor(tx, ty);
				float fade = d.MaxLife - d.Age < 14 ? (d.MaxLife - d.Age) / 14f : 1f;
				Color col = baseCol.MultiplyRGB(light) * fade;

				// Snap to 2x2 pixel-art grid; fast droplets draw a crisp 2-step directional streak
				int px = ((int)MathF.Round(world.X - Main.screenPosition.X)) & ~1;
				int py = ((int)MathF.Round(world.Y - Main.screenPosition.Y)) & ~1;
				int sz = d.Size;
				sb.Draw(pixel, new Rectangle(px, py, sz, sz), col);
				if (d.Vel.LengthSquared() > 20f) {
					int txPx = ((int)MathF.Round(world.X - d.Vel.X * 0.45f - Main.screenPosition.X)) & ~1;
					int tyPx = ((int)MathF.Round(world.Y - d.Vel.Y * 0.45f - Main.screenPosition.Y)) & ~1;
					sb.Draw(pixel, new Rectangle(txPx, tyPx, 2, 2), CrimsonColors[Math.Min(3, d.Shade + 1)].MultiplyRGB(light) * (fade * 0.85f));
				}
			}
		}

		private sealed class WallBloodOverlay : Overlay
		{
			public WallBloodOverlay() : base(EffectPriority.Medium, RenderLayers.Walls) { }

			public override void Update(GameTime gameTime) { }

			public override void Draw(SpriteBatch spriteBatch) {
				DrawWallStains(spriteBatch);
			}

			public override void Activate(Vector2 position, params object[] args) {
				Mode = OverlayMode.FadeIn;
			}

			public override void Deactivate(params object[] args) {
				Mode = OverlayMode.FadeOut;
			}

			public override bool IsVisible() => activeWallStains > 0;
		}
	}
}
