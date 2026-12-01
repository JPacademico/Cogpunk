using System;
using Cogpunk.Content.Scrap.Tiles;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Junkyard.Generation
{
	internal static class JunkyardSurface
	{
		// Sloped neighbors still occupy their cells. Treating them as empty made smoothing spread across flat ground.
		public static bool CanBevel(int x, int y, int openSide) =>
			!WorldGen.SolidOrSlopedTile(x + openSide, y) && WorldGen.SolidTile(x + openSide, y + 1)
			&& WorldGen.SolidOrSlopedTile(x - openSide, y) && !Main.tile[x - openSide, y - 1].HasTile;

		/// <summary>Repairs long rows of identical top slopes left by the old left-to-right smoothing pass.</summary>
		public static int RepairLegacySlopes(Rectangle surface) {
			const int minRun = 4;
			int scrap = ModContent.TileType<RustedScrapTile>();
			int left = Math.Max(TileSafety.EditMargin, surface.Left);
			int right = Math.Min(Main.maxTilesX - TileSafety.EditMargin, surface.Right);
			int top = Math.Max(TileSafety.EditMargin, surface.Top);
			int bottom = Math.Min(Main.maxTilesY - TileSafety.EditMargin, surface.Bottom);
			int repaired = 0;
			for (int y = top; y < bottom; y++) {
				int x = left;
				while (x < right) {
					if (!IsLegacySlope(x, y, scrap)) {
						x++;
						continue;
					}
					int first = x++;
					while (x < right && IsLegacySlope(x, y, scrap)) {
						x++;
					}
					if (x - first < minRun) {
						continue;
					}
					int firstRepair = CanBevel(first, y, -1) ? first + 1 : first;
					for (int i = firstRepair; i < x; i++) {
						Tile tile = Main.tile[i, y];
						tile.Slope = SlopeType.Solid;
						WorldGen.SquareTileFrame(i, y, resetFrame: false);
						repaired++;
					}
				}
			}
			return repaired;
		}

		private static bool IsLegacySlope(int x, int y, int scrap) {
			Tile tile = Main.tile[x, y];
			return tile.HasTile && (tile.TileType == TileID.Sand || tile.TileType == scrap)
				&& tile.Slope == SlopeType.SlopeDownRight && !tile.IsActuated && tile.WallType == WallID.None
				&& tile.TileColor == PaintID.None && !tile.IsTileInvisible && !tile.IsTileFullbright
				&& !tile.HasActuator && !tile.RedWire && !tile.BlueWire && !tile.GreenWire && !tile.YellowWire
				&& !WorldGen.SolidOrSlopedTile(x, y - 1) && WorldGen.SolidTile(x, y + 1);
		}
	}
}
