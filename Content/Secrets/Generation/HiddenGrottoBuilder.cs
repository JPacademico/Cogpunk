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
		public const int ShoreRun = 24, ShoreLand = 18;           // land from here on: this many of the next ShoreRun columns are (a sand bar isn't)
		public const int InlandMin = 18, InlandMax = 46;          // the chamber's centre, columns inland of the shore
		public const int MouthMin = 70, MouthMax = 115;           // the mouth, columns out to sea from the shore
		public const int ChamberHalfWidth = 17, ChamberHeight = 20;
		public const int EntranceHeight = 5;                      // the tunnel's mouth into the chamber: the pool's depth
		public const int CeilingRock = 9;                         // solid rows between the deepest falling block and the dome
		public const int MinDepthUnderSurface = 28;               // the dome's top at least this far under the beach's surface
		public const int DropMin = 12, DropMax = 22;              // the tunnel's lowest point, rows under the mouth or the floor
		// 0.62.0 (user: "make the tunel wider because in teh future we will add a miniboss there"): 4.2 round the path (2.6 before),
		// narrowing back to the old 2.6 over its last ThroatLength tiles into the chamber, so the pool's depth, the dais and the
		// stone above the water stay as they were
		public const float TunnelRadius = 4.2f, ThroatRadius = 2.6f, ThroatLength = 14f, TunnelWobble = 0.45f, PathStep = 0.35f;
		// 0.63.0 (user: "the grotto tunnel conection should not generate the extra tunnel on seeds where the underwater tunel already is
		// there, it should only have a allways free opening connected to the tunel"): a world with vanilla's sea cave on this side (its
		// "Create Ocean Caves" pass, decompiled WorldGen.oceanCave: a flooded tunnel dug from 55-95 columns off the edge, down and
		// inland) gets no tunnel of ours: a short passage from the chamber to the cave's nearest water, its shell left open where it
		// meets the cave (FindSeaCave, MakeJoinPlan)
		public const int CaveMinCells = 150, CaveScanInland = 260, CaveScanDepth = 200, JoinAttempts = 60, JoinMaxReach = 140;
		public const int Liner = 2;                               // solid rows kept round every carved cell
		public const int DaisWidth = 12, DaisHeight = 7, DaisInset = 3;   // the dais: from DaisInset columns in from the left wall
		public const int StoneInset = 4;                          // the stone's left column, from the dais's left
		public const int RuneEvery = 3, KelpChance = 4, KelpMin = 2, KelpMax = 5;
		public const int Attempts = 400, StrictAttempts = 40;     // the first StrictAttempts never touch another flooded cave
		public const int CaveAttempts = 80;                       // after these it may cross dry caves too: its shell seals every side of it
		/// <summary>After these the chamber may lie farther inland and deeper (0.98.0): where vanilla has put two of its own protected places right under the beach (the small world "thirteen"), no attempt fitted, and the world
		/// had no grotto and one Fundamental Stone too few.</summary>
		public const int NearAttempts = 200, InlandWide = 150, DeeperMax = 60;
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
			public HashSet<Point> Cave;                           // joined: vanilla's sea cave (never lined, never carved over)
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
				if (water || !LandFrom(x)) {
					seaColumns++;
					continue;
				}
				return seaColumns >= MouthMax + 10 ? x + 1 : -1;
			}
			return -1;
		}

		/// <summary>The beach starts at column <paramref name="x"/>, going inland: a sand bar or a heap of shells that sticks out of the sea is
		/// not it (0.75.0: every fifth world had one there, and was refused as having no sea).</summary>
		private static bool LandFrom(int x) {
			int land = 0;
			for (int k = 0; k < ShoreRun; k++) {
				land += x - k > TileSafety.EditMargin && TopOf(x - k, out bool water) >= 0 && !water ? 1 : 0;
			}
			return land >= ShoreLand;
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

		/// <summary>Small natural things of the sea and its caves: cleared, never in the way (0.75.0: a strand of seaweed, a coral or a dripping
		/// ceiling refused a place, and most small worlds had no grotto).</summary>
		private static bool Loose(int type) => type is TileID.Coral or TileID.BeachPiles or TileID.Seaweed or TileID.SeaOats or TileID.WaterDrip or TileID.LavaDrip
			or TileID.HoneyDrip or TileID.SandDrip or TileID.Stalactite or TileID.SmallPiles or TileID.LargePiles or TileID.LargePiles2 or TileID.Pots
			or TileID.Cobweb or TileID.Plants or TileID.Plants2 or TileID.Vines or TileID.DyePlants or TileID.GlowTulip or TileID.ImmatureHerbs or TileID.MatureHerbs
			or TileID.BloomingHerbs or TileID.Cattail or TileID.LilyPad;

		private static bool Forbidden(Tile t) {
			if (t.HasTile) {
				int type = t.TileType;
				if (Main.tileFrameImportant[type] && !Loose(type) || type is TileID.BlueDungeonBrick or TileID.GreenDungeonBrick or TileID.PinkDungeonBrick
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
			return Loose(type) || type is TileID.Dirt or TileID.Stone or TileID.ClayBlock or TileID.Mud or TileID.Silt or TileID.Slush or TileID.SnowBlock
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

		/// <summary>The chamber's place: inland of the shore, its dome's top under the beach's falling blocks and deep enough
		/// under the surface. False when the beach has no surface there.</summary>
		private static bool PlaceChamber(Plan p, UnifiedRandom rand, int shore, bool wide = false) {
			p.Gx = shore - rand.Next(InlandMin, (wide ? InlandWide : InlandMax) + 1);
			int deepest = DeepestFalling(p.Gx - ChamberHalfWidth - 2, p.Gx + ChamberHalfWidth + 2, out int surface);
			if (surface < 0) {
				return false;
			}
			p.Top = Math.Max(deepest + CeilingRock + 1, surface + MinDepthUnderSurface) + (wide ? rand.Next(DeeperMax + 1) : 0);
			p.Floor = p.Top + ChamberHeight;
			return true;
		}

		/// <summary>The passage along <paramref name="pts"/> (Catmull-Rom over its inner points), <see cref="TunnelRadius"/> round its
		/// path, narrowing to <see cref="ThroatRadius"/> over its last <see cref="ThroatLength"/> tiles into the chamber.</summary>
		private static void CarveAlong(Plan p, Vector2[] pts, float phase) {
			for (int s = 1; s < pts.Length - 2; s++) {
				float len = Vector2.Distance(pts[s], pts[s + 1]);
				int steps = Math.Max(2, (int)(len / PathStep));
				for (int i = 0; i < steps; i++) {
					p.Path.Add(CatmullRom(pts[s - 1], pts[s], pts[s + 1], pts[s + 2], i / (float)steps));
				}
			}
			int pathCount = p.Path.Count;
			int throat = Math.Max(1, (int)(ThroatLength / PathStep));
			for (int i = 0; i < pathCount; i++) {
				Vector2 c = p.Path[i];
				float u = Math.Clamp((i - (pathCount - throat)) / (float)throat, 0f, 1f);
				float r = MathHelper.Lerp(TunnelRadius, ThroatRadius, u * u * (3f - 2f * u)) + TunnelWobble * MathF.Sin(phase + (i + 1) * 0.07f);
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

		/// <summary>The chamber (a dome over a flat floor), the dais in it, the liner round everything carved (never the open sea,
		/// never a joined sea cave: that stays open) and the footprint's box.</summary>
		private static void FinishPlan(Plan p, int shore, int[] floors) {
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
			int minX = int.MaxValue, minY = int.MaxValue, maxX = int.MinValue, maxY = int.MinValue;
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
						if (!p.Carve.Contains(n) && !InSea(x, y, shore, floors) && (p.Cave == null || !p.Cave.Contains(n))) {
							p.LinerCells.Add(n);
						}
					}
				}
			}
			p.Box = new Rectangle(minX - Liner - 1, minY - Liner - 1, maxX - minX + 2 * Liner + 3, maxY - minY + 2 * Liner + 3);
		}

		private static Plan MakePlan(UnifiedRandom rand, int shore, int[] floors, bool wide) {
			Plan p = new() { Shore = shore };
			if (!PlaceChamber(p, rand, shore, wide)) {
				return null;
			}
			p.Mx = shore + rand.Next(MouthMin, MouthMax + 1);
			int k = p.Mx - shore;
			if (k < 0 || k >= floors.Length || floors[k] <= 0) {
				return null;
			}
			p.My = floors[k];
			p.Low = Math.Max(p.My, p.Floor) + rand.Next(DropMin, DropMax + 1);
			// the path: the sea over the mouth, a long slope down and inland under the sea floor, its lowest point under the shore, a
			// run under the beach rising gently into the chamber's right side (the user's picture: a vanilla ocean cave's long dive)
			Vector2[] pts = {
				new(p.Mx + 3, p.My - 6), new(p.Mx, p.My - 2), new(p.Mx - rand.Next(18, 29), p.My + rand.Next(12, 19)),
				new(shore + rand.Next(4, 21), p.Low), new(p.Gx + ChamberHalfWidth + rand.Next(10, 21), p.Floor + rand.Next(3, 7)),
				new(p.Gx + ChamberHalfWidth - 2, p.Floor - EntranceHeight * 0.5f), new(p.Gx + ChamberHalfWidth - 8, p.Floor - EntranceHeight * 0.5f),
			};
			CarveAlong(p, pts, (float)rand.NextDouble() * MathHelper.TwoPi);
			FinishPlan(p, shore, floors);
			return p;
		}

		/// <summary>
		/// Vanilla's sea cave on this side, if this world has one: the water the open sea reaches under its own floor or under the
		/// land (a flood from the sea's surface through open water cells, bounded to <see cref="CaveScanInland"/> columns inland of
		/// the shore and <see cref="CaveScanDepth"/> rows under the caverns' top). Null when it is smaller than <see
		/// cref="CaveMinCells"/> (no cave: a dip in the sea floor is not one).
		/// </summary>
		private static HashSet<Point> FindSeaCave(int shore, int[] floors) {
			int x0 = Math.Max(TileSafety.EditMargin + 1, shore - CaveScanInland), x1 = Main.maxTilesX - EdgeMargin;
			int yMax = Math.Min(Main.maxTilesY - TileSafety.EditMargin - 1, (int)Main.rockLayer + CaveScanDepth);
			HashSet<Point> seen = new();
			Queue<Point> todo = new();
			for (int k = 0; k < floors.Length; k++) {
				int x = shore + k;
				if (floors[k] <= 0 || x >= x1) {
					continue;
				}
				int top = TopOf(x, out bool water);
				if (water && top > 0) {
					Point q = new(x, top);
					if (seen.Add(q)) {
						todo.Enqueue(q);
					}
				}
			}
			int cap = (x1 - x0) * Math.Max(1, yMax);
			while (todo.Count > 0 && seen.Count < cap) {
				Point q = todo.Dequeue();
				for (int d = 0; d < 4; d++) {
					int x = q.X + (d == 0 ? 1 : d == 1 ? -1 : 0), y = q.Y + (d == 2 ? 1 : d == 3 ? -1 : 0);
					if (x < x0 || x >= x1 || y < TileSafety.EditMargin + 1 || y > yMax) {
						continue;
					}
					Point n = new(x, y);
					if (seen.Contains(n)) {
						continue;
					}
					Tile t = Main.tile[x, y];
					bool open = !(t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]);
					if (open && t.LiquidAmount > 0 && t.LiquidType == LiquidID.Water) {
						seen.Add(n);
						todo.Enqueue(n);
					}
				}
			}
			HashSet<Point> cave = new();
			foreach (Point q in seen) {
				int k = q.X - shore;
				bool underFloor = k >= 0 && k < floors.Length && floors[k] > 0 && q.Y > floors[k];
				if (q.X < shore || underFloor) {
					cave.Add(q);
				}
			}
			return cave.Count >= CaveMinCells ? cave : null;
		}

		/// <summary>A grotto joined to vanilla's sea cave (<paramref name="cave"/>): the chamber where it always is, and a passage from its
		/// entrance to the cave's nearest water (at most <see cref="JoinMaxReach"/> tiles away), wide where it meets the cave and
		/// narrowing into the chamber; the cave itself is never lined, so the opening into it stays free.</summary>
		private static Plan MakeJoinPlan(UnifiedRandom rand, int shore, int[] floors, HashSet<Point> cave) {
			Plan p = new() { Shore = shore, Cave = cave };
			if (!PlaceChamber(p, rand, shore)) {
				return null;
			}
			Vector2 entrance = new(p.Gx + ChamberHalfWidth - 2, p.Floor - EntranceHeight * 0.5f);
			Point near = default;
			float best = float.MaxValue;
			foreach (Point q in cave) {
				float d = Vector2.DistanceSquared(entrance, new Vector2(q.X + 0.5f, q.Y + 0.5f));
				if (d < best) {
					best = d;
					near = q;
				}
			}
			if (best > JoinMaxReach * (float)JoinMaxReach) {
				return null;
			}
			Vector2 a = new(near.X + 0.5f, near.Y + 0.5f);
			Vector2 into = (a - entrance).SafeNormalize(Vector2.UnitX);
			Vector2 mid = (a + entrance) * 0.5f + new Vector2(0f, rand.Next(-3, 4));
			Vector2[] pts = {
				a + into * 6f, a + into * 2f, mid, new(p.Gx + ChamberHalfWidth + rand.Next(6, 12), p.Floor - EntranceHeight * 0.5f + rand.Next(0, 3)),
				entrance, new(p.Gx + ChamberHalfWidth - 8, p.Floor - EntranceHeight * 0.5f),
			};
			CarveAlong(p, pts, (float)rand.NextDouble() * MathHelper.TwoPi);
			FinishPlan(p, shore, floors);
			return p;
		}

		/// <summary>A cell holding lava, honey or shimmer: never carved or lined.</summary>
		private static bool OtherLiquid(Tile t) => t.LiquidAmount > 0 && t.LiquidType != LiquidID.Water;

		/// <summary>Every check before a tile changes (see the class's notes). With <paramref name="strict"/> the tunnel may not
		/// touch another flooded cave; without it, it may run into one (water joins water: nothing drains), but the chamber and
		/// the rock round it must stand in dry, solid ground either way, unless it is <paramref name="forced"/> (0.75.0: the last attempts,
		/// so that every world with a right sea gets its grotto): the unbreakable shell closes every cave it crosses.</summary>
		private static bool Fits(Plan p, int[] floors, bool retrofit, bool strict, bool forced = false) {
			if (!TileSafety.InWorld(p.Box.Left, p.Box.Top, TileSafety.EditMargin + 2) || !TileSafety.InWorld(p.Box.Right, p.Box.Bottom, TileSafety.EditMargin + 2)
				|| p.Top <= TileSafety.EditMargin + 5 || !Core.WorldGeneration.StructureRegistry.IsFree(p.Box, 0, HiddenGrottoSystem.StructureName)) {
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
				if (InSea(q.X, q.Y, p.Shore, floors) || t.HasTile && !Loose(t.TileType) || p.Cave != null && p.Cave.Contains(q)) {
					continue;                                     // the sea, a block, or the joined sea cave's own water
				}
				if (t.LiquidAmount > 0) {
					if (strict || round.Contains(q) && !forced) {
						return false;                             // another flooded cave here (vanilla's ocean cave can be)
					}
				}
				else {
					dry++;
				}
			}
			if (!forced && dry > p.Carve.Count * MaxOpenShare) {
				return false;                                     // through a dry cave: somewhere else
			}
			foreach (Point q in p.LinerCells) {
				if (!TileSafety.TryGetTile(q.X, q.Y, out Tile t, TileSafety.EditMargin) || Forbidden(t) || OtherLiquid(t) || (retrofit && !Natural(t))) {
					return false;
				}
				if ((!t.HasTile || Loose(t.TileType)) && t.LiquidAmount > 0 && (strict || round.Contains(q) && !forced)) {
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
			HashSet<Point> cave = FindSeaCave(shore, floors);
			if (cave != null) {
				for (int a = 0; a < JoinAttempts && chosen == null; a++) {
					Plan p = MakeJoinPlan(rand, shore, floors, cave);
					if (p != null && Fits(p, floors, retrofit, strict: a < JoinAttempts / 2, forced: a >= JoinAttempts / 2)) {
						chosen = p;                                   // joined: no tunnel of ours beside vanilla's
					}
				}
				if (chosen == null) {
					SafeLog.Warn("Grotto.NoJoin", "Hidden Grotto: no passage of {0} reached the sea cave; it digs its own tunnel instead.", JoinAttempts);
				}
			}
			for (int a = 0; a < Attempts && chosen == null; a++) {
				Plan p = MakePlan(rand, shore, floors, wide: a >= NearAttempts);
				if (p != null && Fits(p, floors, retrofit, strict: a < StrictAttempts, forced: a >= CaveAttempts)) {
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
			SafeLog.Info("WorldGen.Grotto", $"Hidden Grotto: the chamber at ({chamberBox.X}, {chamberBox.Y}), {(chosen.Cave != null ? "joined to the sea cave" : $"the mouth at ({chosen.Mx}, {chosen.My})")}, the shore at {chosen.Shore}, {chosen.Path.Count} path points{(retrofit ? " (an older world)" : "")}.");
			return true;
		}

		private static void Build(Plan p, UnifiedRandom rand, int[] floors) {
			ushort brick = (ushort)ModContent.TileType<FundamentalBrickTile>();
			ushort rune = (ushort)ModContent.TileType<FundamentalRuneTile>();
			ushort coral = (ushort)ModContent.TileType<FundamentalCoralTile>();
			ushort kelp = (ushort)ModContent.TileType<FundamentalKelpTile>();
			ushort apse = (ushort)ModContent.WallType<FundamentalBrickWallTile>();
			int waterline = p.Floor - EntranceHeight;
			// 0. small things that stand in its way go whole (never the open sea's)
			foreach (HashSet<Point> part in new[] { p.Carve, p.LinerCells }) {
				foreach (Point q in part) {
					if (!InSea(q.X, q.Y, p.Shore, floors)) {
						ClearLoose(q);
					}
				}
			}
			// 1. the liner is the grotto's unbreakable shell (0.62.0): every cell of it, open or not, flooded cave included (the sea
			// tunnel must be the only way in), as the look of the ground there (hardened sand by the sea and in sand, stone elsewhere)
			foreach (Point q in p.LinerCells) {
				Shell(Main.tile[q.X, q.Y], q.X >= p.Shore - 10);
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

		/// <summary>
		/// An older world's grotto (built before 0.62.0): its shell made unbreakable, once (<see cref="HiddenGrottoSystem"/>, the
		/// server or a single player, before anyone joins). The plan isn't saved, so the grotto's open cells are found again: a flood
		/// from the chamber's open cells through every cell that isn't a solid block, inside the saved footprint and never into the
		/// open sea. Every cell within <see cref="Liner"/> of them becomes the shell where it is natural ground or empty (an empty
		/// pocket is sealed); a player's own block, an object and the ruins' blocks stay as they are. The tunnel keeps its old width:
		/// widening it would carve an older world's ground, so the wider tunnel comes with new worlds. Returns the cells changed.
		/// </summary>
		public static int UpgradeShell(Rectangle chamber, Rectangle footprint) {
			int shore = FindShore();
			if (shore < 0 || chamber.Width <= 0 || footprint.Width <= 0) {
				return 0;
			}
			int[] floors = new int[Math.Max(0, Main.maxTilesX - EdgeMargin - shore)];
			for (int k = 0; k < floors.Length; k++) {
				int top = TopOf(shore + k, out bool water);
				floors[k] = water ? FloorOf(shore + k, top) : -1;
			}
			HashSet<Point> open = new();
			Queue<Point> todo = new();
			for (int x = chamber.Left; x < chamber.Right; x++) {
				for (int y = chamber.Top; y < chamber.Bottom; y++) {
					Point q = new(x, y);
					if (footprint.Contains(q) && OpenCell(x, y) && !InSea(x, y, shore, floors) && open.Add(q)) {
						todo.Enqueue(q);
					}
				}
			}
			int cap = footprint.Width * footprint.Height;
			while (todo.Count > 0 && open.Count < cap) {
				Point q = todo.Dequeue();
				for (int d = 0; d < 4; d++) {
					Point n = new(q.X + (d == 0 ? 1 : d == 1 ? -1 : 0), q.Y + (d == 2 ? 1 : d == 3 ? -1 : 0));
					if (footprint.Contains(n) && !open.Contains(n) && OpenCell(n.X, n.Y) && !InSea(n.X, n.Y, shore, floors)) {
						open.Add(n);
						todo.Enqueue(n);
					}
				}
			}
			int changed = 0;
			int rock = ModContent.TileType<GrottoRockTile>(), sand = ModContent.TileType<GrottoSandTile>();
			foreach (Point q in open) {
				for (int x = q.X - Liner; x <= q.X + Liner; x++) {
					for (int y = q.Y - Liner; y <= q.Y + Liner; y++) {
						if (open.Contains(new Point(x, y)) || InSea(x, y, shore, floors) || !TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)) {
							continue;
						}
						if (t.HasTile && (t.TileType == rock || t.TileType == sand)) {
							continue;
						}
						if (!Natural(t) || Forbidden(t)) {
							continue;                                   // a player's block, an object, the ruins' bricks
						}
						Shell(t, x >= shore - 10);
						changed++;
					}
				}
			}
			Rectangle box = footprint;
			box.Inflate(Liner + 1, Liner + 1);
			WorldGen.RangeFrame(Math.Max(TileSafety.EditMargin, box.Left), Math.Max(TileSafety.EditMargin, box.Top),
				Math.Min(Main.maxTilesX - TileSafety.EditMargin, box.Right), Math.Min(Main.maxTilesY - TileSafety.EditMargin, box.Bottom));
			return changed;
		}

		/// <summary>A cell that isn't a solid block (air, water, a plant, an object, a platform).</summary>
		private static bool OpenCell(int x, int y) {
			return TileSafety.TryGetTile(x, y, out Tile t, TileSafety.EditMargin)
				&& !(t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType]);
		}

		/// <summary>The cell becomes the grotto's shell (<see cref="GrottoRockTile"/>, or <see cref="GrottoSandTile"/> by the sea or
		/// where sand was).</summary>
		private static void Shell(Tile t, bool bySea) {
			bool sandy = bySea || t.HasTile && (IsFalling(t.TileType) || TileID.Sets.Conversion.HardenedSand[t.TileType]
				|| TileID.Sets.Conversion.Sandstone[t.TileType] || TileID.Sets.Conversion.Sand[t.TileType]);
			Solid(t, (ushort)(sandy ? ModContent.TileType<GrottoSandTile>() : ModContent.TileType<GrottoRockTile>()));
		}

		/// <summary>Takes away the small natural thing in a cell with all of its cells (at most a dozen).</summary>
		private static void ClearLoose(Point q) {
			Tile first = Main.tile[q.X, q.Y];
			if (!first.HasTile || !Loose(first.TileType)) {
				return;
			}
			int type = first.TileType, left = 12;
			Queue<Point> todo = new();
			todo.Enqueue(q);
			while (todo.Count > 0 && left > 0) {
				Point c = todo.Dequeue();
				if (!TileSafety.TryGetTile(c.X, c.Y, out Tile t, TileSafety.EditMargin) || !t.HasTile || t.TileType != type) {
					continue;
				}
				left--;
				t.HasTile = false;
				todo.Enqueue(new Point(c.X + 1, c.Y));
				todo.Enqueue(new Point(c.X - 1, c.Y));
				todo.Enqueue(new Point(c.X, c.Y + 1));
				todo.Enqueue(new Point(c.X, c.Y - 1));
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
