using System;
using System.Collections.Generic;
using Cogpunk.Content.Secrets.Ruins.Tiles;
using Cogpunk.Content.Secrets.Ruins.Walls;
using Cogpunk.Core.Safety;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;
using Terraria.WorldBuilding;

namespace Cogpunk.Content.Secrets.Generation
{
	/// <summary>
	/// Builds the Hidden Grotto (0.28.0, user, 2026-12-08: "add a new structure for our mod called "hidden grotto" it should
	/// allways spawn under the right ocean biome ... It should be composed of a long underwater tunel that ends in a grotto under
	/// the beach (after the sand layer so no sand falls on the grotto). Inside of this grotto there should be a fundamental
	/// stone ... Verify for seamless generation with no conflict"). Used by <see cref="HiddenGrottoPass"/> (new worlds, after
	/// vanilla's last pass) and by <see cref="HiddenGrottoSystem"/> for an older world on its first load.
	/// <para><b>Where</b>: the right ocean (the Junkyard takes the left edge in a Cogpunk world). The shore is found from the
	/// world's edge inwards (the first column whose top is land, not water); the chamber lies under the beach, <see
	/// cref="InlandMin"/>-<see cref="InlandMax"/> columns inland, its ceiling <see cref="CeilingRock"/> rows under the deepest
	/// falling block (the beach's sand) over it; the tunnel's mouth opens in the sea floor <see cref="MouthMin"/>-<see
	/// cref="MouthMax"/> columns out to sea.</para>
	/// <para><b>Shape</b>: the tunnel (<see cref="TunnelRadius"/> round a Catmull-Rom path, a slow wobble) drops from the mouth
	/// under the shore to its lowest point, then runs inland and rises into the chamber's right side; the chamber is a dome
	/// <see cref="ChamberHalfWidth"/> x 2 wide, <see cref="ChamberHeight"/> tall over a flat floor. Water fills the tunnel and the
	/// chamber up to the tunnel's mouth into it (<see cref="EntranceHeight"/> rows: Terraria's water never climbs, so that is
	/// where it settles), and air over it: a pool on the right, and on the left, over the water, a dais of the Fundamental
	/// Ruins' bricks (unbreakable; rune bricks glowing in its face) with the fifth Fundamental Stone on it (<see
	/// cref="FundamentalStones.Grotto"/>) and an apse of the ruins' brick wall behind it; kelp hangs from the dome.</para>
	/// <para><b>No conflict</b>: every attempt (<see cref="Attempts"/>, the world's seed) is checked before a tile changes:
	/// inside the world, clear of the protected structures (vanilla's and Cogpunk's: the Dungeon, which a Cogpunk world puts on
	/// this side), never through an object (a chest, a pot, a statue...), a dungeon or temple brick or wall, the Shimmer or the
	/// ruins' own blocks, never through lava, honey or shimmer, and never through much of a dry cave. Then a <see cref="Liner"/> of solid rock round every carved cell seals the tunnel from the dry caves it passes (so
	/// the sea doesn't drain into them), every falling block over the carving turns into its hardened kind (no sand ever falls
	/// into the grotto), the ocean's own water is never filled, and the whole is framed and kept as a protected structure. The
	/// first <see cref="StrictAttempts"/> never touch another flooded cave; only if none of them fits may the tunnel join one
	/// (vanilla's ocean cave dives right where it runs, a third of the time): water meets water, nothing drains, and the
	/// chamber with the rock round it still stands in dry, solid ground. In an
	/// older world (<paramref name="retrofit"/>) the footprint must also be all natural ground: no player-placed wall and no
	/// tile outside the natural ones, or the attempt is refused.</para>
	/// </summary>
	internal static class HiddenGrottoBuilder
	{
		public const int EdgeMargin = 60;                         // columns kept from the world's edge
		public const int ShoreScanMax = 900;                     // columns scanned in from the edge for the shore
		public const int InlandMin = 18, InlandMax = 46;          // the chamber's centre, columns inland of the shore
		public const int MouthMin = 70, MouthMax = 115;           // the mouth, columns out to sea from the shore
		public const int ChamberHalfWidth = 17, ChamberHeight = 20;
		public const int EntranceHeight = 5;                      // the tunnel's mouth into the chamber: the pool's depth
		public const int CeilingRock = 9;                         // solid rows between the deepest falling block and the dome
		public const int MinDepthUnderSurface = 28;               // the dome's top at least this far under the beach's surface
		public const int DropMin = 12, DropMax = 22;              // the tunnel's lowest point, rows under the mouth or the floor
		public const float TunnelRadius = 2.6f, TunnelWobble = 0.45f, PathStep = 0.35f;
		public const int Liner = 2;                               // solid rows kept round every carved cell
		public const int DaisWidth = 12, DaisHeight = 7, DaisInset = 3;   // the dais: from DaisInset columns in from the left wall
		public const int StoneInset = 4;                          // the stone's left column, from the dais's left
		public const int RuneEvery = 3, KelpChance = 4, KelpMin = 2, KelpMax = 5;
		public const int Attempts = 80, StrictAttempts = 40;      // the first StrictAttempts never touch another flooded cave
		public const double MaxOpenShare = 0.12;                  // at most this share of the carving may already be open (a cave)

		/// <summary>The result of a build: the chamber's box and the whole footprint's (tiles).</summary>
		public readonly struct Result
		{
			public readonly Rectangle Chamber, Footprint;
			public readonly Point Stone;

			public Result(Rectangle chamber, Rectangle footprint, Point stone) {
				Chamber = chamber;
				Footprint = footprint;
				Stone = stone;
			}
		}

		private sealed class Plan
		{
			public int Shore, Gx, Top, Floor, Mx, My, Low;
			public readonly HashSet<Point> Carve = new(), Chamber = new(), Dais = new(), LinerCells = new();
			public readonly List<Vector2> Path = new();
			public Rectangle Box;
		}

		// ---- the coast ------------------------------------------------------------------------------------------------

		/// <summary>The first cell from the top of column <paramref name="x"/> that holds a block or liquid (-1: none down to the
		/// caverns).</summary>
		private static int TopOf(int x, out bool water) {
			water = false;
			int bottom = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, (int)Main.rockLayer + 50);
			for (int y = TileSafety.EditMargin + 1; y < bottom; y++) {
				Tile t = Main.tile[x, y];
				if (t.HasTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
					return y;
				}
				if (t.LiquidAmount > 0 && t.LiquidType == LiquidID.Water) {
					water = true;
					return y;
				}
			}
			return -1;
		}

		/// <summary>The first solid cell under the water of column <paramref name="x"/> (the sea floor), or -1.</summary>
		private static int FloorOf(int x, int from) {
			int bottom = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, (int)Main.rockLayer + 100);
			for (int y = Math.Max(from, TileSafety.EditMargin + 1); y < bottom; y++) {
				Tile t = Main.tile[x, y];
				if (t.HasTile && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]) {
					return y;
				}
			}
			return -1;
		}

		/// <summary>The right ocean's shore: walking in from the world's edge, the first column whose top is land; the column
		/// after it (the sea's first) is returned, or -1 when there is no sea there.</summary>
		private static int FindShore() {
			int seaColumns = 0;
			int start = Main.maxTilesX - EdgeMargin;
			for (int x = start; x > Main.maxTilesX - ShoreScanMax && x > TileSafety.EditMargin + 1; x--) {
				int top = TopOf(x, out bool water);
				if (top < 0) {
					continue;
				}
				if (water) {
					seaColumns++;
					continue;
				}
				return seaColumns >= MouthMax + 10 ? x + 1 : -1;
			}
			return -1;
		}

		// ---- what may be touched --------------------------------------------------------------------------------------

		private static bool IsFalling(int type) => type >= 0 && type < TileID.Sets.Falling.Length && TileID.Sets.Falling[type];

		/// <summary>A falling block's settled kind (sand to hardened sand, silt to stone, slush to ice).</summary>
		private static ushort Settled(int type) => type switch {
			TileID.Sand => TileID.HardenedSand,
			TileID.Ebonsand => TileID.CorruptHardenedSand,
			TileID.Crimsand => TileID.CrimsonHardenedSand,
			TileID.Pearlsand => TileID.HallowHardenedSand,
			TileID.Slush => TileID.IceBlock,
			_ => TileID.Stone,
		};

		private static bool Forbidden(Tile t) {
			if (t.HasTile) {
				int type = t.TileType;
				if (Main.tileFrameImportant[type] || type is TileID.BlueDungeonBrick or TileID.GreenDungeonBrick or TileID.PinkDungeonBrick
					or TileID.CrackedBlueDungeonBrick or TileID.CrackedGreenDungeonBrick or TileID.CrackedPinkDungeonBrick or TileID.LihzahrdBrick
					or TileID.Hive or TileID.ShimmerBlock) {
					return true;
				}
				if (type >= TileID.Count && TileLoader.GetTile(type) is FundamentalBrickTile or FundamentalArenaBrickTile or FundamentalRuneTile
					or FundamentalArenaRuneTile or FundamentalCoralTile or FundamentalSealTile or FundamentalStoneTile) {
					return true;
				}
			}
			int wall = t.WallType;
			return wall is WallID.BlueDungeonUnsafe or WallID.GreenDungeonUnsafe or WallID.PinkDungeonUnsafe or WallID.BlueDungeonSlabUnsafe
				or WallID.GreenDungeonSlabUnsafe or WallID.PinkDungeonSlabUnsafe or WallID.BlueDungeonTileUnsafe or WallID.GreenDungeonTileUnsafe
				or WallID.PinkDungeonTileUnsafe or WallID.LihzahrdBrickUnsafe;
		}

		/// <summary>An older world: natural ground only (no player-placed wall, no block outside the natural ones).</summary>
		private static bool Natural(Tile t) {
			if (t.WallType != WallID.None && t.WallType < Main.wallHouse.Length && Main.wallHouse[t.WallType]) {
				return false;
			}
			if (!t.HasTile) {
				return true;
			}
			int type = t.TileType;
			if (type >= TileID.Count) {
				return false;
			}
			return type is TileID.Dirt or TileID.Stone or TileID.ClayBlock or TileID.Mud or TileID.Silt or TileID.Slush or TileID.SnowBlock
					or TileID.Marble or TileID.Granite or TileID.ShellPile or TileID.Sapphire or TileID.Ruby or TileID.Emerald or TileID.Topaz
					or TileID.Amethyst or TileID.Diamond
				|| TileID.Sets.Ore[type] || TileID.Sets.Conversion.Stone[type] || TileID.Sets.Conversion.Sand[type]
				|| TileID.Sets.Conversion.HardenedSand[type] || TileID.Sets.Conversion.Sandstone[type] || TileID.Sets.Conversion.Ice[type];
		}

		/// <summary>Cell (<paramref name="x"/>, <paramref name="y"/>) belongs to the open sea: at or past the shore, over its sea
		/// floor (never lined, never filled).</summary>
		private static bool InSea(int x, int y, int shore, int[] floors) {
			int k = x - shore;
			return k >= 0 && k < floors.Length && floors[k] > 0 && y < floors[k];
		}

		// ---- the plan -------------------------------------------------------------------------------------------------

		/// <summary>The beach's falling blocks over the chamber's columns: the deepest row that still holds one (scanning down from
		/// the surface until <see cref="CeilingRock"/> settled rows in a row).</summary>
		private static int DeepestFalling(int x0, int x1, out int surface) {
			int deepest = -1;
			surface = int.MaxValue;
			for (int x = x0; x <= x1; x++) {
				int top = TopOf(x, out _);
				if (top < 0) {
					continue;
				}
				surface = Math.Min(surface, top);
				int settled = 0;
				for (int y = top; y < top + 160 && y < Main.maxTilesY - TileSafety.EditMargin - 1 && settled < CeilingRock; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && IsFalling(t.TileType)) {
						deepest = Math.Max(deepest, y);
						settled = 0;
					}
					else {
						settled++;
					}
				}
			}
			if (surface == int.MaxValue) {
				surface = -1;
			}
			return deepest;
		}

		private static Vector2 CatmullRom(Vector2 p0, Vector2 p1, Vector2 p2, Vector2 p3, float t) {
			float t2 = t * t, t3 = t2 * t;
			return 0.5f * (2f * p1 + (-p0 + p2) * t + (2f * p0 - 5f * p1 + 4f * p2 - p3) * t2 + (-p0 + 3f * p1 - 3f * p2 + p3) * t3);
		}

		/// <summary>The chamber's interior height over its floor at column offset <paramref name="dx"/> (a dome, 6 rows at least
		/// at its walls).</summary>
		public static int DomeHeight(int dx) {
			double u = (dx + 0.5) / (ChamberHalfWidth + 0.5);
			if (Math.Abs(u) >= 1.0) {
				return 0;
			}
			return Math.Max(6, (int)Math.Round(ChamberHeight * Math.Sqrt(1.0 - u * u)));
		}

		private static Plan MakePlan(UnifiedRandom rand, int shore, int[] floors) {
			Plan p = new() { Shore = shore };
			p.Gx = shore - rand.Next(InlandMin, InlandMax + 1);
			int deepest = DeepestFalling(p.Gx - ChamberHalfWidth - 2, p.Gx + ChamberHalfWidth + 2, out int surface);
			if (surface < 0) {
				return null;
			}
			p.Top = Math.Max(deepest + CeilingRock + 1, surface + MinDepthUnderSurface);
			p.Floor = p.Top + ChamberHeight;
			p.Mx = shore + rand.Next(MouthMin, MouthMax + 1);
			int k = p.Mx - shore;
			if (k < 0 || k >= floors.Length || floors[k] <= 0) {
				return null;
			}
			p.My = floors[k];
			p.Low = Math.Max(p.My, p.Floor) + rand.Next(DropMin, DropMax + 1);
			// the path: the sea over the mouth, down under the shore, inland, up into the chamber's right side
			// the path: the sea over the mouth, a long slope down and inland under the sea floor, its lowest point under the shore, a
			// run under the beach rising gently into the chamber's right side (the user's picture: a vanilla ocean cave's long dive)
			Vector2[] pts = {
				new(p.Mx + 3, p.My - 6), new(p.Mx, p.My - 2), new(p.Mx - rand.Next(18, 29), p.My + rand.Next(12, 19)),
				new(shore + rand.Next(4, 21), p.Low), new(p.Gx + ChamberHalfWidth + rand.Next(10, 21), p.Floor + rand.Next(3, 7)),
				new(p.Gx + ChamberHalfWidth - 2, p.Floor - EntranceHeight * 0.5f), new(p.Gx + ChamberHalfWidth - 8, p.Floor - EntranceHeight * 0.5f),
			};
			float phase = (float)rand.NextDouble() * MathHelper.TwoPi;
			int minX = int.MaxValue, minY = int.MaxValue, maxX = int.MinValue, maxY = int.MinValue;
			for (int s = 1; s < pts.Length - 2; s++) {
				float len = Vector2.Distance(pts[s], pts[s + 1]);
				int steps = Math.Max(2, (int)(len / PathStep));
				for (int i = 0; i < steps; i++) {
					Vector2 c = CatmullRom(pts[s - 1], pts[s], pts[s + 1], pts[s + 2], i / (float)steps);
					p.Path.Add(c);
					float r = TunnelRadius + TunnelWobble * MathF.Sin(phase + p.Path.Count * 0.07f);
					int r0 = (int)Math.Ceiling(r);
					for (int x = (int)c.X - r0; x <= (int)c.X + r0; x++) {
						for (int y = (int)c.Y - r0; y <= (int)c.Y + r0; y++) {
							float dx = x + 0.5f - c.X, dy = y + 0.5f - c.Y;
							if (dx * dx + dy * dy <= r * r) {
								p.Carve.Add(new Point(x, y));
							}
						}
					}
				}
			}
			for (int dx = -ChamberHalfWidth; dx <= ChamberHalfWidth; dx++) {
				int h = DomeHeight(dx);
				for (int y = p.Floor - h; y < p.Floor; y++) {
					Point q = new(p.Gx + dx, y);
					p.Chamber.Add(q);
					p.Carve.Add(q);
				}
			}
			// the dais: solid, from DaisInset in from the left wall, DaisHeight over the floor, two steps down on its right
			int left = p.Gx - ChamberHalfWidth + DaisInset;
			for (int i = 0; i < DaisWidth; i++) {
				int h = i < DaisWidth - 2 ? DaisHeight : (i == DaisWidth - 2 ? DaisHeight - 2 : DaisHeight - 4);
				for (int y = p.Floor - h; y < p.Floor; y++) {
					p.Dais.Add(new Point(left + i, y));
				}
			}
			foreach (Point q in p.Carve) {
				minX = Math.Min(minX, q.X);
				minY = Math.Min(minY, q.Y);
				maxX = Math.Max(maxX, q.X);
				maxY = Math.Max(maxY, q.Y);
			}
			foreach (Point q in p.Carve) {
				for (int x = q.X - Liner; x <= q.X + Liner; x++) {
					for (int y = q.Y - Liner; y <= q.Y + Liner; y++) {
						Point n = new(x, y);
						if (!p.Carve.Contains(n) && !InSea(x, y, shore, floors)) {
							p.LinerCells.Add(n);
						}
					}
				}
			}
			p.Box = new Rectangle(minX - Liner - 1, minY - Liner - 1, maxX - minX + 2 * Liner + 3, maxY - minY + 2 * Liner + 3);
			return p;
		}

		/// <summary>A cell holding lava, honey or shimmer: never carved or lined.</summary>
		private static bool OtherLiquid(Tile t) => t.LiquidAmount > 0 && t.LiquidType != LiquidID.Water;

		/// <summary>Every check before a tile changes (see the class's notes). With <paramref name="strict"/> the tunnel may not
		/// touch another flooded cave; without it, it may run into one (water joins water: nothing drains), but the chamber and
		/// the rock round it must stand in dry, solid ground either way.</summary>
		private static bool Fits(Plan p, int[] floors, bool retrofit, bool strict) {
			if (!TileSafety.InWorld(p.Box.Left, p.Box.Top, TileSafety.EditMargin + 2) || !TileSafety.InWorld(p.Box.Right, p.Box.Bottom, TileSafety.EditMargin + 2)
				|| p.Top <= TileSafety.EditMargin + 5) {
				return false;
			}
			StructureMap map = GenVars.structures;
			if (!retrofit && map != null) {
				Rectangle chamber = new(p.Gx - ChamberHalfWidth - Liner, p.Top - Liner, 2 * (ChamberHalfWidth + Liner) + 1, ChamberHeight + 2 * Liner + 1);
				if (!map.CanPlace(chamber)) {
					return false;
				}
				for (int i = 0; i < p.Path.Count; i += 12) {
					Vector2 c = p.Path[i];
					if (!map.CanPlace(new Rectangle((int)c.X - 5, (int)c.Y - 5, 11, 11))) {
						return false;
					}
				}
			}
			Rectangle round = new(p.Gx - ChamberHalfWidth - Liner, p.Top - Liner, 2 * (ChamberHalfWidth + Liner) + 1, ChamberHeight + 2 * Liner + 1);
			int dry = 0;
			foreach (Point q in p.Carve) {
				if (!TileSafety.TryGetTile(q.X, q.Y, out Tile t, TileSafety.EditMargin) || Forbidden(t) || OtherLiquid(t) || (retrofit && !Natural(t))) {
					return false;
				}
				if (InSea(q.X, q.Y, p.Shore, floors) || t.HasTile) {
					continue;
				}
				if (t.LiquidAmount > 0) {
					if (strict || round.Contains(q)) {
						return false;                             // another flooded cave here (vanilla's ocean cave can be)
					}
				}
				else {
					dry++;
				}
			}
			if (dry > p.Carve.Count * MaxOpenShare) {
				return false;                                     // through a dry cave: somewhere else
			}
			foreach (Point q in p.LinerCells) {
				if (!TileSafety.TryGetTile(q.X, q.Y, out Tile t, TileSafety.EditMargin) || Forbidden(t) || OtherLiquid(t) || (retrofit && !Natural(t))) {
					return false;
				}
				if (!t.HasTile && t.LiquidAmount > 0 && (strict || round.Contains(q))) {
					return false;
				}
			}
			return true;
		}

		// ---- the build ------------------------------------------------------------------------------------------------

		/// <summary>Plans with <paramref name="rand"/> until an attempt fits, then builds it (see the class's notes).</summary>
		public static bool TryBuild(UnifiedRandom rand, bool retrofit, out Result result) {
			result = default;
			int shore = FindShore();
			if (shore < 0) {
				SafeLog.Warn("Grotto.NoSea", "Hidden Grotto skipped: no right ocean found.");
				return false;
			}
			int[] floors = new int[Math.Max(0, Main.maxTilesX - EdgeMargin - shore)];
			for (int k = 0; k < floors.Length; k++) {
				int top = TopOf(shore + k, out bool water);
				floors[k] = water ? FloorOf(shore + k, top) : -1;
			}
			Plan chosen = null;
			for (int a = 0; a < Attempts && chosen == null; a++) {
				Plan p = MakePlan(rand, shore, floors);
				if (p != null && Fits(p, floors, retrofit, strict: a < StrictAttempts)) {
					chosen = p;
				}
			}
			if (chosen == null) {
				SafeLog.Warn("Grotto.NoFit", "Hidden Grotto skipped: no attempt of {0} fitted under the right beach.", Attempts);
				return false;
			}
			Build(chosen, rand, floors);
			int stoneLeft = chosen.Gx - ChamberHalfWidth + DaisInset + StoneInset;
			int stoneFloor = chosen.Floor - DaisHeight;
			bool stone = FundamentalStones.TryPlace(FundamentalStones.Grotto, stoneLeft, stoneFloor);
			if (!stone) {
				SafeLog.Warn("Grotto.NoStone", "Hidden Grotto: its Fundamental Stone didn't fit at ({0}).", stoneLeft + ", " + stoneFloor);
			}
			WorldGen.RangeFrame(chosen.Box.Left, chosen.Box.Top, chosen.Box.Right, chosen.Box.Bottom);
			Rectangle chamberBox = new(chosen.Gx - ChamberHalfWidth, chosen.Top, 2 * ChamberHalfWidth + 1, ChamberHeight);
			if (!retrofit) {
				GenVars.structures?.AddProtectedStructure(chamberBox, Liner);
				for (int i = 0; i < chosen.Path.Count; i += 12) {
					Vector2 c = chosen.Path[i];
					GenVars.structures?.AddProtectedStructure(new Rectangle((int)c.X - 4, (int)c.Y - 4, 9, 9));
				}
			}
			result = new Result(chamberBox, chosen.Box, new Point(stoneLeft, stoneFloor - FundamentalStoneTile.Height));
			SafeLog.Info("WorldGen.Grotto", $"Hidden Grotto: the chamber at ({chamberBox.X}, {chamberBox.Y}), the mouth at ({chosen.Mx}, {chosen.My}), the shore at {chosen.Shore}, {chosen.Path.Count} path points{(retrofit ? " (an older world)" : "")}.");
			return true;
		}

		private static void Build(Plan p, UnifiedRandom rand, int[] floors) {
			ushort brick = (ushort)ModContent.TileType<FundamentalBrickTile>();
			ushort rune = (ushort)ModContent.TileType<FundamentalRuneTile>();
			ushort coral = (ushort)ModContent.TileType<FundamentalCoralTile>();
			ushort kelp = (ushort)ModContent.TileType<FundamentalKelpTile>();
			ushort apse = (ushort)ModContent.WallType<FundamentalBrickWallTile>();
			int waterline = p.Floor - EntranceHeight;
			// 1. the liner: open cells round the carving become rock (a sandy kind near the sea), falling blocks settle
			foreach (Point q in p.LinerCells) {
				Tile t = Main.tile[q.X, q.Y];
				if (!t.HasTile && t.LiquidAmount > 0) {
					continue;                                     // a flooded cave the tunnel joins: water meets water
				}
				if (!t.HasTile) {
					Solid(t, q.X >= p.Shore - 10 ? TileID.HardenedSand : TileID.Stone);
				}
				else if (IsFalling(t.TileType)) {
					Solid(t, Settled(t.TileType));
				}
			}
			// 2. the carving: water in the tunnel and the pool, air over the pool; walls (none in the sea)
			foreach (Point q in p.Carve) {
				Tile t = Main.tile[q.X, q.Y];
				if (InSea(q.X, q.Y, p.Shore, floors)) {
					continue;                                     // the open sea stays as it is
				}
				bool chamber = p.Chamber.Contains(q);
				t.HasTile = false;
				t.Slope = SlopeType.Solid;
				t.IsHalfBlock = false;
				t.WallType = chamber ? (ushort)WallID.Sandstone : (ushort)WallID.HardenedSand;
				if (!chamber || q.Y >= waterline) {
					t.LiquidType = LiquidID.Water;
					t.LiquidAmount = byte.MaxValue;
				}
				else {
					t.LiquidAmount = 0;
				}
			}
			// 3. every falling block over the carving settles (three rows up, past the liner)
			foreach (Point q in p.Carve) {
				for (int k = 1; k <= Liner + 1; k++) {
					if (TileSafety.TryGetTile(q.X, q.Y - k, out Tile t, TileSafety.EditMargin) && t.HasTile && IsFalling(t.TileType)) {
						Solid(t, Settled(t.TileType));
					}
				}
			}
			// 4. the dais (unbreakable ruins' brick, a rune brick every few in its face) and the apse behind it
			int left = p.Gx - ChamberHalfWidth + DaisInset;
			foreach (Point q in p.Dais) {
				Tile t = Main.tile[q.X, q.Y];
				bool face = !p.Dais.Contains(new Point(q.X + 1, q.Y)) || !p.Dais.Contains(new Point(q.X, q.Y - 1));
				Solid(t, face && (q.X + q.Y) % RuneEvery == 0 ? rune : brick);
			}
			for (int x = left - 1; x <= left + DaisWidth; x++) {
				for (int y = p.Floor - DaisHeight - 11; y < p.Floor; y++) {
					if (p.Chamber.Contains(new Point(x, y)) && TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)) {
						t.WallType = apse;
					}
				}
			}
			// 5. the pool's floor: coralstone in patches
			for (int dx = -ChamberHalfWidth; dx <= ChamberHalfWidth; dx++) {
				int x = p.Gx + dx;
				if (x < left + DaisWidth || rand.Next(3) == 0) {
					continue;
				}
				if (TileSafety.TryGetTile(x, p.Floor, out Tile t, TileSafety.EditMargin) && t.HasTile && Main.tileSolid[t.TileType]) {
					Solid(t, coral);
				}
			}
			// 6. kelp from the dome, in the air over the pool (never over the dais: the stone stands there)
			for (int dx = -ChamberHalfWidth + 2; dx <= ChamberHalfWidth - 2; dx++) {
				int x = p.Gx + dx;
				if (x <= left + DaisWidth || rand.Next(KelpChance) != 0) {
					continue;
				}
				int y = p.Floor - DomeHeight(dx);
				int length = rand.Next(KelpMin, KelpMax + 1);
				for (int k = 0; k < length; k++) {
					if (!TileSafety.TryGetTile(x, y + k, out Tile t, TileSafety.EditMargin) || t.HasTile || t.LiquidAmount > 0
						|| !TileSafety.TryGetTile(x, y + k + 3, out Tile below, TileSafety.EditMargin) || below.HasTile || below.LiquidAmount > 0
						|| (k == 0 && !FundamentalKelpTile.CanHang(x, y, kelp))) {
						break;
					}
					t.HasTile = true;
					t.TileType = kelp;
					t.TileFrameX = (short)(x % 3 * 18);
					t.TileFrameY = 0;
				}
			}
		}

		private static void Solid(Tile t, ushort type) {
			t.HasTile = true;
			t.TileType = type;
			t.Slope = SlopeType.Solid;
			t.IsHalfBlock = false;
			t.IsActuated = false;
			t.LiquidAmount = 0;
		}
	}

	/// <summary>The Hidden Grotto's world-generation pass: after vanilla's last pass ("Final Cleanup"), so every structure it
	/// must keep clear of is already there.</summary>
	internal sealed class HiddenGrottoPass : Core.WorldGeneration.SafeGenPass
	{
		public HiddenGrottoPass() : base("Cogpunk: Hidden Grotto", 4.0) {
		}

		protected override void Generate(GenerationProgress progress, Terraria.IO.GameConfiguration configuration) {
			progress.Message = Terraria.Localization.Language.GetTextValue("Mods.Cogpunk.WorldGen.HiddenGrotto");
			if (HiddenGrottoBuilder.TryBuild(WorldGen.genRand, retrofit: false, out HiddenGrottoBuilder.Result result)) {
				HiddenGrottoSystem.Set(result);
			}
		}
	}
}
