using System;
using Cogpunk.Content.Coghaven;
using Cogpunk.Content.Junkyard;
using Cogpunk.Content.OldBrassTown;
using Cogpunk.Content.OldBrassTown.Walls;
using Cogpunk.Content.Secrets;
using Cogpunk.Content.Secrets.Ruins.Walls;
using Cogpunk.Core.Safety;
using Cogpunk.Core.Systems;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Foliage
{
	/// <summary>
	/// One-time per-world visual upgrade (<c>VisualUpdate060</c> flag in <see cref="WorldFlagSystem"/>) so worlds created
	/// before 0.6.0 automatically gain:
	/// <list type="number">
	/// <item>Thematic small foliage across the Junkyard, Coghaven, Westworld, and the Fundamental Ruins.</item>
	/// <item>Open cavern sky vistas above Westworld's street (keeping a natural 3-tile sandstone wall border round the rock
	/// shell and leaving every building's plank interior wall intact) and arched window bays between fluted pillars in the
	/// Fundamental Ruins so <see cref="Core.Visuals.UndergroundVistaSystem"/> shines through in existing worlds too.</item>
	/// </list>
	/// Also called at the end of each biome's worldgen pass so newly generated worlds share the exact same rules.
	/// </summary>
	public sealed class BiomeVisualRetrofitSystem : ModSystem
	{
		private static int flagId = -1;

		public override void Load() {
			flagId = WorldFlagSystem.Register("VisualUpdate060");
		}

		public static void MarkAppliedInNewWorld() {
			if (flagId >= 0) {
				WorldFlagSystem.Flag(flagId) = true;
			}
		}

		public override void PostWorldLoad() {
			if (Main.netMode == NetmodeID.MultiplayerClient || WorldFlagSystem.Get(flagId)) {
				return;
			}

			int foliageTotal = 0;
			if (JunkyardSystem.Exists) {
				foliageTotal += CogpunkFoliageTile.SeedArea(JunkyardSystem.SurfaceArea, CogpunkFoliageTile.BiomeJunkyard, chanceDenominator: 4);
			}
			if (CoghavenSystem.Exists) {
				foliageTotal += CogpunkFoliageTile.SeedArea(CoghavenSystem.Area, CogpunkFoliageTile.BiomeCoghaven, chanceDenominator: 3);
			}
			if (OldBrassTownSystem.Exists) {
				OpenWestworldCavernSky(OldBrassTownSystem.Area);
				foliageTotal += CogpunkFoliageTile.SeedArea(OldBrassTownSystem.Area, CogpunkFoliageTile.BiomeWestworld, chanceDenominator: 4);
			}
			if (FundamentalRuinsSystem.Exists) {
				OpenRuinsWindowBays(FundamentalRuinsSystem.Area);
				foliageTotal += CogpunkFoliageTile.SeedArea(FundamentalRuinsSystem.Area, CogpunkFoliageTile.BiomeRuins, chanceDenominator: 4);
			}

			WorldFlagSystem.Flag(flagId) = true;
			SafeLog.Info("Visuals.Retrofit060", $"Applied 0.6.0 biome foliage ({foliageTotal} plants) and cavern vista openings.");
		}

		/// <summary>Clears interior <see cref="BrassSandstoneWallTile"/> air tiles at least 3 tiles away from solid cavern rock
		/// so the subterranean canyon vista shows behind Westworld's buildings while preserving rock-edge framing and all
		/// indoor <see cref="WeatheredPlankWallTile"/> walls.</summary>
		public static void OpenWestworldCavernSky(Rectangle area) {
			ushort cavWall = (ushort)ModContent.WallType<BrassSandstoneWallTile>();
			int x0 = Math.Max(TileSafety.EditMargin + 3, area.Left + 3);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 4, area.Right - 3);
			int y0 = Math.Max(TileSafety.EditMargin + 3, area.Top + 3);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 4, area.Bottom - 3);

			for (int x = x0; x <= x1; x++) {
				for (int y = y0; y <= y1; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile || t.WallType != cavWall) {
						continue;
					}
					bool nearRock = false;
					for (int dx = -2; dx <= 2 && !nearRock; dx++) {
						for (int dy = -2; dy <= 2; dy++) {
							Tile nb = Main.tile[x + dx, y + dy];
							if (nb.HasTile && Main.tileSolid[nb.TileType] && !Main.tileSolidTop[nb.TileType]) {
								nearRock = true;
								break;
							}
						}
					}
					if (!nearRock) {
						t.WallType = WallID.None;
					}
				}
			}
		}

		/// <summary>Carves periodic tall arched window bays into <see cref="FundamentalBrickWallTile"/> open galleries (leaving
		/// fluted <see cref="FundamentalColumnWallTile"/> pillars and 2-tile stone borders untouched) so the sunken ruin vista
		/// shows behind the temple columns.</summary>
		public static void OpenRuinsWindowBays(Rectangle area) {
			ushort brickWall = (ushort)ModContent.WallType<FundamentalBrickWallTile>();
			int x0 = Math.Max(TileSafety.EditMargin + 3, area.Left + 3);
			int x1 = Math.Min(Main.maxTilesX - TileSafety.EditMargin - 4, area.Right - 3);
			int y0 = Math.Max(TileSafety.EditMargin + 3, area.Top + 3);
			int y1 = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 4, area.Bottom - 3);

			for (int x = x0; x <= x1; x++) {
				// Window bay every 12 columns (4 columns wide)
				int modX = ((x - area.Left) % 12 + 12) % 12;
				if (modX < 4 || modX > 7) {
					continue;
				}
				for (int y = y0; y <= y1; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile || t.LiquidAmount > 0 || t.WallType != brickWall) {
						continue;
					}
					bool nearSolid = false;
					for (int dx = -1; dx <= 1 && !nearSolid; dx++) {
						for (int dy = -2; dy <= 2; dy++) {
							Tile nb = Main.tile[x + dx, y + dy];
							if (nb.HasTile && Main.tileSolid[nb.TileType] && !Main.tileSolidTop[nb.TileType]) {
								nearSolid = true;
								break;
							}
						}
					}
					if (!nearSolid) {
						t.WallType = WallID.None;
					}
				}
			}
		}
	}
}
