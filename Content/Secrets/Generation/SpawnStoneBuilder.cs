using System;
using System.Collections.Generic;
using Cogpunk.Content.Gems.Tiles;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace Cogpunk.Content.Secrets.Generation
{
	/// <summary>
	/// Finds the cross's Fundamental Stone its place by the world's spawn point and sets it there (0.99.0, user, 2026-12-30: "the fifth fundamental stone should be allways located on spawn").
	/// <para><b>Where</b>: the ground is followed outwards from the spawn point, as somebody walking would, <see cref="Nearest"/> tiles and further to either side (nearer, and the bubble round the sealed stone would lie over everybody who
	/// appears there); of the places where <see cref="Wide"/> columns lie nearly level the nearest wins, a step in the ground counting as much as two tiles of way. It stands on a course of the ruins' brick flush with the ground, two runes in
	/// it; a dip under that is filled, a rise cut.</para>
	/// <para>A new world's ground is levelled as much as it takes. In an older one only what nature left is touched (<see cref="Natural"/>): no block, wall, plant pot or torch of anybody's, no chest; whoever has built all round the spawn point
	/// gets the stone at the edge of that, up to <see cref="Farthest"/> tiles away.</para>
	/// </summary>
	internal static class SpawnStoneBuilder
	{
		public const int Nearest = 7, Farthest = 260, NewFarthest = 90;
		private const int Wide = FundamentalStoneTile.Width + 2, High = FundamentalStoneTile.Height + 1, Cliff = 14, Deep = 4;

		public static bool TryBuild(bool retrofit, out Point stone) {
			stone = default;
			int far = retrofit ? Farthest : NewFarthest, best = int.MaxValue, at = 0, floor = 0;
			for (int side = -1; side <= 1; side += 2) {
				int[] ground = Walk(side, far + Wide);
				for (int d = Nearest; d <= far && d * 2 < best; d++) {
					// the columns d - 3 to d + 2 (from the spawn point outwards)
					int high = int.MaxValue, low = 0;
					for (int k = 0; k < Wide; k++) {
						int g = d - 3 + k < ground.Length ? ground[d - 3 + k] : 0;
						(high, low) = g <= 0 ? (0, int.MaxValue) : (Math.Min(high, g), Math.Max(low, g));
						if (g <= 0) {
							break;
						}
					}
					if (high <= 0 || low == int.MaxValue || low - high > (retrofit ? 2 : 4)) {
						continue;
					}
					int left = side > 0 ? Main.spawnTileX + d - 3 : Main.spawnTileX - d - 2, row = (high + low + 1) / 2, cost = d * 2 + (low - high) * 4;
					if (cost < best && Free(left, row, high, retrofit)) {
						(best, at, floor) = (cost, left, row);
					}
				}
			}
			if (best == int.MaxValue) {
				return false;
			}
			Prepare(at, floor);
			if (!FundamentalStones.TryPlace(FundamentalStones.Cross, at + 1, floor)) {
				return false;
			}
			WorldGen.RangeFrame(at - 3, floor - High - 2, at + Wide + 2, floor + Deep + 2);
			stone = new Point(at + 1, floor - FundamentalStoneTile.Height);
			return true;
		}

		private static bool Solid(int x, int y) => TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin) && t.HasUnactuatedTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType] && !Main.tileFrameImportant[t.TileType];

		/// <summary>The ground's row in each column from the spawn point outwards (0: past a cliff, or out of the world).</summary>
		private static int[] Walk(int side, int far) {
			int[] ground = new int[far + 1];
			int y = Main.spawnTileY;
			for (int d = 0; d <= far; d++) {
				int x = Main.spawnTileX + side * d;
				if (!TileSafety.InWorld(x, y, TileSafety.EditMargin + 30)) {
					break;
				}
				int steps = 0;
				while (steps <= Cliff && Solid(x, y - 1)) {
					y--;
					steps++;
				}
				while (steps <= Cliff && !Solid(x, y)) {
					y++;
					steps++;
				}
				if (steps > Cliff) {
					break;
				}
				ground[d] = y;
			}
			return ground;
		}

		/// <summary>What grows, lies about or wells up on ground nobody has touched.</summary>
		private static bool Wild(Tile t) => TileID.Sets.IsATreeTrunk[t.TileType] || t.TileType is TileID.Trees or TileID.PalmTree or TileID.Cactus or TileID.SmallPiles or TileID.LargePiles or TileID.LargePiles2
			or TileID.Pots or TileID.Cobweb or TileID.VanityTreeSakura or TileID.VanityTreeYellowWillow or TileID.MushroomTrees or TileID.TreeAsh || Main.tileCut[t.TileType] && !Main.tileContainer[t.TileType];

		private static bool Natural(int type) => type is TileID.Dirt or TileID.Stone or TileID.ClayBlock or TileID.Mud or TileID.SnowBlock or TileID.IceBlock or TileID.Slush or TileID.Silt or TileID.Ash or TileID.Sandstone or TileID.HardenedSand or TileID.Granite or TileID.Marble
			|| TileID.Sets.Grass[type] || TileID.Sets.Conversion.Grass[type] || TileID.Sets.Conversion.Stone[type] || TileID.Sets.Conversion.Sand[type] || TileID.Sets.Conversion.Ice[type] || TileID.Sets.Conversion.Moss[type]
			|| TileID.Sets.Ore[type] || Main.tileMoss[type] || type is TileID.JungleGrass or TileID.MushroomGrass or TileID.AshGrass || type == ModContent.TileType<JadeTile>();

		/// <summary>Whether it can stand there: nothing over the ground but what is wild, no water, nobody's wall, no structure's place; the ground itself nature's.</summary>
		private static bool Free(int left, int floor, int high, bool retrofit) {
			if (!TileSafety.InWorld(left - 3, floor - High - 3, 20) || !TileSafety.InWorld(left + Wide + 3, floor + Deep + 3, 20) || !StructureRegistry.IsFree(new Rectangle(left, floor - High, Wide, High + 2), 1)) {
				return false;
			}
			for (int x = left; x < left + Wide; x++) {
				for (int y = floor - High; y <= floor + Deep; y++) {
					Tile t = Main.tile[x, y];
					bool over = y < high;
					if (t.LiquidAmount > 0 && y <= floor || retrofit && over && t.WallType > WallID.None && Main.wallHouse[t.WallType]) {
						return false;
					}
					if (t.HasTile && !(over ? Wild(t) : Natural(t.TileType) || Wild(t))) {
						return false;                              // something built, a chest, a living tree's wood
					}
				}
			}
			return true;
		}

		/// <summary>Level ground, a course of brick on it, nothing over it.</summary>
		private static void Prepare(int left, int floor) {
			ushort brick = (ushort)ModContent.TileType<FundamentalBrickTile>(), rune = (ushort)ModContent.TileType<FundamentalRuneTile>();
			for (int x = left; x < left + Wide; x++) {
				for (int y = floor - High; y < floor; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && !Main.tileCut[t.TileType] && Main.tileFrameImportant[t.TileType]) {
						Fell(x, y, t.TileType);
					}
					t.ClearTile();
				}
				ushort under = TileID.Dirt;
				for (int y = floor + Deep; y > floor; y--) {      // a dip is filled with what lies under it
					Tile t = Main.tile[x, y];
					if (Solid(x, y)) {
						under = TileID.Sets.Falling[t.TileType] || TileID.Sets.Grass[t.TileType] ? TileID.Dirt : t.TileType;
						if (!TileID.Sets.Falling[t.TileType]) {
							(t.Slope, t.IsHalfBlock) = (SlopeType.Solid, false);
							continue;
						}
					}
					Set(t, under);
				}
				Set(Main.tile[x, floor], x == left + Wide / 2 - 1 || x == left + Wide / 2 ? rune : brick);
			}
			foreach (int x in new[] { left - 1, left + Wide }) {   // the ground beside it, where it stood higher: no overhang
				for (int y = floor - 1; y >= floor - 3; y--) {
					if (Solid(x, y) && !Solid(x, y - 1) && !Main.tile[x, y - 1].HasTile && floor - y > 2) {
						Main.tile[x, y].ClearTile();
					}
				}
			}
		}

		private static void Set(Tile t, ushort type) {
			t.ClearTile();
			t.HasTile = true;
			t.TileType = type;
			t.LiquidAmount = 0;
		}

		/// <summary>All of the tree (or heap of stones) a tile belongs to, so that nothing is left hanging.</summary>
		private static void Fell(int x0, int y0, int type) {
			Stack<Point> todo = new();
			todo.Push(new Point(x0, y0));
			for (int k = 0; k < 400 && todo.Count > 0; k++) {
				Point p = todo.Pop();
				if (!TileSafety.TryGetTile(p.X, p.Y, out Tile t, TileSafety.EditMargin) || !t.HasTile || t.TileType != type) {
					continue;
				}
				t.ClearTile();
				todo.Push(new Point(p.X + 1, p.Y));
				todo.Push(new Point(p.X - 1, p.Y));
				todo.Push(new Point(p.X, p.Y + 1));
				todo.Push(new Point(p.X, p.Y - 1));
			}
		}
	}
}
