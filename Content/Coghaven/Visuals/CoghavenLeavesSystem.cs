using System;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Coghaven.Visuals
{
	/// <summary>
	/// Client-side falling cherry blossom leaf/petal ambient effect across Coghaven (0.6.0 visual quality update).
	/// Spawns fluttering sakura leaves from Coghaven's sakura canopies and the sky breeze, tumbling across 8 crisp
	/// pre-baked pixel-art frames without bitmap rotation mixels (D1: fixed struct pool, zero allocations; D0: bounds-checked).
	/// </summary>
	public sealed class CoghavenLeavesSystem : ModSystem
	{
		private const int MaxLeaves = 32;
		private const int MaxActiveLeaves = 16;
		private const int FrameCount = 8;
		private const int CellSize = 16;
		private const int SettleTicks = 40;

		private struct CherryLeaf
		{
			public bool Active;
			public Vector2 Pos;
			public float BaseVy;
			public float Phase;
			public float PhaseSpeed;
			public ushort Age;
			public ushort MaxLife;
			public ushort Settled;
			public byte FrameOffset;
			public bool FlipH;
		}

		private static Asset<Texture2D> leafTex;
		private static CherryLeaf[] leaves;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			leafTex = ModContent.Request<Texture2D>("Cogpunk/Content/Coghaven/Visuals/CherryLeaf");
			leaves = new CherryLeaf[MaxLeaves];
			On_Main.DrawInfernoRings += DrawLeaves;
		}

		public override void Unload() {
			if (!Main.dedServ) {
				On_Main.DrawInfernoRings -= DrawLeaves;
			}
			leafTex = null;
			leaves = null;
		}

		public override void ClearWorld() {
			if (leaves != null) {
				Array.Clear(leaves, 0, leaves.Length);
			}
		}

		public override void PostUpdateEverything() {
			if (Main.dedServ || Main.gamePaused || Main.gameMenu || leaves == null) {
				return;
			}

			Player me = Main.LocalPlayer;
			bool inCoghaven = me != null && me.active && (me.InModBiome<CoghavenBiome>() || IsNearCoghaven(me.Center));
			if (inCoghaven && CogpunkClientConfig.RollEffect()) {
				// Gentle, occasional sakura petals rather than a constant flurry
				if (Main.GameUpdateCount % 18 == 0 && Main.rand.NextBool(2)) {
					TrySpawnLeaf();
				}
			}

			float wind = MathHelper.Clamp(Main.windSpeedCurrent, -0.8f, 0.8f);
			for (int i = 0; i < MaxLeaves; i++) {
				if (!leaves[i].Active) {
					continue;
				}
				ref CherryLeaf lf = ref leaves[i];
				lf.Age++;
				if (lf.Age >= lf.MaxLife) {
					lf.Active = false;
					continue;
				}

				if (lf.Settled > 0) {
					lf.Settled++;
					if (lf.Settled >= SettleTicks) {
						lf.Active = false;
					}
					continue;
				}

				lf.Phase += lf.PhaseSpeed;
				float swayX = MathF.Sin(lf.Phase) * 0.95f + wind * 1.65f;
				float fallY = lf.BaseVy + MathF.Abs(MathF.Cos(lf.Phase)) * 0.32f;
				Vector2 next = lf.Pos + new Vector2(swayX, fallY);

				int tx = (int)(next.X / 16f);
				int ty = (int)((next.Y + 4f) / 16f);
				if (TileSafety.TryGetTile(tx, ty, out Tile ground, 2)) {
					if (ground.LiquidAmount > 64) {
						lf.Settled = 1; // floats briefly on the koi pond then fades
						continue;
					}
					if (ground.HasTile && !ground.IsActuated && (Main.tileSolid[ground.TileType] || Main.tileSolidTop[ground.TileType])) {
						lf.Pos.Y = ty * 16f - 3f;
						lf.Settled = 1;
						continue;
					}
				}
				lf.Pos = next;
			}
		}

		private static bool IsNearCoghaven(Vector2 pos) {
			if (!CoghavenSystem.Exists) {
				return false;
			}
			Rectangle zone = CoghavenSystem.Area;
			zone.Inflate(36, 28);
			return zone.Contains(pos.ToTileCoordinates());
		}

		private static void TrySpawnLeaf() {
			int slot = -1;
			int activeCount = 0;
			for (int i = 0; i < MaxLeaves; i++) {
				if (leaves[i].Active) {
					activeCount++;
				}
				else if (slot < 0) {
					slot = i;
				}
			}
			if (slot < 0 || activeCount >= MaxActiveLeaves) {
				return;
			}

			Vector2 spawnPos = default;
			bool foundCanopy = false;
			int sx0 = Math.Max(10, (int)(Main.screenPosition.X / 16f) - 8);
			int sx1 = Math.Min(Main.maxTilesX - 10, (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + 8);
			int sy0 = Math.Max(10, (int)(Main.screenPosition.Y / 16f) - 10);
			int sy1 = Math.Min(Main.maxTilesY - 10, (int)((Main.screenPosition.Y + Main.screenHeight) / 16f) + 4);

			// Sample up to 10 random spots on/above screen for a sakura or garden tree tile first
			for (int k = 0; k < 10; k++) {
				int tx = Main.rand.Next(sx0, Math.Max(sx0 + 1, sx1));
				int ty = Main.rand.Next(sy0, Math.Max(sy0 + 1, sy1));
				if (TileSafety.TryGetTile(tx, ty, out Tile t, 2) && t.HasTile
					&& (t.TileType == TileID.VanityTreeSakura || t.TileType == TileID.Trees)
					&& (!CoghavenSystem.Exists || CoghavenSystem.ContainsTile(new Point(tx, ty)))) {
					spawnPos = new Vector2(tx * 16f + Main.rand.NextFloat(-28f, 44f), ty * 16f - Main.rand.NextFloat(8f, 36f));
					foundCanopy = true;
					break;
				}
			}

			if (!foundCanopy) {
				float wind = Main.windSpeedCurrent;
				float rx = Main.screenPosition.X + Main.rand.NextFloat(-120f, Main.screenWidth + 120f) - wind * 140f;
				float ry = Main.screenPosition.Y - Main.rand.NextFloat(8f, 48f);
				if (CoghavenSystem.Exists && !IsNearCoghaven(new Vector2(rx, ry + 160f))) {
					return;
				}
				spawnPos = new Vector2(rx, ry);
			}

			// Skip spawning inside indoor palace walls
			Point spTile = spawnPos.ToTileCoordinates();
			if (TileSafety.TryGetTile(spTile.X, spTile.Y, out Tile cell, 2) && (cell.HasTile && Main.tileSolid[cell.TileType])) {
				return;
			}

			leaves[slot] = new CherryLeaf {
				Active = true,
				Pos = spawnPos,
				BaseVy = Main.rand.NextFloat(0.62f, 1.08f),
				Phase = Main.rand.NextFloat(MathHelper.TwoPi),
				PhaseSpeed = Main.rand.NextFloat(0.045f, 0.085f),
				Age = 0,
				MaxLife = (ushort)Main.rand.Next(260, 440),
				Settled = 0,
				FrameOffset = (byte)Main.rand.Next(FrameCount),
				FlipH = Main.rand.NextBool(),
			};
		}

		private static void DrawLeaves(On_Main.orig_DrawInfernoRings orig, Main self) {
			orig(self);

			if (Main.gameMenu || leaves == null || leafTex == null || !leafTex.IsLoaded) {
				return;
			}
			Texture2D tex = leafTex.Value;
			Vector2 origin = new(CellSize * 0.5f, CellSize * 0.5f);

			for (int i = 0; i < MaxLeaves; i++) {
				ref readonly CherryLeaf lf = ref leaves[i];
				if (!lf.Active) {
					continue;
				}
				Vector2 screenPos = lf.Pos - Main.screenPosition;
				if (screenPos.X < -32f || screenPos.X > Main.screenWidth + 32f || screenPos.Y < -32f || screenPos.Y > Main.screenHeight + 32f) {
					continue;
				}

				int frame = lf.Settled > 0
					? 5 // cupped resting petal
					: (lf.FrameOffset + lf.Age / 7) % FrameCount;
				float fadeIn = Math.Min(1f, lf.Age / 15f);
				float fadeOut = lf.Settled > 0
					? 1f - lf.Settled / (float)SettleTicks
					: Math.Min(1f, (lf.MaxLife - lf.Age) / 30f);
				float alpha = fadeIn * fadeOut;

				int tx = Math.Clamp((int)(lf.Pos.X / 16f), 1, Main.maxTilesX - 2);
				int ty = Math.Clamp((int)(lf.Pos.Y / 16f), 1, Main.maxTilesY - 2);
				Color light = Color.Lerp(Lighting.GetColor(tx, ty), Color.White, 0.35f) * alpha;

				Rectangle src = new(0, frame * CellSize, CellSize, CellSize);
				Vector2 snapped = new(MathF.Round(screenPos.X), MathF.Round(screenPos.Y));
				Main.spriteBatch.Draw(tex, snapped, src, light, 0f, origin, 1f,
					lf.FlipH ? SpriteEffects.FlipHorizontally : SpriteEffects.None, 0f);
			}
		}
	}
}
