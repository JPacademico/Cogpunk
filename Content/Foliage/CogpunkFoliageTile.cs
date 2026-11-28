using System;
using Cogpunk.Content.Coghaven.Tiles;
using Cogpunk.Content.OldBrassTown.Tiles;
using Cogpunk.Content.Scrap.Tiles;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Templates;
using Cogpunk.Core.Visuals;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Content;
using Terraria;
using Terraria.DataStructures;
using Terraria.GameContent.Drawing;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Foliage
{
	/// <summary>
	/// Thematic small ambient foliage across Cogpunk's four biomes (0.6.0 visual quality update):
	/// <list type="bullet">
	/// <item><see cref="BiomeJunkyard"/> (0): Coppercoil Sprout (oxidized verdigris &amp; coiled copper wire)</item>
	/// <item><see cref="BiomeCoghaven"/> (1): Jade-Blossom Sprig (sakura-jade blossoms, softly glowing in the dark)</item>
	/// <item><see cref="BiomeWestworld"/> (2): Brass-Thorn Scrub (arid sage &amp; tarnished brass spines)</item>
	/// <item><see cref="BiomeRuins"/> (3): Aether-Rune Frond (sunken sea-fern with bioluminescent spore pearls)</item>
	/// </list>
	/// Three growth stages (<c>0..2</c>, two silhouettes each) that naturally mature via <see cref="RandomUpdate"/>,
	/// rendered at 60 FPS via <see cref="SpecialDraw"/> using 5 pre-baked pixel-art lean frames driven by
	/// <see cref="FoliageSwaySystem"/> (wind + entity pass-through sway, zero mixels).
	/// </summary>
	public sealed class CogpunkFoliageTile : CogpunkTile
	{
		public const int BiomeJunkyard = 0;
		public const int BiomeCoghaven = 1;
		public const int BiomeWestworld = 2;
		public const int BiomeRuins = 3;

		public const int CellSize = 24;
		public const int LeanFrames = 5;

		private static Asset<Texture2D> swaySheet, glowSheet;

		public override void SetStaticDefaults() {
			Main.tileFrameImportant[Type] = true;
			Main.tileCut[Type] = true;
			Main.tileNoFail[Type] = true;
			Main.tileNoAttach[Type] = true;
			Main.tileLighted[Type] = true;
			Main.tileLavaDeath[Type] = true;
			TileID.Sets.ReplaceTileBreakUp[Type] = true;
			TileID.Sets.IgnoredInHouseScore[Type] = true;
			TileID.Sets.IgnoredByGrowingSaplings[Type] = true;
			TileID.Sets.BreakableWhenPlacing[Type] = true;
			TileID.Sets.SwaysInWindBasic[Type] = false;

			HitSound = SoundID.Grass;
			DustType = DustID.Grass;

			AddMapEntry(new Color(71, 145, 126));

			if (!Main.dedServ) {
				swaySheet = ModContent.Request<Texture2D>("Cogpunk/Content/Foliage/CogpunkFoliageSheet");
				glowSheet = ModContent.Request<Texture2D>("Cogpunk/Content/Foliage/CogpunkFoliageSheet_Glow");
			}
		}

		public override void Unload() {
			swaySheet = glowSheet = null;
		}

		public static int DustForBiome(int biome) => biome switch {
			BiomeJunkyard => DustID.Copper,
			BiomeCoghaven => DustID.GemEmerald,
			BiomeWestworld => DustID.OasisCactus,
			_ => DustID.DungeonWater,
		};

		public override bool CreateDust(int i, int j, ref int type) {
			Tile t = Main.tile[i, j];
			type = DustForBiome(Math.Clamp(t.TileFrameY / 18, 0, 3));
			return true;
		}

		public override void NumDust(int i, int j, bool fail, ref int num) {
			num = fail ? 1 : 3;
		}

		/// <summary> stays rooted only while a solid, unsloped anchor block remains directly underneath. </summary>
		public override bool TileFrame(int i, int j, ref bool resetFrame, ref bool noBreak) {
			if (!HasValidGround(i, j)) {
				WorldGen.KillTile(i, j);
			}
			return false;
		}

		private static bool HasValidGround(int i, int j) {
			if (!TileSafety.TryGetTile(i, j + 1, out Tile below, 1) || !below.HasTile || below.IsActuated || below.IsHalfBlock || below.Slope != SlopeType.Solid) {
				return false;
			}
			return Main.tileSolid[below.TileType] && !Main.tileSolidTop[below.TileType];
		}

		/// <summary>Server/SP: sprouts advance through the 3 growth stages and occasionally seed an empty nearby tile.</summary>
		public override void RandomUpdate(int i, int j) {
			if (Main.netMode == NetmodeID.MultiplayerClient || !TileSafety.TryGetTile(i, j, out Tile tile, TileSafety.EditMargin) || !tile.HasTile) {
				return;
			}
			int col = Math.Clamp(tile.TileFrameX / 18, 0, 5);
			int stage = col / 2;
			int variant = col % 2;
			int biome = Math.Clamp(tile.TileFrameY / 18, 0, 3);

			if (stage < 2 && WorldGen.genRand.NextBool(7)) {
				tile.TileFrameX = (short)(((stage + 1) * 2 + variant) * 18);
				if (Main.netMode == NetmodeID.Server) {
					NetMessage.SendTileSquare(-1, i, j, 1);
				}
				return;
			}

			// Mature plants occasionally drop a new Stage-0 sprout nearby if uncrowded
			if (stage == 2 && WorldGen.genRand.NextBool(36)) {
				int nx = i + WorldGen.genRand.Next(-2, 3);
				int ny = j + WorldGen.genRand.Next(-1, 2);
				if ((nx != i || ny != j) && CanPlaceFoliageAt(nx, ny, biome) && !HasNearbyFoliage(nx, ny, 1)) {
					PlaceDirect(nx, ny, biome, stage: 0, WorldGen.genRand.Next(2));
					if (Main.netMode == NetmodeID.Server) {
						NetMessage.SendTileSquare(-1, nx, ny, 1);
					}
				}
			}
		}

		/// <summary>Coghaven and Fundamental Ruins foliage emit a subtle, atmospheric dark-glow.</summary>
		public override void ModifyLight(int i, int j, ref float r, ref float g, ref float b) {
			Tile tile = Main.tile[i, j];
			int biome = tile.TileFrameY / 18;
			if (biome != BiomeCoghaven && biome != BiomeRuins) {
				return;
			}
			int stage = Math.Clamp((tile.TileFrameX / 18) / 2, 0, 2);
			float stageMult = stage == 0 ? 0.45f : (stage == 1 ? 0.75f : 1.0f);
			float pulse = 0.88f + 0.12f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.2f + i * 0.7f + j * 0.3f);
			float s = stageMult * pulse;

			if (biome == BiomeCoghaven) {
				r = Math.Max(r, 0.16f * s);
				g = Math.Max(g, 0.25f * s);
				b = Math.Max(b, 0.19f * s);
			}
			else {
				r = Math.Max(r, 0.13f * s);
				g = Math.Max(g, 0.21f * s);
				b = Math.Max(b, 0.30f * s);
			}
		}

		public override bool PreDraw(int i, int j, SpriteBatch spriteBatch) {
			Main.instance.TilesRenderer.AddSpecialPoint(i, j, TileDrawing.TileCounterType.CustomNonSolid);
			return false;
		}

		public override void SpecialDraw(int i, int j, SpriteBatch spriteBatch) {
			if (swaySheet == null || !swaySheet.IsLoaded || !TileSafety.TryGetTile(i, j, out Tile tile, 1) || !tile.HasTile) {
				return;
			}

			int col = Math.Clamp(tile.TileFrameX / 18, 0, 5);
			int biome = Math.Clamp(tile.TileFrameY / 18, 0, 3);
			int row = biome * 6 + col;
			int leanFrame = FoliageSwaySystem.GetLeanFrame(i, j, biome);

			Rectangle src = new(leanFrame * CellSize, row * CellSize, CellSize, CellSize);
			Vector2 offScreen = Main.drawToScreen ? Vector2.Zero : new Vector2(Main.offScreenRange, Main.offScreenRange);
			// Cell is 24x24, bottom of plant sits flush with bottom of tile (j * 16 + 16)
			Vector2 drawPos = new Vector2(i * 16 - 4, j * 16 - 8) - Main.screenPosition + offScreen;

			Color light = Lighting.GetColor(i, j);
			spriteBatch.Draw(swaySheet.Value, drawPos, src, light, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);

			if ((biome == BiomeCoghaven || biome == BiomeRuins) && glowSheet != null && glowSheet.IsLoaded) {
				float pulse = 0.50f + 0.14f * MathF.Sin(Main.GlobalTimeWrappedHourly * 2.5f + i * 0.6f);
				Color glowCol = biome == BiomeCoghaven
					? new Color(215, 240, 220, 0) * pulse
					: new Color(185, 215, 255, 0) * pulse;
				spriteBatch.Draw(glowSheet.Value, drawPos, src, glowCol, 0f, Vector2.Zero, 1f, SpriteEffects.None, 0f);
			}
		}

		// --- Worldgen & Retrofit placement helpers -------------------------------------------------------------------

		public static bool CanPlaceFoliageAt(int x, int y, int biome) {
			if (!TileSafety.TryGetTile(x, y, out Tile cell, TileSafety.EditMargin) || cell.HasTile || cell.LiquidAmount > 0) {
				return false;
			}
			if (!TileSafety.TryGetTile(x, y + 1, out Tile below, TileSafety.EditMargin) || !below.HasTile || below.IsActuated || below.IsHalfBlock || below.Slope != SlopeType.Solid) {
				return false;
			}
			ushort gt = below.TileType;
			return biome switch {
				BiomeJunkyard => gt == TileID.Sand || gt == ModContent.TileType<RustedScrapTile>(),
				BiomeCoghaven => gt == TileID.Grass || gt == ModContent.TileType<PalaceFlagstoneTile>(),
				BiomeWestworld => gt == ModContent.TileType<BrassSandstoneTile>() || (gt == ModContent.TileType<WeatheredPlankTile>() && cell.WallType != ModContent.WallType<OldBrassTown.Walls.WeatheredPlankWallTile>()),
				BiomeRuins => gt == ModContent.TileType<FundamentalBrickTile>() || gt == ModContent.TileType<FundamentalCoralTile>()
					|| gt == ModContent.TileType<FundamentalRuneTile>() || gt == ModContent.TileType<FundamentalArenaBrickTile>(),
				_ => false,
			};
		}

		public static bool HasNearbyFoliage(int x, int y, int radius) {
			ushort myType = (ushort)ModContent.TileType<CogpunkFoliageTile>();
			for (int dx = -radius; dx <= radius; dx++) {
				for (int dy = -1; dy <= 1; dy++) {
					if (TileSafety.TryGetTile(x + dx, y + dy, out Tile t, TileSafety.EditMargin) && t.HasTile && t.TileType == myType) {
						return true;
					}
				}
			}
			return false;
		}

		public static void PlaceDirect(int x, int y, int biome, int stage, int variant) {
			if (!TileSafety.TryGetTile(x, y, out Tile cell, TileSafety.EditMargin)) {
				return;
			}
			cell.HasTile = true;
			cell.TileType = (ushort)ModContent.TileType<CogpunkFoliageTile>();
			cell.TileFrameX = (short)((Math.Clamp(stage, 0, 2) * 2 + (variant & 1)) * 18);
			cell.TileFrameY = (short)(Math.Clamp(biome, 0, 3) * 18);
			cell.Slope = SlopeType.Solid;
			cell.IsHalfBlock = false;
			cell.IsActuated = false;
		}

		/// <summary>Seeds varied growth stages (<c>0..2</c>) across a biome rectangle during worldgen or one-time retrofit.</summary>
		public static int SeedArea(Rectangle bounds, int biome, int chanceDenominator) {
			int placed = 0;
			int x0 = Math.Max(TileSafety.EditMargin, bounds.Left);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 1, bounds.Right);
			int y0 = Math.Max(TileSafety.EditMargin, bounds.Top);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, bounds.Bottom);
			for (int x = x0; x < x1; x++) {
				for (int y = y0; y < y1; y++) {
					if (!CanPlaceFoliageAt(x, y, biome) || HasNearbyFoliage(x, y, 1)) {
						continue;
					}
					if (!WorldGen.genRand.NextBool(chanceDenominator)) {
						continue;
					}
					int roll = WorldGen.genRand.Next(10);
					int stage = roll < 2 ? 0 : (roll < 6 ? 1 : 2);
					PlaceDirect(x, y, biome, stage, WorldGen.genRand.Next(2));
					placed++;
				}
			}
			return placed;
		}
	}
}
