using System;
using System.Collections.Generic;
using Cogpunk.Content.DisposalFacility.Tiles;
using Cogpunk.Content.DisposalFacility.Walls;
using Cogpunk.Content.Gems.Tiles;
using Cogpunk.Content.Scrap.Tiles;
using Cogpunk.Core.Safety;
using Cogpunk.Core.WorldGeneration;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;
using Terraria.Utilities;
using Terraria.WorldBuilding;
using L = Cogpunk.Content.DisposalFacility.Generation.FacilityLayout;

namespace Cogpunk.Content.DisposalFacility.Generation
{
	/// <summary>
	/// Finds a place in the ice for the Ancient Disposal Facility and builds it there from its map (<see cref="FacilityLayout"/>).
	/// <para><b>The place</b>: the one kept since the ice biome was made (<see cref="FacilitySitePass"/>), if nothing that must stay has come into it and
	/// a cave lies near its mouth; else the best of the whole underground ice (<see cref="Sweep"/>), and only then further from a cave. In a new world
	/// nothing of the Dungeon, the temple, a hive, the Shimmer or a structure is touched; in an older one nothing but natural ground is, not a chest, not
	/// a wall somebody put up.</para>
	/// <para><b>The build</b>: concrete three tiles thick round every room (lead round the containment hall), the ice between them made whole, so no cave
	/// opens into it; its sludge, catwalks and things; a tunnel from its mouth to the caves. Chests that stood in a new world's ice there are set down
	/// again elsewhere in it, with what they held.</para>
	/// </summary>
	internal static class FacilityBuilder
	{
		public const int Shell = 3, Gap = 4;
		public const int Under = FacilitySitePass.Under;
		public const int WayTall = 7, MouthTall = 11, WayMin = 3, WayNear = 60, WayFar = 150, WayBlind = 24;
		public const int CaveCells = 400, SmallCaveCells = 120;
		private const int Grid = 4, Kept = 60, Apart = 24;

		public sealed class Plan
		{
			public Rectangle Area, Way;
			public bool Flip;
			public string Stage;
			public readonly List<Point> Path = new();            // the tunnel's floor, outwards from the mouth: each column and the row of its floor
		}

		/// <summary>Building or mending: its own blocks may be touched (<see cref="FacilitySystem.Guards"/>).</summary>
		public static bool Working { get; private set; }

		// ---- what may be touched ---------------------------------------------------------------------------------------------------------------------

		private static bool SolidCell(Tile t) => t.HasTile && !t.IsActuated && Main.tileSolid[t.TileType] && !Main.tileSolidTop[t.TileType];

		private static bool Cold(int type) => type is TileID.SnowBlock or TileID.IceBlock or TileID.CorruptIce or TileID.FleshIce or TileID.HallowedIce or TileID.Slush or TileID.BreakableIce;

		private static bool Small(int type) => type is TileID.Pots or TileID.SmallPiles or TileID.LargePiles or TileID.LargePiles2 or TileID.Stalactite or TileID.Cobweb or TileID.Vines
			or TileID.WaterDrip or TileID.LavaDrip or TileID.HoneyDrip or TileID.SandDrip or TileID.ImmatureHerbs or TileID.MatureHerbs or TileID.BloomingHerbs or TileID.DyePlants
			or TileID.LongMoss or TileID.Plants or TileID.MushroomPlants or TileID.ExposedGems or TileID.Heart or TileID.ManaCrystal;

		/// <summary>The mod's own ores, strewn through the whole underground.</summary>
		private static bool ModOre(int type) => type == ModContent.TileType<RustedScrapTile>() || type == ModContent.TileType<JadeTile>();

		/// <summary>What an older world may lose to it: natural ground and small natural things, behind them no wall anyone put up, no wire, no chest.</summary>
		private static bool Natural(Tile t) {
			if (t.WallType != WallID.None && (t.WallType >= WallID.Count || Main.wallHouse[t.WallType]) || t.LiquidAmount > 0 && t.LiquidType == LiquidID.Shimmer
				|| t.BlueWire || t.GreenWire || t.YellowWire || t.HasActuator) {       // red wire alone: the ice's own traps
				return false;
			}
			if (!t.HasTile) {
				return true;
			}
			int type = t.TileType;
			return type >= TileID.Count ? ModOre(type) : (Cold(type) || Small(type) || TileID.Sets.Ore[type] || TileID.Sets.Conversion.Stone[type] || type is TileID.Dirt or TileID.Stone or TileID.Silt
				or TileID.ClayBlock or TileID.Mud or TileID.MushroomGrass or TileID.Marble or TileID.Granite or TileID.Sapphire or TileID.Ruby or TileID.Emerald or TileID.Topaz
				or TileID.Amethyst or TileID.Diamond or TileID.Sand or TileID.HardenedSand or TileID.Traps or TileID.PressurePlates or TileID.Boulder or TileID.Explosives || TileID.Sets.Conversion.Moss[type]);
		}

		/// <summary>What a new world may not lose to it: vanilla's own places, and the mod's blocks.</summary>
		private static bool Forbidden(Tile t) {
			if (t.LiquidAmount > 0 && t.LiquidType == LiquidID.Shimmer) {
				return true;
			}
			if (t.HasTile && (t.TileType >= TileID.Count && !TileID.Sets.GeneralPlacementTiles[t.TileType] || t.TileType is TileID.BlueDungeonBrick or TileID.GreenDungeonBrick or TileID.PinkDungeonBrick or TileID.CrackedBlueDungeonBrick
				or TileID.CrackedGreenDungeonBrick or TileID.CrackedPinkDungeonBrick or TileID.LihzahrdBrick or TileID.LihzahrdAltar or TileID.Hive or TileID.ShimmerBlock or TileID.LivingWood
				or TileID.ShadowOrbs or TileID.DemonAltar)) {
				return true;
			}
			return t.WallType is WallID.BlueDungeonUnsafe or WallID.GreenDungeonUnsafe or WallID.PinkDungeonUnsafe or WallID.BlueDungeonSlabUnsafe or WallID.GreenDungeonSlabUnsafe
				or WallID.PinkDungeonSlabUnsafe or WallID.BlueDungeonTileUnsafe or WallID.GreenDungeonTileUnsafe or WallID.PinkDungeonTileUnsafe or WallID.LihzahrdBrickUnsafe or WallID.HiveUnsafe;
		}

		private static bool Refused(Tile t, bool retrofit) => retrofit ? !Natural(t) : Forbidden(t);

		// ---- the place --------------------------------------------------------------------------------------------------------------------------------

		public static bool TryPlace(UnifiedRandom rand, bool retrofit, out Plan plan) {
			Rectangle kept = retrofit ? default : FacilitySitePass.Reserved;
			bool good = kept.Width > 0 && Free(kept, retrofit, kept: true) && Clean(kept, retrofit);
			plan = good ? FindWay(kept, retrofit, WayNear, CaveCells, "kept") : null;
			if (plan != null) {
				return true;
			}
			List<Rectangle> places = Sweep(rand, retrofit);
			foreach ((int far, int cells, int most) in new[] { (WayNear, CaveCells, Kept), (WayFar, SmallCaveCells, 20) }) {
				for (int k = 0; k < places.Count && k < most && plan == null; k++) {
					plan = FindWay(places[k], retrofit, far, cells, far == WayNear ? "swept" : "far from a cave");
				}
				if (plan == null && good) {
					plan = FindWay(kept, retrofit, WayFar, SmallCaveCells, "kept, far from a cave");
				}
			}
			if (plan == null && (good || places.Count > 0)) {
				plan = Blind(good ? kept : places[0], retrofit);
			}
			if (plan == null) {
				SafeLog.Warn("Facility.NoPlace", "Ancient Disposal Facility: no free place of {0} tiles in the underground ice.", L.Width + " x " + L.Height);
			}
			return plan != null;
		}

		/// <summary>Inside the world and clear of every structure (<paramref name="kept"/>: its own place, which vanilla's map already protects for it).</summary>
		private static bool Free(Rectangle box, bool retrofit, bool kept = false) =>
			TileSafety.InWorld(box.Left - 50, box.Top - Gap, 20) && TileSafety.InWorld(box.Right + 50, box.Bottom + Gap, 20) && StructureRegistry.IsFree(box, Gap, FacilitySystem.StructureName)
				&& (retrofit || kept || GenVars.structures == null || GenVars.structures.CanPlace(box, AnyTile(), Gap));

		private static bool[] anyTile;

		/// <summary>For vanilla's map of protected places: only those, never a lone chest or a heart in the ice (<see cref="Forbidden"/> knows what may not be touched).</summary>
		private static bool[] AnyTile() {
			if (anyTile == null || anyTile.Length != TileLoader.TileCount) {
				anyTile = new bool[TileLoader.TileCount];
				Array.Fill(anyTile, true);
			}
			return anyTile;
		}

		private static bool Clean(Rectangle box, bool retrofit) {
			for (int x = box.Left - 1; x <= box.Right; x++) {
				for (int y = box.Top - 1; y <= box.Bottom; y++) {
					if (Refused(Main.tile[x, y], retrofit)) {
						return false;
					}
				}
			}
			return true;
		}

		/// <summary>The whole underground on a coarse grid: how cold each cell is, whether it holds anything that must stay, whether a chest; then every
		/// place its box could take, by running sums, the coldest and most solid first, each at least <see cref="Apart"/> tiles from the better ones.</summary>
		private static List<Rectangle> Sweep(UnifiedRandom rand, bool retrofit) {
			int left = 60, top = (int)Main.worldSurface + Under, right = Main.maxTilesX - 60, bottom = Main.UnderworldLayer - 40;
			int cols = (right - left) / Grid, rows = (bottom - top) / Grid;
			int wide = L.Width / Grid, tall = (L.Height + Grid - 1) / Grid;
			List<Rectangle> found = new();
			if (cols <= wide || rows <= tall) {
				return found;
			}
			int[] bad = new int[(cols + 1) * (rows + 1)], cold = new int[bad.Length], cost = new int[bad.Length];
			int At(int c, int r) => r * (cols + 1) + c;
			for (int r = 0; r < rows; r++) {
				for (int c = 0; c < cols; c++) {
					int b = 0, w = 0;
					for (int i = 0; i < Grid; i++) {
						for (int j = 0; j < Grid; j++) {
							Tile t = Main.tile[left + c * Grid + i, top + r * Grid + j];
							b += Refused(t, retrofit) ? 1 : 0;
							w += t.HasTile && (Main.tileContainer[t.TileType] || t.TileType == TileID.Heart) ? 6 : 0;
						}
					}
					Tile mid = Main.tile[left + c * Grid + 1, top + r * Grid + 2];
					bool solid = SolidCell(mid), ice = solid && Cold(mid.TileType) || mid.WallType is WallID.SnowWallUnsafe or WallID.IceUnsafe;
					w += solid ? ice ? 0 : 2 : 1;
					bad[At(c + 1, r + 1)] = b + bad[At(c, r + 1)] + bad[At(c + 1, r)] - bad[At(c, r)];
					cold[At(c + 1, r + 1)] = (ice ? 1 : 0) + cold[At(c, r + 1)] + cold[At(c + 1, r)] - cold[At(c, r)];
					cost[At(c + 1, r + 1)] = w + cost[At(c, r + 1)] + cost[At(c + 1, r)] - cost[At(c, r)];
				}
			}
			int fits = 0, least = int.MaxValue, icy = 0;
			int Sum(int[] s, int c, int r) => s[At(c + wide, r + tall)] - s[At(c, r + tall)] - s[At(c + wide, r)] + s[At(c, r)];
			List<(int Cost, int C, int R)> places = new();
			for (int r = 0; r + tall < rows; r++) {
				for (int c = 0; c + wide < cols; c++) {
					bool ice = Sum(cold, c, r) > wide * tall * 0.4;
					icy += ice ? 1 : 0;
					if (ice) {
						least = Math.Min(least, Sum(bad, c, r));
					}
					if (ice && Sum(bad, c, r) == 0) {
						fits++;
						places.Add((Sum(cost, c, r) - Sum(cold, c, r) + rand.Next(120), c, r));
					}
				}
			}
			places.Sort();
			foreach ((int _, int c, int r) in places) {
				Rectangle box = new(left + c * Grid, top + r * Grid, L.Width, L.Height);
				bool near = false;
				foreach (Rectangle other in found) {
					near |= Math.Abs(other.X - box.X) < Apart && Math.Abs(other.Y - box.Y) < Apart;
				}
				if (!near && Free(box, retrofit)) {
					found.Add(box);
					if (found.Count >= Kept) {
						break;
					}
				}
			}
			SafeLog.Info("Facility.Sweep", $"Ancient Disposal Facility: {icy} places in the ice, {fits} of them free (the best of the rest has {least} cells in the way), {found.Count} kept.");
			return found;
		}

		// ---- the way in --------------------------------------------------------------------------------------------------------------------------------

		/// <summary>The shorter tunnel from either end of the box to a dry cave worth walking to, level or up to one tile in two. Null when there is none
		/// within <paramref name="far"/> tiles.</summary>
		private static Plan FindWay(Rectangle box, bool retrofit, int far, int cells, string stage) {
			int best = int.MaxValue;
			float slope = 0f;
			bool flip = false;
			for (int side = 0; side < 2; side++) {
				for (int s = -4; s <= 4; s++) {
					for (int k = 0; k < far && k < best; k++) {
						int x = Out(box, side == 1, k), floor = Floor(box, s / 8f, k);
						int air = Column(x, floor, retrofit);
						if (air < 0) {
							break;
						}
						if (k >= WayMin && air == WayTall && CaveBeyond(box, side == 1, s / 8f, k, cells)) {
							best = k;
							slope = s / 8f;
							flip = side == 1;
							break;
						}
					}
				}
			}
			return best == int.MaxValue ? null : Along(box, flip, slope, best, stage);
		}

		/// <summary>No cave to be reached: a tunnel that ends in the ice, for a digger to find.</summary>
		private static Plan Blind(Rectangle box, bool retrofit) {
			int[] length = new int[2];
			for (int side = 0; side < 2; side++) {
				while (length[side] < WayBlind && Column(Out(box, side == 1, length[side]), Floor(box, 0f, length[side]), retrofit) >= 0) {
					length[side]++;
				}
			}
			bool flip = length[1] > length[0];
			return Along(box, flip, 0f, Math.Max(0, Math.Max(length[0], length[1]) - 1), "shut in");
		}

		private static Plan Along(Rectangle box, bool flip, float slope, int length, string stage) {
			Plan plan = new() { Area = box, Flip = flip, Stage = stage };
			int x0 = int.MaxValue, x1 = 0, y0 = int.MaxValue, y1 = 0;
			for (int k = 0; k <= length; k++) {
				Point q = new(Out(box, flip, k), Floor(box, slope, k));
				plan.Path.Add(q);
				x0 = Math.Min(x0, q.X);
				x1 = Math.Max(x1, q.X);
				y0 = Math.Min(y0, q.Y - Tall(k));
				y1 = Math.Max(y1, q.Y);
			}
			plan.Way = new Rectangle(x0, y0, x1 - x0 + 1, y1 - y0 + 1);
			return plan;
		}

		private static int Out(Rectangle box, bool flip, int k) => flip ? box.Right + k : box.Left - 1 - k;

		/// <summary>The row of the tunnel's floor <paramref name="k"/> tiles out: level for the first few, then up or down a slope.</summary>
		private static int Floor(Rectangle box, float slope, int k) => box.Y + L.GateBottom + 1 - (int)Math.Round(slope * Math.Max(0, k - 5) + 0.6 * Math.Sin(Math.Max(0, k - 5) * 0.5));

		private static int Tall(int k) => Math.Max(WayTall, MouthTall - k / 2);

		/// <summary>One column of the tunnel with its floor and the row over it: how many of its cells are open already, or -1 when it can't pass.</summary>
		private static int Column(int x, int floor, bool retrofit) {
			int air = 0;
			for (int d = 0; d <= WayTall + 1; d++) {
				if (!TileSafety.TryGetTile(x, floor - d, out Tile t, 20) || Refused(t, retrofit) || t.LiquidAmount > 0 || t.HasTile && Main.tileContainer[t.TileType]) {
					return -1;
				}
				air += d >= 1 && d <= WayTall && !SolidCell(t) ? 1 : 0;
			}
			return StructureRegistry.IsFree(new Rectangle(x, floor - WayTall - 1, 1, WayTall + 2), Gap, FacilitySystem.StructureName) ? air : -1;
		}

		/// <summary>Past the tunnel's end (its column <paramref name="last"/>): open, dry, and a player who comes out of the tunnel can get to <paramref name="cells"/>
		/// tiles of it or more. They are followed from inside the tunnel: where it meets the cave a step up under a low ceiling can stop them.</summary>
		private static bool CaveBeyond(Rectangle box, bool flip, float slope, int last, int cells) {
			int x = Out(box, flip, last), floor = Floor(box, slope, last), dir = flip ? 1 : -1, air = 0;
			for (int dx = 0; dx < 11; dx++) {
				for (int dy = 0; dy <= 8; dy++) {
					if (!TileSafety.TryGetTile(x + dir * dx, floor - dy + 1, out Tile t, 20) || t.LiquidAmount > 0) {
						return false;
					}
					air += SolidCell(t) ? 0 : 1;
				}
			}
			if (air < 50) {
				return false;
			}
			int back = Math.Max(0, last - 3);
			Point start = new(Math.Min(Out(box, flip, back), Out(box, flip, back + 1)), Math.Min(Floor(box, slope, back), Floor(box, slope, back + 1)) - 1);
			HashSet<Point> seen = new() { start };
			Queue<Point> todo = new(seen);
			int beyond = 0;
			while (todo.Count > 0 && beyond < cells) {
				Point q = todo.Dequeue();
				for (int d = 0; d < 4; d++) {
					Point n = new(q.X + (d == 0 ? 1 : d == 1 ? -1 : 0), q.Y + (d == 2 ? 1 : d == 3 ? -1 : 0));
					if (Room(box, n, flip, slope, last) && seen.Add(n)) {
						todo.Enqueue(n);
						beyond += Dug(box, n, flip, slope, last) ? 0 : 1;
					}
				}
			}
			return beyond >= cells;
		}

		/// <summary>A tile of the tunnel's own air, up to its column <paramref name="last"/>.</summary>
		private static bool Dug(Rectangle box, Point q, bool flip, float slope, int last) {
			int k = flip ? q.X - box.Right : box.Left - 1 - q.X;
			if (k < 0 || k > last) {
				return false;
			}
			int floor = Floor(box, slope, k);
			return q.Y < floor && q.Y >= floor - Tall(k);
		}

		/// <summary>A player's body fits with its lower left tile here, outside the facility's box, once the tunnel up to its column <paramref name="last"/> is dug.</summary>
		private static bool Room(Rectangle box, Point q, bool flip, float slope, int last) {
			for (int dx = 0; dx < 2; dx++) {
				for (int dy = 0; dy < 3; dy++) {
					Point n = new(q.X + dx, q.Y - dy);
					if (!Dug(box, n, flip, slope, last) && (box.Contains(n) || !TileSafety.TryGetTile(n.X, n.Y, out Tile t, 20) || SolidCell(t))) {
						return false;
					}
				}
			}
			return true;
		}

		// ---- the build ----------------------------------------------------------------------------------------------------------------------------------

		private static byte[] shell;                              // each cell of the map: 0 a room's, else how far a solid one is from the nearest room (up to Shell + 1)
		private static byte[] behind;                             // the wall's letter behind each cell (a solid one beside a room: that room's)

		private static bool Open(char cell) => cell is not ('#' or 'L' or 'H' or 'S' or 'F');

		private static void Measure() {
			if (shell != null) {
				return;
			}
			byte[] near = new byte[L.Width * L.Height], wall = new byte[near.Length];
			for (int y = 0; y < L.Height; y++) {
				for (int x = 0; x < L.Width; x++) {
					int k = y * L.Width + x, best = Shell + 1;
					char own = L.Walls[y / 2][x / 2];
					if (Open(L.Rows[y][x])) {
						best = 0;
					}
					for (int dy = -Shell; dy <= Shell && best > 0; dy++) {
						for (int dx = -Shell; dx <= Shell; dx++) {
							int nx = x + dx, ny = y + dy, d = Math.Max(Math.Abs(dx), Math.Abs(dy));
							if (d < best && nx >= 0 && ny >= 0 && nx < L.Width && ny < L.Height && L.Rows[ny][nx] is not ('#' or 'L' or 'H')) {
								best = d;
								if (d <= 2) {
									own = L.Walls[ny / 2][nx / 2];
								}
							}
						}
					}
					near[k] = (byte)best;
					wall[k] = (byte)own;
				}
			}
			behind = wall;
			shell = near;
		}

		private static ushort Wall(char letter) => (ushort)(letter switch {
			'p' or 's' => ModContent.WallType<ServicePanelWallTile>(),
			'a' => ModContent.WallType<ContainmentWallTile>(),
			_ => ModContent.WallType<RepositoryConcreteWallTile>(),
		});

		private static void Block(Tile t, int type, bool half = false) {
			t.ClearTile();
			t.HasTile = true;
			t.TileType = (ushort)type;
			t.Slope = SlopeType.Solid;
			t.IsHalfBlock = half;
			t.IsActuated = false;
			t.LiquidAmount = 0;
		}

		private static void Sludge(Tile t) {
			t.LiquidType = LiquidID.Water;
			t.LiquidAmount = byte.MaxValue;
		}

		/// <summary>What the map wants at a cell: its block (or -1: open, -2: the ground as it is, made whole), and whether it is half a one.</summary>
		private static int Wanted(int x, int y, out bool half) {
			char cell = L.Rows[y][x];
			half = cell == 'F';
			return cell switch {
				'L' or 'F' or 'S' when x is >= 20 and <= 131 && y >= 54 => cell == 'S' ? -1 : ModContent.TileType<LeadPlatingTile>(),
				'L' => ModContent.TileType<LeadPlatingTile>(),
				'F' => ModContent.TileType<RepositoryConcreteTile>(),
				'H' => ModContent.TileType<HazardStripeTile>(),
				'#' => shell[y * L.Width + x] <= Shell ? ModContent.TileType<RepositoryConcreteTile>() : -2,
				_ => -1,
			};
		}

		public static void Build(Plan plan, bool retrofit) {
			Measure();
			Working = true;
			try {
				UnifiedRandom rand = new(plan.Area.X * 7919 + plan.Area.Y);
				List<(Item Kind, Item[] Items)> homeless = TakeChests(plan.Area);
				int hearts = Hearts(plan.Area);
				Empty(plan.Area);
				for (int y = 0; y < L.Height; y++) {
					for (int x = 0; x < L.Width; x++) {
						Tile t = Main.tile[FacilitySystem.X(x), plan.Area.Y + y];
						int want = Wanted(x, y, out bool half);
						t.RedWire = t.BlueWire = t.GreenWire = t.YellowWire = false;
						t.HasActuator = false;
						if (want == -2) {
							if (!SolidCell(t) || t.TileType == TileID.Slush) {
								Block(t, TileID.IceBlock);
							}
							t.LiquidAmount = 0;
							continue;
						}
						if (want >= 0) {
							Block(t, want, half);
						}
						else {
							t.ClearTile();
							t.IsActuated = false;
							t.LiquidAmount = 0;
							if (L.Rows[y][x] is '~' or 'S') {
								Sludge(t);
							}
						}
						if (shell[y * L.Width + x] <= 1) {
							t.WallType = Wall((char)behind[y * L.Width + x]);
						}
					}
				}
				Walks(plan.Area);
				Dig(plan, rand);
				WorldGen.RangeFrame(plan.Area.Left - 3, plan.Area.Top - 3, plan.Area.Right + 3, plan.Area.Bottom + 3);
				Furnish(plan, rand);
				WorldGen.RangeFrame(plan.Way.Left - 3, plan.Way.Top - 3, plan.Way.Right + 3, plan.Way.Bottom + 3);
				WorldGen.RangeFrame(plan.Area.Left - 3, plan.Area.Top - 3, plan.Area.Right + 3, plan.Area.Bottom + 3);
				int moved = GiveChests(homeless, rand), grown = GrowHearts(hearts, rand);
				if (!retrofit) {
					GenVars.structures?.AddProtectedStructure(plan.Area, 2);
					GenVars.structures?.AddProtectedStructure(plan.Way, 2);
				}
				SafeLog.Info("WorldGen.Facility", $"Ancient Disposal Facility: at ({plan.Area.X}, {plan.Area.Y}){(plan.Flip ? ", mirrored" : "")}, {plan.Stage}, its way in {plan.Path.Count} tiles long, {moved} of {homeless.Count} chests and {grown} of {hearts} life crystals moved{(retrofit ? " (an older world)" : "")}.");
			}
			finally {
				Working = false;
			}
		}

		private static void Walks(Rectangle area) {
			int type = ModContent.TileType<CatwalkTile>();
			for (int y = 0; y < L.Height; y++) {
				for (int x = 0; x < L.Width; x++) {
					if (L.Rows[y][x] == '=') {
						Tile t = Main.tile[FacilitySystem.X(x), area.Y + y];
						t.HasTile = true;
						t.TileType = (ushort)type;
						t.TileFrameX = t.TileFrameY = 0;
					}
				}
			}
		}

		/// <summary>Every object with a piece in the box goes whole.</summary>
		private static void Empty(Rectangle area) {
			for (int x = area.Left - 1; x <= area.Right; x++) {
				for (int y = area.Top - 1; y <= area.Bottom; y++) {
					Tile t = Main.tile[x, y];
					if (t.HasTile && Main.tileFrameImportant[t.TileType]) {
						Whole(x, y);
					}
				}
			}
		}

		private static void Whole(int x, int y) {
			int type = Main.tile[x, y].TileType, left = 40;
			Queue<Point> todo = new();
			todo.Enqueue(new Point(x, y));
			while (todo.Count > 0 && left-- > 0) {
				Point c = todo.Dequeue();
				if (!TileSafety.TryGetTile(c.X, c.Y, out Tile t, TileSafety.EditMargin) || !t.HasTile || t.TileType != type) {
					continue;
				}
				t.ClearTile();
				todo.Enqueue(new Point(c.X + 1, c.Y));
				todo.Enqueue(new Point(c.X - 1, c.Y));
				todo.Enqueue(new Point(c.X, c.Y + 1));
				todo.Enqueue(new Point(c.X, c.Y - 1));
			}
		}

		// chests the ice held where it now stands: nobody loses one

		private static List<(Item, Item[])> TakeChests(Rectangle area) {
			List<(Item, Item[])> taken = new();
			for (int c = 0; c < Main.maxChests; c++) {
				Chest chest = Main.chest[c];
				if (chest == null || !area.Intersects(new Rectangle(chest.x - 1, chest.y - 1, 4, 4))) {
					continue;
				}
				Tile t = Main.tile[chest.x, chest.y];
				if (t.HasTile && t.TileType is TileID.Containers or TileID.Containers2) {
					Item kind = new();
					kind.SetDefaults(ItemID.IceChest);
					kind.createTile = t.TileType;
					kind.placeStyle = t.TileFrameX / 36;
					taken.Add((kind, chest.item));
				}
				for (int i = 0; i < 4; i++) {
					Main.tile[chest.x + i % 2, chest.y + i / 2].ClearTile();
				}
				Main.chest[c] = null;
			}
			return taken;
		}

		private static int GiveChests(List<(Item Kind, Item[] Items)> homeless, UnifiedRandom rand) {
			int given = 0;
			Rectangle area = FacilitySystem.Area;
			foreach ((Item kind, Item[] items) in homeless) {
				for (int a = 0; a < 4000; a++) {
					int x = rand.Next(area.Left - 260, area.Right + 260), y = rand.Next((int)Main.worldSurface + 20, Math.Min(Main.UnderworldLayer - 40, area.Bottom + 200));
					if (!TileSafety.InWorld(x - 3, y - 3, 40) || !TileSafety.InWorld(x + 3, y + 3, 40) || StructureRegistry.At(x, y, 6) || Main.tile[x, y].HasTile || !SolidCell(Main.tile[x, y + 1])
						|| !Cold(Main.tile[x, y + 1].TileType) || !SolidCell(Main.tile[x + 1, y + 1]) || Main.tile[x, y].LiquidAmount > 0) {
						continue;
					}
					int index = WorldGen.PlaceChest(x, y, (ushort)kind.createTile, true, kind.placeStyle);
					if (index >= 0 && index < Main.maxChests && Main.chest[index] != null) {
						for (int k = 0; k < Main.chest[index].item.Length && k < items.Length; k++) {
							Main.chest[index].item[k] = items[k] ?? new Item();
						}
						given++;
						break;
					}
				}
			}
			return given;
		}

		private static int Hearts(Rectangle area) {
			int cells = 0;
			for (int x = area.Left; x < area.Right; x++) {
				for (int y = area.Top; y < area.Bottom; y++) {
					cells += Main.tile[x, y].HasTile && Main.tile[x, y].TileType == TileID.Heart ? 1 : 0;
				}
			}
			return (cells + 3) / 4;
		}

		/// <summary>As many life crystals as the ice lost here, somewhere else in it (vanilla's own way of setting one down).</summary>
		private static int GrowHearts(int hearts, UnifiedRandom rand) {
			int grown = 0;
			Rectangle area = FacilitySystem.Area;
			for (int a = 0; a < 6000 && grown < hearts; a++) {
				int x = rand.Next(area.Left - 260, area.Right + 260), y = rand.Next((int)Main.worldSurface + 20, Math.Min(Main.UnderworldLayer - 40, area.Bottom + 200));
				if (TileSafety.InWorld(x - 4, y - 4, 40) && TileSafety.InWorld(x + 4, y + 44, 40) && StructureRegistry.IsFree(new Rectangle(x - 1, y, 3, 40), 2) && !Main.tile[x, y].HasTile
					&& Main.tile[x, y].LiquidAmount == 0 && WorldGen.AddLifeCrystal(x, y)) {
					grown++;
				}
			}
			return grown;
		}

		// the tunnel

		private static void Dig(Plan plan, UnifiedRandom rand) {
			for (int k = 0; k < plan.Path.Count; k++) {
				Point q = plan.Path[k];
				for (int d = 1; d <= Tall(k); d++) {
					if (TileSafety.TryGetTile(q.X, q.Y - d, out Tile t, 20) && !plan.Area.Contains(q.X, q.Y - d)) {
						if (t.HasTile && Main.tileFrameImportant[t.TileType]) {
							Whole(q.X, q.Y - d);
						}
						t.ClearTile();
						t.LiquidAmount = 0;
						if (t.WallType == WallID.None) {
							t.WallType = WallID.IceUnsafe;
						}
					}
				}
				for (int d = 0; d < 3; d++) {                     // its floor and what is over it hold still
					foreach (int y in new[] { q.Y + d, q.Y - Tall(k) - 1 - d }) {
						if (TileSafety.TryGetTile(q.X, y, out Tile t, 20) && !plan.Area.Contains(q.X, y) && (y == q.Y && !SolidCell(t) && k < 12 || t.HasTile && TileID.Sets.Falling[t.TileType])) {
							Block(t, TileID.IceBlock);
						}
					}
				}
			}
		}

		// what stands in it

		private static void Furnish(Plan plan, UnifiedRandom rand) {
			int tanks = 0, casks = 0, signs = rand.Next(3);
			for (int y = 0; y < L.Height; y++) {
				for (int column = 0; column < L.Width; column++) {
					int x = plan.Flip ? L.Width - 1 - column : column;        // always from the left, so the count is the same either way
					char cell = L.Rows[y][x];
					switch (cell) {
						case 's':
							Put<WarningSignTile>(plan.Area, x, y, signs++ % 3);
							break;
						case 'l':
							Put<CageLampTile>(plan.Area, x, y, 0);
							break;
						case 'd':
							Put<WasteDrumTile>(plan.Area, x, y, rand.Next(3));
							break;
						case 't':
							Put<SpecimenTankTile>(plan.Area, x, y, (tanks++ % 5) switch { 2 => 2, 1 or 4 => 1, _ => 0 });       // the middle one is broken
							break;
						case 'c':
							Put<FacilityConsoleTile>(plan.Area, x, y, rand.Next(2));
							break;
						case 'q':
							Put<WasteCaskTile>(plan.Area, x, y, casks++ == 1 ? 1 : 0);
							break;
						case 'b':
							Put<ContainmentLeverTile>(plan.Area, x, y, 0);
							break;
						case 'k':
							Locker(plan.Area, x, y, rand, sunk: false);
							break;
						case 'f':
							Tile drip = Main.tile[FacilitySystem.X(x), plan.Area.Y + y];
							drip.HasTile = true;
							drip.TileType = TileID.WaterDrip;
							drip.TileFrameX = drip.TileFrameY = 0;
							break;
						case 'v':
							Hang(FacilitySystem.X(x), plan.Area.Y + y, rand.Next(3, 9));
							break;
					}
				}
			}
			Locker(plan.Area, L.SunkX, L.SunkY, rand, sunk: true);
			for (int k = 2; k < plan.Path.Count; k++) {              // and in the tunnel: a lamp now and then, the vines' first strands
				Point q = plan.Path[k];
				int top = q.Y - Tall(k);
				if (!TileSafety.TryGetTile(q.X, top - 1, out Tile roof, 20) || !SolidCell(roof) || roof.BottomSlope || Main.tile[q.X, top].HasTile) {
					continue;
				}
				if (k % 14 == 4) {
					Tile lamp = Main.tile[q.X, top];
					lamp.HasTile = true;
					lamp.TileType = (ushort)ModContent.TileType<CageLampTile>();
					lamp.TileFrameX = lamp.TileFrameY = 0;
				}
				else if (rand.Next(24) > k) {
					Hang(q.X, top, rand.Next(2, 6));
				}
			}
		}

		/// <summary>A thing of whole tiles by its left foot in the map (hanging or 1 x 1: its own cell). Nothing checks it but this: its cells are the map's.</summary>
		private static void Put<T>(Rectangle area, int x, int y, int kind) where T : FacilityThing {
			T thing = ModContent.GetInstance<T>();
			int left = FacilitySystem.Flip ? FacilitySystem.X(x + thing.Columns - 1) : FacilitySystem.X(x), top = area.Y + y - thing.RowsTall + 1;
			for (int i = 0; i < thing.Columns; i++) {
				for (int j = 0; j < thing.RowsTall; j++) {
					Tile t = Main.tile[left + i, top + j];
					t.HasTile = true;
					t.TileType = thing.Type;
					t.TileFrameX = (short)((kind * thing.Columns + i) * 18);
					t.TileFrameY = (short)(j * 18);
				}
			}
		}

		private static void Hang(int x, int y, int length) {
			int type = ModContent.TileType<OvergrowthTile>();
			for (int k = 0; k < length; k++) {
				if (!TileSafety.TryGetTile(x, y + k, out Tile t, 20) || t.HasTile || t.LiquidAmount > 0 || !TileSafety.TryGetTile(x, y + k + 4, out Tile under) || SolidCell(under)) {
					return;
				}
				t.HasTile = true;
				t.TileType = (ushort)type;
				t.TileFrameX = (short)(x % 3 * 18);
				t.TileFrameY = 0;
			}
		}

		private static void Locker(Rectangle area, int x, int y, UnifiedRandom rand, bool sunk) {
			Item kind = new();
			kind.SetDefaults(ItemID.SteampunkChest);
			int left = FacilitySystem.Flip ? FacilitySystem.X(x + 1) : FacilitySystem.X(x), foot = area.Y + y;
			int index = WorldGen.PlaceChest(left, foot, (ushort)kind.createTile, false, kind.placeStyle);
			if (index < 0 || index >= Main.maxChests || Main.chest[index] == null) {
				SafeLog.Warn("Facility.NoLocker", "Ancient Disposal Facility: a locker didn't fit at {0}.", left + ", " + foot);
				return;
			}
			if (sunk) {
				for (int i = 0; i < 4; i++) {
					Sludge(Main.tile[left + i % 2, foot - i / 2]);
				}
			}
			FacilityLoot.Fill(Main.chest[index], rand, sunk);
		}

		// ---- keeping it whole ------------------------------------------------------------------------------------------------------------------------------

		/// <summary>The server or a single player, as a world is loaded: what is missing of its shell, walls and catwalks is put back, and its sludge is full
		/// again. What players put in its rooms stays. Returns the cells mended.</summary>
		public static int Mend() {
			Measure();
			int mended = 0, walk = ModContent.TileType<CatwalkTile>();
			Rectangle area = FacilitySystem.Area;
			Working = true;
			try {
				for (int y = 0; y < L.Height; y++) {
					for (int x = 0; x < L.Width; x++) {
						Tile t = Main.tile[FacilitySystem.X(x), area.Y + y];
						int want = Wanted(x, y, out bool half);
						char cell = L.Rows[y][x];
						if (want >= 0 && (!t.HasTile || t.TileType != want || t.IsActuated || t.IsHalfBlock != half || t.Slope != SlopeType.Solid)) {
							Block(t, want, half);
							mended++;
						}
						else if (cell == '=' && !t.HasTile) {
							t.HasTile = true;
							t.TileType = (ushort)walk;
							t.TileFrameX = t.TileFrameY = 0;
							mended++;
						}
						else if (cell is '~' or 'S' && !SolidCell(t) && (t.LiquidAmount < 250 || t.LiquidType != LiquidID.Water)) {
							Sludge(t);
							mended++;
						}
						if (want != -2 && t.WallType == WallID.None && shell[y * L.Width + x] <= 1) {
							t.WallType = Wall((char)behind[y * L.Width + x]);
							mended++;
						}
					}
				}
				if (mended > 0) {
					WorldGen.RangeFrame(area.Left - 1, area.Top - 1, area.Right + 1, area.Bottom + 1);
					SafeLog.Info("Facility.Mended", $"Ancient Disposal Facility: {mended} cells of it put back.");
				}
			}
			finally {
				Working = false;
			}
			return mended;
		}
	}
}
