using System;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Coghaven.Generation;
using Cogpunk.Content.Coghaven.Tiles;
using Cogpunk.Content.Foliage;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.Secrets;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Core.Configs;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Core.Visuals
{
	/// <summary>
	/// Deep shader dynamic lighting and illuminance system for Coghaven, Westworld (Old Brass Town), Fundamental Ruins,
	/// and the five Fundamental Stones.
	/// <para><b>Optimization (D1)</b>: Visible screen tiles are scanned at a throttled 6-tick cadence (or on large
	/// camera jumps) into a fixed preallocated struct cache (<see cref="MaxEmitters"/>, zero heap allocations). Every
	/// render frame submits a subtle biome shadow-depth pass followed by <b>one single batched</b>
	/// <c>SpriteBatch</c> pass running <c>Assets/Effects/DeepIlluminance.fxc</c>, encoding each emitter's lighting
	/// profile via atlas UV quadrants so zero per-object shader flushes occur.</para>
	/// </summary>
	public sealed class DeepIlluminanceSystem : ModSystem
	{
		public const byte ProfilePaperLantern = 0;
		public const byte ProfileMetalCone = 1;
		public const byte ProfileArcaneRune = 2;
		public const byte ProfileFloraDome = 3;

		public const int MaxEmitters = 384;
		private const int ScanIntervalTicks = 6;
		private const int OffscreenTileMargin = 8;

		private struct EmitterSpot
		{
			public float WorldX;
			public float WorldY;
			public float RadiusX;
			public float RadiusY;
			public byte R, G, B;
			public byte Profile;
			public float BaseIntensity;
			public float BreathSpeed;
			public float BreathAmp;
			public float Phase;
		}

		private static readonly EmitterSpot[] spots = new EmitterSpot[MaxEmitters];
		private static int spotCount;
		private static uint lastScanUpdate = uint.MaxValue;
		private static Vector2 lastScanScreenPos;

		private static Asset<Effect> illuminanceShader;
		private static Asset<Texture2D> atlasTex;
		private static Asset<Texture2D> shadowVignetteTex;

		private static int stoneTileType = -1;
		private static int glyphTileType = -1;
		private static int sealTileType = -1;
		private static int runeTileType = -1;
		private static int arenaRuneTileType = -1;
		private static int foliageTileType = -1;
		private static int turbineTileType = -1;

		public override void Load() {
			if (Main.dedServ) {
				return;
			}
			const string shaderPath = "Cogpunk/Assets/Effects/DeepIlluminance";
			const string atlasPath = "Cogpunk/Assets/Effects/IlluminanceAtlas";
			const string shadowPath = "Cogpunk/Assets/Effects/IlluminanceShadow";

			if (ModContent.HasAsset(shaderPath)) {
				illuminanceShader = ModContent.Request<Effect>(shaderPath);
			}
			if (ModContent.HasAsset(atlasPath)) {
				atlasTex = ModContent.Request<Texture2D>(atlasPath);
			}
			if (ModContent.HasAsset(shadowPath)) {
				shadowVignetteTex = ModContent.Request<Texture2D>(shadowPath);
			}
		}

		public override void PostSetupContent() {
			stoneTileType = ModContent.TileType<FundamentalStoneTile>();
			glyphTileType = ModContent.TileType<FundamentalGlyphTile>();
			sealTileType = ModContent.TileType<FundamentalSealTile>();
			runeTileType = ModContent.TileType<FundamentalRuneTile>();
			arenaRuneTileType = ModContent.TileType<FundamentalArenaRuneTile>();
			foliageTileType = ModContent.TileType<CogpunkFoliageTile>();
			turbineTileType = ModContent.TileType<LiftTurbineTile>();
		}

		public override void Unload() {
			illuminanceShader = null;
			atlasTex = null;
			shadowVignetteTex = null;
			spotCount = 0;
			lastScanUpdate = uint.MaxValue;
		}

		public override void OnWorldUnload() {
			spotCount = 0;
			lastScanUpdate = uint.MaxValue;
		}

		private static float CoghavenExposureFactor(Player player) {
			if (player != null && CoghavenSystem.Exists) {
				Point pt = player.Center.ToTileCoordinates();
				int surfaceRow = CoghavenSystem.Area.Bottom - CoghavenPass.BaseDepth;
				if (pt.Y > surfaceRow + 2) {
					return 1.0f; // Inside the underground Jade Vault
				}
			}
			if (!Main.dayTime) {
				return 1.0f;
			}
			// Softly present in daytime interiors, deeper at dawn & dusk
			float dayProgress = (float)(Main.time / Main.dayLength);
			float edge = MathF.Abs(dayProgress - 0.5f) * 2f; // 1 at sunrise/sunset, 0 at noon
			return 0.56f + 0.44f * edge * edge;
		}

		public override void PostDrawTiles() {
			if (Main.dedServ || Main.gameMenu || atlasTex?.IsLoaded != true) {
				return;
			}
			float density = CogpunkClientConfig.Instance?.EffectDensity ?? 1f;
			if (density <= 0.01f || Main.screenWidth <= 0 || Main.screenHeight <= 0) {
				return;
			}

			uint now = Main.GameUpdateCount;
			if (lastScanUpdate == uint.MaxValue
				|| now - lastScanUpdate >= ScanIntervalTicks
				|| Vector2.DistanceSquared(Main.screenPosition, lastScanScreenPos) > 48f * 48f) {
				RebuildVisibleEmitters();
				lastScanUpdate = now;
				lastScanScreenPos = Main.screenPosition;
			}

			DrawBiomeShadowDepth(density);

			if (spotCount <= 0) {
				return;
			}

			bool reduceFlash = CogpunkClientConfig.Instance?.ReduceFlashing ?? false;
			float time = reduceFlash ? 0f : Main.GlobalTimeWrappedHourly;
			float exposure = MathHelper.Clamp(0.65f + 0.35f * density, 0.25f, 1.15f);

			Effect fx = illuminanceShader?.IsLoaded == true ? illuminanceShader.Value : null;
			if (fx != null) {
				fx.Parameters["uTime"]?.SetValue(time);
				fx.Parameters["uExposure"]?.SetValue(exposure);
			}

			SpriteBatch sb = Main.spriteBatch;
			Texture2D atlas = atlasTex.Value;
			bool began = false;
			try {
				sb.Begin(
					SpriteSortMode.Deferred,
					BlendState.Additive,
					SamplerState.LinearClamp,
					DepthStencilState.None,
					Main.Rasterizer,
					fx,
					Main.GameViewMatrix.TransformationMatrix);
				began = true;

				for (int i = 0; i < spotCount; i++) {
					ref readonly EmitterSpot s = ref spots[i];
					float sx = s.WorldX - Main.screenPosition.X;
					float sy = s.WorldY - Main.screenPosition.Y;
					if (sx < -s.RadiusX || sy < -s.RadiusY || sx > Main.screenWidth + s.RadiusX || sy > Main.screenHeight + s.RadiusY) {
						continue;
					}

					float breath = reduceFlash || s.BreathAmp <= 0f
						? 1f
						: 1f + s.BreathAmp * MathF.Sin(time * s.BreathSpeed + s.Phase);
					float alpha = Math.Clamp(s.BaseIntensity * breath * (fx == null ? 0.55f * exposure : 1f), 0f, 1f);
					if (alpha <= 0.01f) {
						continue;
					}

					Rectangle src = new(s.Profile * 64 + 1, 1, 62, 62);
					Rectangle dst = new(
						(int)MathF.Round(sx - s.RadiusX),
						(int)MathF.Round(sy - s.RadiusY),
						Math.Max(4, (int)MathF.Round(s.RadiusX * 2f)),
						Math.Max(4, (int)MathF.Round(s.RadiusY * 2f)));
					Color col = new(s.R, s.G, s.B, (int)MathF.Round(alpha * 255f));
					sb.Draw(atlas, dst, src, col);
				}
			}
			finally {
				if (began) {
					sb.End();
				}
			}
		}

		private static void DrawBiomeShadowDepth(float density) {
			if (shadowVignetteTex?.IsLoaded != true) {
				return;
			}
			Player me = Main.LocalPlayer;
			if (me == null || !me.active) {
				return;
			}

			Color shadowTint = default;
			float strength = 0f;
			if (FundamentalRuinsSystem.Contains(me.Center)) {
				shadowTint = new Color(6, 12, 26);
				strength = 0.24f;
			}
			else if (OldBrassTownSystem.Contains(me.Center)) {
				shadowTint = new Color(20, 12, 6);
				strength = 0.20f;
			}
			else if (CoghavenSystem.Contains(me.Center)) {
				float nightFactor = CoghavenExposureFactor(me);
				if (nightFactor > 0.65f) {
					shadowTint = new Color(8, 18, 22);
					strength = 0.16f * ((nightFactor - 0.65f) / 0.35f);
				}
			}

			strength *= Math.Min(1f, density);
			if (strength <= 0.01f) {
				return;
			}

			SpriteBatch sb = Main.spriteBatch;
			bool began = false;
			try {
				sb.Begin(
					SpriteSortMode.Deferred,
					BlendState.AlphaBlend,
					SamplerState.LinearClamp,
					DepthStencilState.None,
					RasterizerState.CullNone);
				began = true;
				sb.Draw(
					shadowVignetteTex.Value,
					new Rectangle(0, 0, Main.screenWidth, Main.screenHeight),
					shadowTint * strength);
			}
			finally {
				if (began) {
					sb.End();
				}
			}
		}

		private static void AddSpot(
			float worldX, float worldY, float rx, float ry,
			byte r, byte g, byte b, byte profile,
			float intensity, float breathSpeed = 2.0f, float breathAmp = 0.08f, float phase = 0f) {
			if (spotCount >= MaxEmitters || intensity <= 0.01f) {
				return;
			}
			spots[spotCount++] = new EmitterSpot {
				WorldX = worldX,
				WorldY = worldY,
				RadiusX = rx,
				RadiusY = ry,
				R = r,
				G = g,
				B = b,
				Profile = profile,
				BaseIntensity = intensity,
				BreathSpeed = breathSpeed,
				BreathAmp = breathAmp,
				Phase = phase,
			};
		}

		private static void RebuildVisibleEmitters() {
			spotCount = 0;
			int minX = Math.Max(TileSafety.EditMargin, (int)(Main.screenPosition.X / 16f) - OffscreenTileMargin);
			int maxX = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, (int)((Main.screenPosition.X + Main.screenWidth) / 16f) + OffscreenTileMargin);
			int minY = Math.Max(TileSafety.EditMargin, (int)(Main.screenPosition.Y / 16f) - OffscreenTileMargin);
			int maxY = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, (int)((Main.screenPosition.Y + Main.screenHeight) / 16f) + OffscreenTileMargin);

			float coghavenScale = CoghavenExposureFactor(Main.LocalPlayer);

			bool hasCoghaven = CoghavenSystem.Exists;
			Rectangle coghavenRect = CoghavenSystem.Area;
			if (hasCoghaven) {
				coghavenRect.Inflate(CoghavenSystem.BiomeMargin, CoghavenSystem.BiomeMargin);
			}

			bool hasWestworld = OldBrassTownSystem.Exists;
			Rectangle westRect = OldBrassTownSystem.Area;

			// Sealed Gate cutscene surge (single wide arcane glow centered on the gate slab)
			if (FundamentalRuinsSystem.HasGate && !FundamentalRuinsSystem.GateOpen) {
				float charge = FundamentalRuinsSystem.CutsceneGateCharge;
				if (charge > 0.01f) {
					Vector2 gc = FundamentalRuinsSystem.GateWorldCenter;
					AddSpot(gc.X, gc.Y, 136f + 44f * charge, 92f + 36f * charge,
						138, 195, 255, ProfileArcaneRune, 0.48f + 0.50f * charge, 6.0f, 0.06f, 0f);
				}
			}

			for (int x = minX; x <= maxX && spotCount < MaxEmitters; x++) {
				for (int y = minY; y <= maxY && spotCount < MaxEmitters; y++) {
					Tile tile = Main.tile[x, y];
					if (!tile.HasTile) {
						continue;
					}

					int type = tile.TileType;
					short fx = tile.TileFrameX;
					short fy = tile.TileFrameY;

					// 1. Fundamental Stones (all 5 across the world)
					if (type == stoneTileType) {
						if (fx % FundamentalStoneTile.StyleWidth == 0 && fy == 0) {
							int style = Math.Clamp(fx / FundamentalStoneTile.StyleWidth, 0, FundamentalStones.Count - 1);
							bool awake = FundamentalStoneAwakening.Awake(style);
							float flare = awake ? 0f : FundamentalStoneAwakening.Flare(style);
							bool sealedNow = FundamentalStones.Sealed(style);
							float cx = x * 16f + 32f;
							float cy = y * 16f + 42f;

							if (awake || flare > 0.05f) {
								float w = awake ? 1f : flare;
								AddSpot(cx, cy, 112f, 132f, 255, 206, 88, ProfileArcaneRune, 0.62f * w, 1.57f, 0.12f, style * 1.3f);
							}
							if (!awake && flare < 0.95f) {
								float w = 1f - flare;
								AddSpot(cx, cy, 102f, 124f, 92, 166, 255, ProfileArcaneRune, (sealedNow ? 0.60f : 0.52f) * w, 1.57f, 0.12f, style * 1.3f);
								if (sealedNow) {
									AddSpot(cx, cy - 6f, 84f, 98f, 148, 136, 255, ProfilePaperLantern, 0.30f * w, 2.4f, 0.14f, x * 0.31f);
								}
							}
						}
						continue;
					}

					// 2. Fundamental Ruins Puzzle Rune Glyphs (2x3)
					if (type == glyphTileType) {
						if (fx % FundamentalGlyphTile.StyleWidth == 0 && fy == 0) {
							int style = Math.Clamp(fx / FundamentalGlyphTile.StyleWidth, 0, FundamentalRuinsSystem.GlyphCount - 1);
							bool lit = FundamentalRuinsSystem.GlyphLit(style);
							bool nextUp = !lit && FundamentalRuinsSystem.CanLightNow(style);
							float cx = x * 16f + 16f;
							float cy = y * 16f + 24f;
							if (lit) {
								AddSpot(cx, cy, 92f, 110f, 118, 182, 255, ProfileArcaneRune, 0.64f, 1.6f, 0.12f, style);
							}
							else if (nextUp) {
								AddSpot(cx, cy, 66f, 80f, 96, 158, 255, ProfileArcaneRune, 0.42f, 3.1f, 0.22f, style * 2.1f);
							}
							else {
								AddSpot(cx, cy, 46f, 56f, 76, 118, 224, ProfileArcaneRune, 0.22f, 2.2f, 0.15f, style * 2.1f);
							}
						}
						continue;
					}

					// 3. Fundamental Ruins Sealed Gate sockets (9x3)
					if (type == sealTileType) {
						int col = fx / 18;
						int row = fy / 18;
						if (row == FundamentalSealTile.SocketRow) {
							for (int sIdx = 0; sIdx < FundamentalSealTile.SocketColumns.Length; sIdx++) {
								if (FundamentalSealTile.SocketColumns[sIdx] == col) {
									bool lit = FundamentalRuinsSystem.GlyphLit(sIdx);
									AddSpot(x * 16f + 8f, y * 16f + 8f, lit ? 54f : 30f, lit ? 60f : 34f,
										128, 168, 255, ProfileArcaneRune, lit ? 0.64f : 0.20f, 1.6f, 0.12f, sIdx);
									break;
								}
							}
						}
						continue;
					}

					// 4. Fundamental Ruins Rune Bricks & Arena Rune Bricks (1x1)
					if (type == runeTileType || type == arenaRuneTileType) {
						AddSpot(x * 16f + 8f, y * 16f + 8f, 38f, 42f,
							82, 152, 255, ProfileArcaneRune, 0.38f, 1.2f, 0.18f, (x + y) * 0.35f);
						continue;
					}

					// 5. Thematic Foliage (Ruins & Coghaven bioluminescent variants)
					if (type == foliageTileType) {
						int biome = fy / 18;
						if (biome == CogpunkFoliageTile.BiomeRuins || biome == CogpunkFoliageTile.BiomeCoghaven) {
							int stage = Math.Clamp((fx / 18) / 2, 0, 2);
							float stMult = stage == 0 ? 0.52f : (stage == 1 ? 0.78f : 1.0f);
							if (biome == CogpunkFoliageTile.BiomeRuins) {
								AddSpot(x * 16f + 8f, y * 16f + 10f, 34f * stMult + 8f, 32f * stMult + 8f,
									84, 202, 255, ProfileFloraDome, 0.48f * stMult, 2.2f, 0.12f, x * 0.7f + y * 0.3f);
							}
							else {
								AddSpot(x * 16f + 8f, y * 16f + 10f, 30f * stMult + 8f, 28f * stMult + 8f,
									104, 232, 174, ProfileFloraDome, 0.40f * stMult * coghavenScale, 2.2f, 0.12f, x * 0.7f + y * 0.3f);
							}
						}
						continue;
					}

					// 6. Coghaven Lift Turbines (6x3)
					if (type == turbineTileType) {
						if (fx == 0 && fy == 0) {
							AddSpot(x * 16f + 48f, y * 16f + 36f, 84f, 64f,
								96, 226, 184, ProfilePaperLantern, 0.52f * coghavenScale, 3.2f, 0.08f, x * 0.25f);
						}
						continue;
					}

					bool inCoghaven = hasCoghaven && coghavenRect.Contains(x, y);
					bool inWestworld = hasWestworld && westRect.Contains(x, y);
					if (!inCoghaven && !inWestworld) {
						continue;
					}

					// 7. Coghaven Paper Lanterns & Dynasty Light Fixtures
					if (inCoghaven) {
						if (type == TileID.ChineseLanterns && fx == 0 && fy % 36 == 0) {
							AddSpot(x * 16f + 16f, y * 16f + 16f, 68f, 64f,
								255, 174, 102, ProfilePaperLantern, 0.68f * coghavenScale, 2.8f, 0.07f, x * 0.4f);
						}
						else if (type == TileID.HangingLanterns && fx == 0 && fy % 36 == 0) {
							AddSpot(x * 16f + 8f, y * 16f + 20f, 56f, 54f,
								255, 186, 114, ProfilePaperLantern, 0.58f * coghavenScale, 2.9f, 0.07f, x * 0.5f);
						}
						else if (type == TileID.Chandeliers && fx == 18 && fy % 54 == 18) {
							AddSpot(x * 16f + 8f, y * 16f + 8f, 86f, 72f,
								255, 184, 110, ProfilePaperLantern, 0.70f * coghavenScale, 2.5f, 0.06f, x * 0.3f);
						}
						else if (type == TileID.Candelabras && fx == 0 && fy % 36 == 0) {
							AddSpot(x * 16f + 16f, y * 16f + 10f, 54f, 50f,
								255, 190, 116, ProfilePaperLantern, 0.54f * coghavenScale, 3.1f, 0.08f, x * 0.4f);
						}
						else if (type == TileID.Lamps && fx == 0 && fy % 54 == 0) {
							AddSpot(x * 16f + 8f, y * 16f + 10f, 56f, 54f,
								255, 186, 112, ProfilePaperLantern, 0.56f * coghavenScale, 2.7f, 0.07f, x * 0.45f);
						}
					}

					// 8. Westworld (Old Brass Town) Hooded Metal Lights, Street Lampposts & Porch Torches
					if (inWestworld) {
						if (type == TileID.HangingLanterns && fx == 0 && fy % 36 == 0) {
							// Bulb at p.y = -0.36 inside radiusY = 68 -> center.Y = bulbY + 0.36 * 68
							float bulbY = y * 16f + 20f;
							AddSpot(x * 16f + 8f, bulbY + 0.36f * 68f, 60f, 68f,
								255, 196, 98, ProfileMetalCone, 0.68f, 3.6f, 0.06f, x * 0.53f + y * 0.2f);
						}
						else if (type == TileID.Lampposts && fx == 0 && fy == 0) {
							float bulbY = y * 16f + 12f;
							AddSpot(x * 16f + 8f, bulbY + 0.36f * 92f, 76f, 92f,
								255, 206, 112, ProfileMetalCone, 0.78f, 3.2f, 0.05f, x * 0.37f);
						}
						else if (type == TileID.Torches && fx < 66) {
							AddSpot(x * 16f + 8f, y * 16f + 8f, 42f, 42f,
								255, 174, 84, ProfilePaperLantern, 0.44f, 4.4f, 0.09f, x * 0.6f + y * 0.4f);
						}
					}
				}
			}
		}
	}

	/// <summary>
	/// Enriches vanilla tile LightMap bounce colors for Coghaven's Paper Lanterns and Westworld's Metal Lights so
	/// surrounding timber, lacquer, and sandstone receive warm color-graded bounce light matching the shader cones.
	/// </summary>
	public sealed class DeepIlluminanceGlobalTile : GlobalTile
	{
		public override void SetStaticDefaults() {
			Main.tileLighted[TileID.ChineseLanterns] = true;
			Main.tileLighted[TileID.HangingLanterns] = true;
			Main.tileLighted[TileID.Lampposts] = true;
		}

		public override void ModifyLight(int i, int j, int type, ref float r, ref float g, ref float b) {
			if (type != TileID.ChineseLanterns && type != TileID.HangingLanterns && type != TileID.Lampposts) {
				return;
			}
			Tile tile = Main.tile[i, j];
			if (CoghavenSystem.Exists && CoghavenSystem.ContainsTile(new Point(i, j))) {
				if ((type == TileID.ChineseLanterns && tile.TileFrameX < 36)
					|| (type == TileID.HangingLanterns && tile.TileFrameX < 18)) {
					r = Math.Max(r, 1.02f);
					g = Math.Max(g, 0.68f);
					b = Math.Max(b, 0.42f);
				}
			}
			else if (OldBrassTownSystem.Exists && OldBrassTownSystem.Area.Contains(i, j)) {
				if ((type == TileID.HangingLanterns && tile.TileFrameX < 18)
					|| (type == TileID.Lampposts && tile.TileFrameX < 18 && tile.TileFrameY < 36)) {
					r = Math.Max(r, 1.05f);
					g = Math.Max(g, 0.78f);
					b = Math.Max(b, 0.38f);
				}
			}
		}
	}
}
